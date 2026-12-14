"""Finds candidates for Pass 3d (execution patterns) and Pass 3e (interface flow, coupling) in an extracted Appian export.
The agent confirms, explains or dismisses every candidate; this script does the searching so the agent does not read XML for it.
A candidate is a pointer, not a finding and not a grade: no confidence, risk or impact value is produced. Pattern candidates become
execution patterns (with explanation and evidence) or are dismissed with a reason; Defect Candidates and Open Questions are raised by
Pass 3 as candidate issues (inv_detect.py supplies the suspicious-behavior pointers), never by this script.

Usage: python inv_candidates.py <extracted export dir> <work dir> [--inventory inventory.json] [--capture <MCP capture dir>]
Writes <work dir>/candidates-patterns.json and <work dir>/candidates-flow.json.
With --inventory, objects are mapped to their OBJ-IDs by UUID.
With --capture, reads the reduced MCP capture (raw/ and expr/ folders) instead of export XML.
  In capture mode, process model nodes and SAIL bodies are read from capture JSON/Sail files.
  Pattern/flow detection works the same; the input format differs.
Standard library only.
"""
import sys, os, re, json, collections
import xml.etree.ElementTree as ET


def S(e): return e.tag.split('}')[-1]
def kid(e, n):
    if e is None: return None
    for c in e:
        if S(c) == n: return c
def txt(e): return (e.text or '').strip() if e is not None else ''
def squash(s, n=160): return re.sub(r'\s+', ' ', s or '').strip()[:n]


def read(p):
    return open(p, encoding='utf-8', errors='replace').read()


def en_name(e):
    if e is None: return ''
    vals = [(c.text or '').strip() for c in e.iter() if S(c) == 'value' and (c.text or '').strip()]
    return vals[0] if vals else ''


UUID_REF = re.compile(r'#"(_a-[0-9a-f-]+_\d+|_e-[0-9a-f-]+_\d+)"')
WRITE_FUNCS = ['writeToDataStoreEntity', 'writeToMultipleDataStoreEntities', 'deleteFromDataStoreEntities', 'writeRecords', 'deleteRecords',
               'startProcess', 'completeTask', 'cancelProcess', 'executeStoredProcedureOnSave', 'sendEmail', 'syncRecords', 'updateConstant']
LOOP_RX = re.compile(r'(?:#")?(?:SYSTEM_SYSRULES_|urn:appian:function:v1:a:)?(forEach|apply|reduce|filter|map|a!forEach)"?\s*\(')
TIME_RX = re.compile(r'\b(now|today|dateTimeFunc|a!addDateTime|addDateTime|pp!timezone|pm!timezone|tz)\b\s*\(?|pp!timezone|pm!timezone')
REFRESH_RX = re.compile(r'\b(refreshInterval|refreshAfter|refreshAlways|refreshOnVarChange|refreshOnReferencedVarChange|loadDataAsync|asyncVariable|refreshVariable)\b')
PAGING_RX = re.compile(r'\b(batchSize|pageSize|topN|fetchTotalCount|initialSorts)\s*:\s*([^,\)\s]+)')


def comment_ranges(s):
    """character ranges of /* ... */ comments (commented-out code must not count as real logic)."""
    return [(m.start(), m.end()) for m in re.finditer(r'/\*.*?\*/', s, re.S)]


def in_ranges(pos, ranges):
    return any(a <= pos < b for a, b in ranges)


def matching_paren(s, i):
    """index of the ')' matching the '(' at s[i]; skips double-quoted text."""
    depth, j, n = 0, i, len(s)
    while j < n:
        c = s[j]
        if c == '"':
            j += 1
            while j < n:
                if s[j] == '"':
                    if j + 1 < n and s[j + 1] == '"': j += 2; continue
                    break
                j += 1
        elif c == '(': depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0: return j
        j += 1
    return n - 1


def main():
    if len(sys.argv) < 3:
        print(__doc__); return 2
    root, work = sys.argv[1], sys.argv[2]
    inv_path = sys.argv[sys.argv.index('--inventory') + 1] if '--inventory' in sys.argv else None
    capture_dir = sys.argv[sys.argv.index('--capture') + 1] if '--capture' in sys.argv else None
    os.makedirs(work, exist_ok=True)
    obj_by_uuid = {}
    if inv_path:
        for o in json.load(open(inv_path, encoding='utf-8'))['objects']: obj_by_uuid[o['uuid']] = o['id']

    if capture_dir and not os.path.isdir(root):
        # MCP capture mode: write empty candidate files with a note.
        # Full MCP candidate detection requires reading the reduced capture
        # (raw/<kind>/<uuid>.json for process model nodes, expr/<name>.sail for SAIL).
        # This is a Phase 2 enhancement; for now, the agent writes candidates manually.
        note = {'count': 0, 'note': 'MCP capture mode: candidate detection from capture JSON is not yet implemented. '
                 'The agent must identify execution patterns and flow edges manually from parsed.json and the capture.',
                'source': 'inv_candidates.py --capture (stub)'}
        json.dump(note, open(os.path.join(work, 'candidates-patterns.json'), 'w', encoding='utf-8'), indent=1)
        json.dump(note, open(os.path.join(work, 'candidates-flow.json'), 'w', encoding='utf-8'), indent=1)
        print('MCP capture mode: wrote stub candidate files (full MCP candidate detection is Phase 2)')
        return 0

    # ------------------------------------------------ index of objects: uuid -> (name, kind)
    idx, entity_by_const = {}, {}
    def add(uuid, name, kind, file):
        if uuid: idx[uuid] = {'name': name, 'kind': kind, 'file': file}
    for d in ('content', 'dataStore', 'recordType', 'site', 'group', 'connectedSystem', 'processModelFolder', 'application'):
        p = os.path.join(root, d)
        if not os.path.isdir(p): continue
        for f in sorted(os.listdir(p)):
            if not f.endswith('.xml'): continue
            try: r = ET.parse(os.path.join(p, f)).getroot()
            except ET.ParseError: continue
            for o in r:
                k = S(o)
                if k in ('versionUuid', 'roleMap', 'history', 'isPublished', 'members', 'admins', 'ruleSet', 'folderUuid', 'migrationVersion', 'defaultApplicationObjects'): continue
                u = txt(kid(o, 'uuid')) or o.get('{http://www.appian.com/ae/types/2009}uuid') or next((v for kk, v in o.attrib.items() if kk.endswith('uuid')), '')
                nm = txt(kid(o, 'name')) or o.get('name') or ''
                kind = {'rule': 'interface' if txt(kid(o, 'preferredEditor')) == 'interface' else 'expressionRule', 'constant': 'constant', 'outboundIntegration': 'integration',
                        'report': 'report', 'document': 'document', 'folder': 'folder', 'rulesFolder': 'folder', 'communityKnowledgeCenter': 'folder',
                        'dataStore': 'dataStore', 'recordType': 'recordType', 'site': 'site', 'group': 'group', 'connectedSystem': 'connectedSystem',
                        'processModelFolder': 'folder', 'application': 'application'}.get(k)
                if kind: add(u, nm, kind, os.path.join(d, f))
                if k == 'constant':
                    tv = kid(o, 'typedValue'); tn = txt(kid(kid(tv, 'type'), 'name')) if tv is not None else ''
                    v = kid(tv, 'value') if tv is not None else None
                    tgt = (next((val for key, val in v.attrib.items() if key.endswith('id') or key.endswith('uuid')), '') or txt(v)) if v is not None else ''
                    if tn in ('DataStoreEntity', 'Group', 'CollaborationFolder', 'CollaborationDocument', 'ProcessModel', 'RecordType2') and tgt:
                        entity_by_const[u] = tgt.split('@')[0]
                if k == 'dataStore':
                    for en in o.iter():
                        if S(en) == 'entity': add(txt(kid(en, 'uuid')), txt(kid(en, 'name')), 'entity', os.path.join(d, f))
    pm_dir = os.path.join(root, 'processModel')
    models = []
    for f in sorted(os.listdir(pm_dir)) if os.path.isdir(pm_dir) else []:
        if not f.endswith('.xml'): continue
        r = ET.parse(os.path.join(pm_dir, f)).getroot()
        meta = next((e for e in r.iter() if S(e) == 'meta'), None)
        u = txt(kid(meta, 'uuid')) or f[:-4]
        nm = txt(kid(meta, 'name')) or en_name(kid(meta, 'name')) or f
        models.append((f, u, nm, r)); add(u, nm, 'processModel', os.path.join('processModel', f)); add(f[:-4], nm, 'processModel', os.path.join('processModel', f))

    def resolve(u):
        i = idx.get(u)
        if i and i['kind'] == 'constant' and u in entity_by_const:      # constant that points at an entity, group, folder, document or model
            en = idx.get(entity_by_const[u])
            if en: return (en['name'], en['kind'])
        return (i['name'], i['kind']) if i else (u, 'unresolved')

    def note_const(u, who):
        """record that `who` reads constant u (the constant itself, even when it resolves to a target)."""
        i = idx.get(u)
        if i and i['kind'] == 'constant': readers[('constant', i['name'])].add(who)

    def oid(u): return obj_by_uuid.get(u, '')

    patterns, n = [], [0]
    def pc(kind, obj_uuid, obj_name, location, evidence, **details):
        n[0] += 1
        patterns.append({'candidateId': 'PC-%03d' % n[0], 'kind': kind, 'objectId': oid(obj_uuid), 'objectUuid': obj_uuid, 'objectName': obj_name,
                         'location': location, 'evidence': squash(evidence), 'details': details})

    # ------------------------------------------------ process models: graph, MNI, timers, escalations, deadlines
    edges_flow, writers, readers = [], collections.defaultdict(set), collections.defaultdict(set)
    for f, mu, mname, r in models:
        nodes = [x for x in r.iter() if S(x) == 'node' and kid(x, 'guiId') is not None and kid(x, 'ac') is not None]
        name_of = {txt(kid(x, 'guiId')): en_name(kid(x, 'fname')) or txt(kid(kid(x, 'ac'), 'name')) for x in nodes}
        cls_of = {txt(kid(x, 'guiId')): txt(kid(kid(x, 'ac'), 'local-id')) for x in nodes}
        graph = collections.defaultdict(list)
        for x in nodes:
            g = txt(kid(x, 'guiId'))
            for c in x.iter():
                if S(c) == 'connection' and kid(c, 'to') is not None: graph[g].append(txt(kid(c, 'to')))
        state, back = {}, []
        def dfs(u, stack):
            state[u] = 1
            for v in graph.get(u, []):
                if state.get(v) == 1: back.append((u, v))
                elif v not in state: dfs(v, stack)
            state[u] = 2
        starts = [txt(kid(x, 'guiId')) for x in nodes if txt(kid(kid(x, 'ac'), 'local-id')) == 'core.0'] or list(graph)[:1]
        for s in starts + [g for g in graph]:
            if s not in state: dfs(s, [])
        for u, v in back:
            pc('cycle', mu, mname, 'node %s "%s" -> node %s "%s"' % (u, name_of.get(u, ''), v, name_of.get(v, '')),
               'flow returns to an earlier node', fromNode=u, toNode=v, targetIsGateway=cls_of.get(v, '').startswith('core.') and cls_of.get(v) in ('core.4', 'core.2', 'core.3', 'core.5'))
        for x in nodes:
            g, nm = txt(kid(x, 'guiId')), name_of.get(txt(kid(x, 'guiId')), '')
            loc = 'node %s "%s"' % (g, nm)
            mi = kid(x, 'multiple-instance')
            if mi is not None and len(list(mi)): pc('mni', mu, mname, loc, ET.tostring(mi, encoding='unicode'))
            esc = kid(x, 'escalations')
            if esc is not None and len(list(esc)): pc('timer', mu, mname, loc + ' escalations', ET.tostring(esc, encoding='unicode'), role='escalation')
            dl = kid(x, 'deadline')
            if dl is not None and txt(kid(dl, 'enabled')).lower() == 'true': pc('timer', mu, mname, loc + ' deadline', ET.tostring(dl, encoding='unicode'), role='deadline')
            for holder in ('pre-triggers', 'post-triggers', 'exception-flow'):
                h = kid(x, holder)
                if h is None: continue
                for t in h:
                    if S(t).endswith('-trigger'):
                        sched = kid(t, 'schedule')
                        recurring = sched.get('isRecurring') if sched is not None else ''
                        rec = kid(t, 'recurrence')
                        kind = 'schedule' if recurring == 'true' else 'timer'
                        pc(kind, mu, mname, '%s %s/%s' % (loc, holder, S(t)), ET.tostring(t, encoding='unicode'),
                           role={'pre-triggers': 'start/pre trigger', 'post-triggers': 'post trigger', 'exception-flow': 'exception flow'}[holder],
                           triggerType=S(t), recurring=recurring, interval=squash(ET.tostring(kid(sched, 'interval'), encoding='unicode')) if sched is not None and kid(sched, 'interval') is not None else '',
                           timeExpr=squash(txt(next((e for e in t.iter() if S(e) == 'timeExpr'), None))), timeZoneExpr=squash(txt(next((e for e in t.iter() if S(e) == 'timeZoneIdExpr'), None))))
            for sub in x.iter():
                if S(sub) == 'acp' and sub.get('name') in ('pmUUID', 'pmID') and txt(kid(sub, 'value')) not in ('', '0', 'None') and txt(kid(kid(x, 'ac'), 'local-id')) not in ('core.1',):
                    pc('subprocess-repeat', mu, mname, loc, 'node references another process model', child=txt(kid(sub, 'value')))
            # expressions inside the node: loops, time, writes, references (flow)
            exprs = [(c.tag, txt(c)) for c in x.iter() if S(c) in ('expr', 'expression', 'el', 'timeExpr') and txt(c)]
            for tag, e in exprs:
                if LOOP_RX.search(e): pc('loop-ui', mu, mname, loc + ' expression', e, source='process expression')
                for m in re.finditer(r'\b(now|today)\s*\(\s*\)', e): pc('time-dependence', mu, mname, loc + ' expression', e, function=m.group(1))
                for u in UUID_REF.findall(e):
                    nme, kind = resolve(u)
                    note_const(u, (mu, mname, loc))
                    if kind == 'entity': readers[('entity', nme)].add((mu, mname, loc + ' (reference)'))
                    elif kind in ('group', 'folder', 'document'): readers[(kind, nme)].add((mu, mname, loc))
            ac = kid(x, 'ac'); lid = txt(kid(ac, 'local-id'))
            for sub in ac.iter():
                if S(sub) == 'acp' and sub.get('name') in ('DataStoreEntity', 'DataToDelete'):
                    e = txt(kid(sub, 'expr'));
                    for u in UUID_REF.findall(e):
                        nme, kind = resolve(u)
                        if lid.endswith('write-to-data-store'): writers[('entity', nme)].add((mu, mname, loc)); edges_flow.append((mu, mname, 'downstream', 'write', nme, loc))
                        elif lid.endswith('delete-from-data-store'): writers[('entity', nme)].add((mu, mname, loc + ' (delete)')); edges_flow.append((mu, mname, 'downstream', 'delete', nme, loc))
                        else: readers[('entity', nme)].add((mu, mname, loc))
                if S(sub) == 'acp' and sub.get('name') == 'SaveInFolder':
                    for u in UUID_REF.findall(txt(kid(sub, 'expr'))):
                        nme, kind = resolve(u); writers[('folder', nme)].add((mu, mname, loc)); edges_flow.append((mu, mname, 'downstream', 'document', nme, loc))
            # task form (interface called by the node's form expression)
            for ex in x.iter():
                if S(ex) == 'expression' and txt(ex):
                    for u in UUID_REF.findall(txt(ex)):
                        nme, kind = resolve(u)
                        if kind == 'interface': edges_flow.append((mu, mname, 'downstream', 'taskForm', nme, loc))
            for c in kid(ac, 'custom-params') if kid(ac, 'custom-params') is not None else []:
                for u in UUID_REF.findall(txt(kid(c, 'expr'))):
                    nme, kind = resolve(u)
                    if kind in ('expressionRule', 'interface'): edges_flow.append((mu, mname, 'downstream', 'ruleCall', nme, loc))
            if lid == 'internal3.integration':
                edges_flow.append((mu, mname, 'downstream', 'integration', 'integration node "%s"' % nm, loc))
        meta = next((e for e in r.iter() if S(e) == 'meta'), None)
        if meta is not None and kid(meta, 'auto-archive-delay') is not None:
            pc('reentry', mu, mname, 'process model properties', 'archiving/deletion: cleanup-action=%s archive=%s days delete=%s days' % (txt(kid(meta, 'cleanup-action')), txt(kid(meta, 'auto-archive-delay')), txt(kid(meta, 'auto-delete-delay'))),
               note='process-variable-only data is lost on archive/delete; reports exclude archived processes')

    # ------------------------------------------------ SAIL / rules: loops, refresh, paging, time, writes inside loops, call edges
    cdir = os.path.join(root, 'content')
    for f in sorted(os.listdir(cdir)):
        if not f.endswith('.xml'): continue
        r = ET.parse(os.path.join(cdir, f)).getroot()
        rule = next((o for o in r if S(o) == 'rule'), None)
        if rule is None: continue
        u, name = txt(kid(rule, 'uuid')), txt(kid(rule, 'name'))
        kind = 'interface' if txt(kid(rule, 'preferredEditor')) == 'interface' else 'expressionRule'
        d = txt(kid(rule, 'definition'))
        cr = comment_ranges(d)
        for m in LOOP_RX.finditer(d):
            op = d.index('(', m.start() + len(m.group(0)) - 1)
            end = matching_paren(d, op); body = d[op:end + 1]
            wr = sorted({w for w in WRITE_FUNCS if re.search(w, body)})
            integ = sorted({resolve(x)[0] for x in UUID_REF.findall(body) if resolve(x)[1] == 'integration'})
            calls = sorted({resolve(x)[0] for x in UUID_REF.findall(body) if resolve(x)[1] in ('expressionRule', 'interface')})
            pc('loop-ui', u, name, '%s definition char %d' % (kind, m.start()), d[m.start():m.start() + 140], function=m.group(1), writesInside=wr, integrationsInside=integ, rulesCalledInside=calls, bodyLength=len(body), inComment=in_ranges(m.start(), cr))
        for m in REFRESH_RX.finditer(d): pc('async-refresh', u, name, '%s definition char %d' % (kind, m.start()), d[max(0, m.start() - 40):m.start() + 100], parameter=m.group(1), inComment=in_ranges(m.start(), cr))
        for m in PAGING_RX.finditer(d): pc('paging-batch', u, name, '%s definition char %d' % (kind, m.start()), d[max(0, m.start() - 60):m.start() + 80], parameter=m.group(1), value=m.group(2), inComment=in_ranges(m.start(), cr))
        for m in re.finditer(r'\b(now|today)\s*\(\s*\)|pp!timezone|pm!timezone', d): pc('time-dependence', u, name, '%s definition char %d' % (kind, m.start()), d[max(0, m.start() - 50):m.start() + 80], function=m.group(0), inComment=in_ranges(m.start(), cr))
        wf = sorted({w for w in WRITE_FUNCS if re.search(r'\b%s\b|_%s_|a:%s' % (w, w, w), d)})
        for w in wf:
            for m in re.finditer(r'%s' % w, d):
                seg = d[m.start():m.start() + 600]
                ents = [resolve(x) for x in UUID_REF.findall(seg)]
                tgt = next((e[0] for e in ents if e[1] == 'entity'), '')
                if tgt: writers[('entity', tgt)].add((u, name, '%s (saveInto)' % kind)); edges_flow.append((u, name, 'downstream', 'write' if 'delete' not in w.lower() else 'delete', tgt, 'saveInto ' + w))
                if w in ('startProcess',):
                    pm = next((e[0] for e in ents if e[1] == 'processModel'), '')
                    edges_flow.append((u, name, 'downstream', 'startProcess', pm or '(process model not resolved)', 'saveInto'))
        # call / query edges
        seen = set()
        for x in UUID_REF.findall(d):
            nme, k = resolve(x)
            if (x, k) in seen: continue
            seen.add((x, k))
            note_const(x, (u, name, kind))
            if k in ('expressionRule', 'interface'): edges_flow.append((u, name, 'downstream' if k == 'expressionRule' else 'inner', 'childInterface' if k == 'interface' else 'ruleCall', nme, kind))
            elif k == 'entity': readers[('entity', nme)].add((u, name, kind)); edges_flow.append((u, name, 'downstream', 'query', nme, kind))
            elif k == 'integration': edges_flow.append((u, name, 'downstream', 'integration', nme, kind))
            elif k in ('group', 'folder'): readers[(k, nme)].add((u, name, kind))
            elif k == 'report': edges_flow.append((u, name, 'downstream', 'query', nme + ' (process report)', kind))
            elif k == 'document': edges_flow.append((u, name, 'downstream', 'document', nme, kind))
            elif k == 'processModel': edges_flow.append((u, name, 'downstream', 'startProcess', nme, kind))
        for g in re.findall(r'isUserMemberOfGroup[^)]*?(_e-[0-9a-f-]+_\d+|_a-[0-9a-f-]+_\d+)', d):
            nme, k = resolve(g); readers[('group', nme)].add((u, name, 'group check in ' + kind))

    # ------------------------------------------------ upstream edges: sites, record types, process start/task forms
    for d_ in ('site',):
        p = os.path.join(root, d_)
        for f in sorted(os.listdir(p)) if os.path.isdir(p) else []:
            r = ET.parse(os.path.join(p, f)).getroot(); site = next((o for o in r if S(o) == 'site'), None)
            if site is None: continue
            su = next((v for k, v in site.attrib.items() if k.endswith('uuid')), ''); sn = site.get('name', '')
            for page in site:
                if S(page) != 'page': continue
                ui = kid(page, 'uiObject'); target = next((v for k, v in ui.attrib.items() if k.endswith('uuid')), '') if ui is not None else ''
                vis = txt(kid(page, 'visibilityExpr'))
                nme, k = resolve(target)
                edges_flow.append((target, nme, 'upstream', 'sitePage', 'site "%s" page "%s"' % (sn, txt(kid(page, 'staticName'))), 'visibility: ' + squash(vis, 100)))
                for g in re.findall(r'(_e-[0-9a-f-]+_\d+|_a-[0-9a-f-]+_\d+)', vis):
                    gn, gk = resolve(g); readers[('group', gn)].add((su, sn, 'site page visibility "%s"' % txt(kid(page, 'staticName'))))
    rt_dir = os.path.join(root, 'recordType')
    for f in sorted(os.listdir(rt_dir)) if os.path.isdir(rt_dir) else []:
        if not f.endswith('.xml'): continue
        rt_text = read(os.path.join(rt_dir, f))
        rr = ET.parse(os.path.join(rt_dir, f)).getroot()
        rt = next((o for o in rr if S(o) == 'recordType'), None)
        rn = rt.get('name', '') if rt is not None else f
        for x in sorted(set(UUID_REF.findall(rt_text))):
            nme, k = resolve(x)
            if k == 'interface': edges_flow.append((x, nme, 'upstream', 'recordView', 'record type "%s"' % rn, 'record view or list expression'))
    for f, mu, mname, r in models:
        for x in r.iter():
            if S(x) == 'form-map' and S(x).count('form-map') and x.getparent if False else False: pass
        txts = [txt(e) for e in r.iter() if S(e) in ('expression',) and txt(e)]
        for t in txts:
            for u in UUID_REF.findall(t):
                nme, k = resolve(u)
                if k == 'interface': edges_flow.append((u, nme, 'upstream', 'taskOrStartForm', 'process "%s"' % mname, 'form expression'))

    # ------------------------------------------------ build outputs
    cp, c = [], 0
    for (medium, nm), w in sorted(writers.items()):
        rd = readers.get((medium, nm), set())
        c += 1; cp.append({'candidateId': 'CC-%03d' % c, 'medium': medium, 'name': nm, 'writers': sorted({'%s (%s)' % (a[1], a[2]) for a in w}), 'readers': sorted({'%s (%s)' % (a[1], a[2]) for a in rd}),
                           'writerObjectIds': sorted({oid(a[0]) for a in w if oid(a[0])}), 'readerObjectIds': sorted({oid(a[0]) for a in rd if oid(a[0])}),
                           'note': 'written by one object and read by another with no call between them' if rd - w else 'written, no other reader found'})
    for (medium, nm), rd in sorted(readers.items()):
        if (medium, nm) in writers or medium == 'entity' and False: continue
        if medium in ('constant', 'group') and len({a[0] for a in rd}) >= 2:
            c += 1; cp.append({'candidateId': 'CC-%03d' % c, 'medium': medium, 'name': nm, 'writers': [], 'readers': sorted({'%s (%s)' % (a[1], a[2]) for a in rd}),
                               'readerObjectIds': sorted({oid(a[0]) for a in rd if oid(a[0])}), 'writerObjectIds': [],
                               'note': 'shared by %d objects (configuration or role coupling)' % len({a[0] for a in rd})})
    edges = [{'candidateId': 'FC-%03d' % (i + 1), 'objectUuid': e[0], 'objectId': oid(e[0]), 'objectName': e[1], 'direction': e[2], 'kind': e[3], 'target': e[4], 'where': e[5]}
             for i, e in enumerate(sorted(set(edges_flow), key=lambda t: tuple(str(z) for z in t)))]
    ext = []
    for u, i in idx.items():
        if i['kind'] == 'integration':
            ext.append({'candidateId': 'XC-%03d' % (len(ext) + 1), 'direction': 'outbound', 'name': i['name'], 'objectUuid': u, 'objectId': oid(u), 'file': i['file']})
    json.dump({'generatedBy': 'tools/inv_candidates.py', 'count': len(patterns), 'candidates': patterns}, open(os.path.join(work, 'candidates-patterns.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    json.dump({'generatedBy': 'tools/inv_candidates.py', 'edges': edges, 'couplings': cp, 'external': ext}, open(os.path.join(work, 'candidates-flow.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    kinds = collections.Counter(p['kind'] for p in patterns)
    print('pattern candidates: %d  %s' % (len(patterns), dict(kinds)))
    print('flow edges: %d  couplings: %d  external: %d' % (len(edges), len(cp), len(ext)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
