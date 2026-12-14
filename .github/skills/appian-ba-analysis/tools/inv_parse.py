"""Deterministic parser for an Appian export (21.4 style). Produces work/parsed.json and work/sourceManifest.json (V3 contract: keyed by uuid, sha256 per file, versionId, Appian version from META-INF/MANIFEST.MF).
Usage: python -I inv_parse.py <export_dir> <out_json> [--stream] [--expr-dir <dir>] [--app-code <APP>] [--manifest-out <file>]
Everything here is mechanical (no judgement): objects, role maps, reference edges, process-model structure,
system-function usage, XSD fields.  Judgement is written by the agent into the pass files (see README.md).

With --stream, objects are written incrementally via JSON Lines to <out_json>.jsonl and assembled
at the end. This keeps memory constant regardless of export size.

With --expr-dir <dir>, large process-model node expressions are saved to separate .sail files
in that directory instead of being inlined in parsed.json. This mirrors the MCP expressionFilePath behaviour.
Handles SSDM-era export types: tempoReport/ and webApi/ subdirectories.
"""
import os, re, sys, json, collections, urllib.parse
import xml.etree.ElementTree as ET

A = sys.argv[1] if len(sys.argv) > 1 else None
OUT = sys.argv[2] if len(sys.argv) > 2 else None
if A is None or OUT is None:
    print(__doc__); sys.exit(2)
STREAM = '--stream' in sys.argv
EXPR_DIR = sys.argv[sys.argv.index('--expr-dir') + 1] if '--expr-dir' in sys.argv else None
SAIL_THRESHOLD = 2000  # characters: save to expr/ file if expression exceeds this
NS = '{http://www.appian.com/ae/types/2009}'


def strip(t):
    return t.split('}')[-1]


def txt(e):
    return (e.text or '').strip() if e is not None else ''


GROUPS = {}   # uuid -> name
OBJ = collections.OrderedDict()   # uuid -> record


def role_map(root):
    out = []
    for role in root.iter('role'):
        gs = [g.text for g in role.iter('groupUuid')]
        us = [u.text for u in role.iter('userUuid')]
        out.append({'role': role.get('name'), 'inherit': role.get('inherit'), 'groups': gs, 'users': us})
    return out


def read(path):
    return open(path, encoding='utf-8').read()


# ---------------- groups first (name index)
for fn in sorted(os.listdir(f'{A}/group')):
    g = ET.parse(f'{A}/group/{fn}').getroot()
    o = g.find('group')
    GROUPS[o.findtext('uuid')] = o.findtext('name')

# ---------------- application
app_file = os.listdir(f'{A}/application')[0]
app_root = ET.parse(f'{A}/application/{app_file}').getroot()
app = app_root.find('application')
# only the <associatedObjects> block (objects), not <associatedApplications>
assoc_block = app.find('associatedObjects')
associated = {}
for item in assoc_block.iter('item'):
    associated[item.findtext('type')] = [u.text for u in item.iter('uuid')]

OBJ[app.findtext('uuid')] = dict(
    kind='application', name=app.findtext('name'), uuid=app.findtext('uuid'), description=app.findtext('description'),
    parent=app.findtext('parentUuid'), file=f'application/{app_file}', roles=role_map(app_root),
    extra=dict(urlIdentifier=app.findtext('urlIdentifier'), prefix=app.findtext('prefix'), published=app.findtext('published')))

# ---------------- content
for fn in sorted(os.listdir(f'{A}/content')):
    if not fn.endswith('.xml'):
        continue
    raw = read(f'{A}/content/{fn}')
    root = ET.fromstring(raw)
    o = root[1]
    kind = strip(o.tag)
    rec = dict(kind=kind, name=o.findtext('name'), uuid=o.findtext('uuid'), description=(o.findtext('description') or '').strip(),
               parent=o.findtext('parentUuid'), file=f'content/{fn}', roles=role_map(root), raw_len=len(raw))
    rec['definition'] = o.findtext('definition') or ''
    rec['inputs'] = [{'name': n.findtext('name'), 'type': (n.findtext('type/name') or '').replace('?list', '[]')} for n in o.findall('namedTypedValue')]
    tv = o.find('typedValue')
    if kind == 'constant' and tv is not None:
        rec['const_type'] = tv.findtext('type/name')
        v = tv.find('value')
        rec['const_value_xml'] = re.sub(r'\s+', ' ', ET.tostring(v, encoding='unicode')).strip() if v is not None else None
        rec['const_values'] = [e.text for e in (v.iter() if v is not None else []) if e.text and e.text.strip()]
        rec['env_specific'] = (o.findtext('isEnvironmentSpecific') == 'true')
    if kind == 'document':
        f = o.find('file')
        rec['doc_file'] = ET.tostring(f, encoding='unicode')[:300] if f is not None else None
    if kind == 'outboundIntegration':
        rec['integrationType'] = o.findtext('integrationType')
        rec['connectedSystemUuid'] = o.findtext('connectedSystemUuid')
        rec['isWrite'] = o.findtext('isWrite')
        rec['raw_xml'] = raw
        rec['http'] = {k: (m.group(1).strip() if (m := re.search(rx, raw)) else None) for k, rx in (
            ('method', r'<method[^>]*>([^<]+)</method>'), ('path', r'<(?:relativePath|path)[^>]*>([^<]+)</(?:relativePath|path)>'),
            ('timeout', r'<timeout[^>]*>(\d+)</timeout>'))}      # observed integration settings (schema 3.0: externalInterfaces.method/path/timeout)
    if kind == 'report':
        rec['raw_xml'] = raw
    OBJ[rec['uuid']] = rec

# ---------------- data store + entities
ENT = {}
if os.path.isdir(f'{A}/dataStore'):
    for fn in os.listdir(f'{A}/dataStore'):
        root = ET.parse(f'{A}/dataStore/{fn}').getroot()
        d = root.find('dataStore')
        ents = [dict(uuid=e.findtext('uuid'), name=e.findtext('name'), type=e.findtext('type')) for e in d.iter('entity')]
        for e in ents:
            ENT[e['uuid']] = e
        OBJ[d.findtext('uuid')] = dict(kind='dataStore', name=d.findtext('name'), uuid=d.findtext('uuid'), description=d.findtext('description'),
                                       file=f'dataStore/{fn}', roles=role_map(root),
                                       extra=dict(dataSourceKey=d.findtext('dataSourceKey'), autoUpdateSchema=d.findtext('autoUpdateSchema'), entities=ents))

# ---------------- connected systems
if os.path.isdir(f'{A}/connectedSystem'):
    for fn in os.listdir(f'{A}/connectedSystem'):
        raw = read(f'{A}/connectedSystem/{fn}')
        root = ET.fromstring(raw)
        c = root.find('connectedSystem')
        OBJ[c.findtext('uuid')] = dict(kind='connectedSystem', name=c.findtext('name'), uuid=c.findtext('uuid'), description=(c.findtext('description') or '').strip(),
                                       file=f'connectedSystem/{fn}', roles=role_map(root),
                                       extra=dict(integrationType=c.findtext('integrationType'),
                                                  authType=re.search(r'<authType[^>]*>([^<]*)<', raw).group(1) if re.search(r'<authType[^>]*>([^<]*)<', raw) else None))

# ---------------- groups as objects
for fn in sorted(os.listdir(f'{A}/group')):
    root = ET.parse(f'{A}/group/{fn}').getroot()
    o = root.find('group')
    OBJ[o.findtext('uuid')] = dict(kind='group', name=o.findtext('name'), uuid=o.findtext('uuid'), description=o.findtext('description'),
                                   parent=o.findtext('parentUuid'), file=f'group/{fn}', roles=[],
                                   extra=dict(memberPolicy=o.findtext('memberPolicy'), viewingPolicy=o.findtext('viewingPolicy'),
                                              groupType=o.findtext('groupTypeUuid'),
                                              memberGroups=[g.text for g in root.find('members').iter('groupUuid')]))

# ---------------- process model folders
for fn in sorted(os.listdir(f'{A}/processModelFolder')):
    root = ET.parse(f'{A}/processModelFolder/{fn}').getroot()
    o = root.find('processModelFolder')
    OBJ[o.findtext('uuid')] = dict(kind='processModelFolder', name=o.findtext('name'), uuid=o.findtext('uuid'), description=o.findtext('description'),
                                   file=f'processModelFolder/{fn}', roles=role_map(root))

# ---------------- tempo reports (SSDM-era: Appian reports stored in tempoReport/)
if os.path.isdir(f'{A}/tempoReport'):
    for fn in sorted(os.listdir(f'{A}/tempoReport')):
        if not fn.endswith('.xml'):
            continue
        try:
            raw = read(f'{A}/tempoReport/{fn}')
            root = ET.fromstring(raw)
            o = root[1] if len(root) > 1 else root
            kind = strip(o.tag)
            name = o.findtext('name') or fn
            uuid = o.findtext('uuid') or fn[:-4]
            OBJ[uuid] = dict(kind='report', name=name, uuid=uuid, description=(o.findtext('description') or '').strip(),
                           parent=o.findtext('parentUuid'), file=f'tempoReport/{fn}', roles=role_map(root), raw_xml=raw)
        except Exception as e:
            print(f'Warning: could not parse tempoReport/{fn}: {e}', file=sys.stderr)

# ---------------- web APIs (SSDM-era: REST endpoints)
if os.path.isdir(f'{A}/webApi'):
    for fn in sorted(os.listdir(f'{A}/webApi')):
        if not fn.endswith('.xml'):
            continue
        try:
            raw = read(f'{A}/webApi/{fn}')
            root = ET.fromstring(raw)
            o = root[1] if len(root) > 1 else root
            kind = strip(o.tag)
            name = o.findtext('name') or fn
            uuid = o.findtext('uuid') or fn[:-4]
            OBJ[uuid] = dict(kind='webApi', name=name, uuid=uuid, description=(o.findtext('description') or '').strip(),
                           parent=o.findtext('parentUuid'), file=f'webApi/{fn}', roles=role_map(root), raw_xml=raw,
                           extra=dict(httpMethod=o.findtext('httpMethod'), path=o.findtext('path'),
                                      isWrite=o.findtext('isWrite'), integrationType=o.findtext('integrationType')))
        except Exception as e:
            print(f'Warning: could not parse webApi/{fn}: {e}', file=sys.stderr)

# ---------------- record type, site
for fn in os.listdir(f'{A}/recordType'):
    raw = read(f'{A}/recordType/{fn}')
    root = ET.fromstring(raw)
    r = root.find('recordType')
    fields = [dict(uuid=f.findtext('uuid'), name=f.findtext('fieldName'), column=f.findtext('sourceFieldName'), sqlType=f.findtext('sourceFieldType'),
                   type=strip(f.findtext('type') or ''), isRecordId=f.findtext('isRecordId')) for f in root.iter('field')]
    sc = root.find('.//' + NS + 'sourceConfiguration')
    rec_uuid = r.get(NS + 'uuid')
    src_elem = root.find('.//' + NS + 'source')
    if sc is not None:
        source = strip(src_elem.get('{http://www.w3.org/2001/XMLSchema-instance}type') or '') if src_elem is not None else ''
        sourceType = sc.findtext('sourceType') or ''
        sourceName = sc.findtext('friendlyName') or ''
        refreshSchedule = re.sub(r'\s+', ' ', ET.tostring(sc.find('refreshSchedule'), encoding='unicode')) if sc.find('refreshSchedule') is not None else ''
    else:
        source = ''
        sourceType = ''
        sourceName = ''
        refreshSchedule = ''
    OBJ[rec_uuid] = dict(kind='recordType', name=r.get('name'), uuid=rec_uuid, description='', file=f'recordType/{fn}',
                       roles=role_map(root), raw=raw, definition=raw,
                       extra=dict(source=source, sourceType=sourceType, sourceName=sourceName,
                                  refreshSchedule=refreshSchedule, fields=fields,
                                  detailView=dict(name=txt(root.find('.//' + NS + 'detailViewCfg/' + NS + 'nameExpr')), ui=txt(root.find('.//' + NS + 'detailViewCfg/' + NS + 'uiExpr'))),
                                  layout=txt(root.find('.//' + NS + 'layoutType'))))
for fn in os.listdir(f'{A}/site'):
    raw = read(f'{A}/site/{fn}')
    root = ET.fromstring(raw)
    s = root.find('site')
    pages = []
    for p in s.findall('page'):
        ui = p.find('uiObject')
        pages.append(dict(name=p.findtext('staticName'), urlStub=p.findtext('urlStub'), target=ui.get(NS + 'uuid'), targetType=ui.get('{http://www.w3.org/2001/XMLSchema-instance}type'),
                          visibility=re.sub(r'\s+', ' ', p.findtext('visibilityExpr') or '')))
    OBJ[s.get(NS + 'uuid')] = dict(kind='site', name=s.get('name'), uuid=s.get(NS + 'uuid'), description=s.findtext('description'), file=f'site/{fn}', roles=role_map(root),
                                   raw=raw, definition=raw, extra=dict(pages=pages, urlStub=s.findtext('urlStub'), logo=s.find('logoRef').get(NS + 'uuid'), favicon=s.find('faviconRef').get(NS + 'uuid')))

# ---------------- datatypes (XSD)
for fn in sorted(os.listdir(f'{A}/datatype')):
    name = urllib.parse.unquote(fn[:-4])
    raw = read(f'{A}/datatype/{fn}')
    root = ET.fromstring(raw)
    ct = root.find('{http://www.w3.org/2001/XMLSchema}complexType')
    if ct is None:
        continue  # skip non-complexType XSDs
    table_m = re.search(r'@Table\(name="([^"]+)"', raw)
    table = table_m.group(1) if table_m else None
    fields = []
    for el in ct.iter('{http://www.w3.org/2001/XMLSchema}element'):
        ann = ' '.join((a.text or '') for a in el.iter('{http://www.w3.org/2001/XMLSchema}appinfo'))
        col = re.search(r'name="([^"]+)"', ann)
        cd = re.search(r'columnDefinition="([^"]+)"', ann)
        fields.append(dict(field=el.get('name'), xsdType=strip(el.get('type')), column=col.group(1) if col else None, columnDefinition=cd.group(1) if cd else None,
                           id='@Id' in ann, generated='@GeneratedValue' in ann, notNull='nullable=false' in ann))
    doc = re.search(r'<!\[CDATA\[(.*?)\]\]>', raw, re.S)
    OBJ[name] = dict(kind='datatype', name=name.split('}')[-1], uuid=name, description=doc.group(1) if doc else '', file=f'datatype/{fn}', roles=[],
                     extra=dict(table=table, fields=fields))

# ---------------- process models
PM = {}
for fn in sorted(os.listdir(f'{A}/processModel')):
    raw = read(f'{A}/processModel/{fn}')
    root = ET.fromstring(raw)
    pm = [e for e in root.iter() if strip(e.tag) == 'pm'][0]
    meta = pm.find('{*}meta')

    def loc(e):
        if e is None:
            return ''
        best = ''
        for pair in e.iterfind('.//{*}pair'):
            l = pair.find('{*}locale')
            v = pair.find('{*}value')
            t = (v.text or '').strip() if v is not None and v.text else ''
            if l is not None and l.get('lang') == 'en' and t:
                return t
            if t and not best:
                best = t
        return best

    uuid = txt(meta.find('{*}uuid'))
    name = loc(meta.find('{*}name'))
    notif = meta.find('{*}pm-notification-settings')
    pvs = []
    for pv in pm.find('{*}pvs'):
        val = pv.find('{*}value')
        pvs.append(dict(name=pv.get('name'), type=(val.get('{http://www.w3.org/2001/XMLSchema-instance}type') if val is not None else '') or '',
                        parameter=txt(pv.find('{*}parameter')) == 'true', default=(val.text or '').strip() if val is not None and val.text else ''))
    lanes = [txt(l.find('{*}laneLabel')) for l in pm.find('{*}lanes')]
    nodes = {}
    for node in pm.find('{*}nodes'):
        gid = txt(node.find('{*}guiId'))
        ac = node.find('{*}ac')
        cls = txt(ac.find('{*}name'))
        n = dict(id=gid, name=loc(node.find('{*}fname')), display=loc(node.find('{*}display')), cls=cls, lane=int(txt(node.find('{*}lane')) or 0), exprs=[], outputs=[], flows=[],
                 assignees=[], form=None, timers=[], refs=[], xml=ET.tostring(node, encoding='unicode'))
        for acp in ac.find('{*}acps').iterfind('.//{*}acp'):
            ex = txt(acp.find('{*}expr'))
            v = acp.find('{*}value')
            ref = ''
            if v is not None:
                for k, val in v.attrib.items():
                    if k.endswith('}id'):
                        ref = val
            vv = (v.text or '').strip() if v is not None and v.text else ''
            if ex or ref or (vv and acp.get('name') in ('defaultNode', 'node', 'label')):
                entry = dict(param=acp.get('name'), expr=ex, value=vv, ref=ref)
                # SAIL offloading: save large expressions to expr/ files
                if EXPR_DIR and ex and len(ex) > SAIL_THRESHOLD:
                    sail_name = '%s_node_%s.sail' % (uuid, gid)
                    sail_path = os.path.join(EXPR_DIR, sail_name)
                    os.makedirs(EXPR_DIR, exist_ok=True)
                    with open(sail_path, 'w', encoding='utf-8') as sf:
                        sf.write(ex)
                    entry['exprFile'] = sail_name
                    entry['expr'] = ex[:200]  # keep first 200 chars as preview
                n['exprs'].append(entry)
        for cp in ac.find('{*}custom-params'):
            n['exprs'].append(dict(param='custom:' + (cp.get('name') or ''), expr=txt(cp.find('{*}expr')), value='', assignToPv=txt(cp.find('{*}assign-to-pv'))))
        for oe in ac.find('{*}output-exprs'):
            n['outputs'].append((oe.text or '').strip())
        asg = node.find('{*}assignments')
        if asg is not None:
            for ae in asg.iterfind('{*}assignee'):
                n['assignees'].append(dict(type=txt(ae.find('{*}type')), privilege=txt(ae.find('{*}privilege')),
                                           text=re.sub(r'\s+', ' ', ' '.join((x.text or '') for x in ae.iter() if x.text and x.text.strip()))))
        for form in ac.iterfind('.//{*}form'):
            ii = form.find('{*}interfaceInformation')
            if ii is not None and txt(form.find('{*}enabled')) == 'true':
                n['form'] = dict(name=txt(ii.find('{*}name')), uuid=txt(ii.find('{*}uuid')),
                                 inputs=[(txt(ri.find('{*}name')), txt(ri.find('{*}value'))) for ri in ii.iterfind('.//{*}ruleInput')])
        for tag in ('pre-triggers', 'exception-flow', 'event-producers'):
            e = node.find('{*}' + tag)
            if e is not None and len(e):
                n['timers'].append(dict(where=tag, xml=re.sub(r'\s+', ' ', re.sub(r' xmlns:\w+="[^"]+"', '', ET.tostring(e, encoding='unicode')))))
        for c in node.find('{*}connections'):
            n['flows'].append(dict(to=txt(c.find('{*}to')), label=txt(c.find('{*}flowLabel')), chained=txt(c.find('{*}chained'))))
        ef = node.find('{*}exception-flow')
        if ef is not None:
            for c in ef.iterfind('{*}connection'):
                n['flows'].append(dict(to=txt(c.find('{*}to')), label='[exception/timer]', chained=txt(c.find('{*}chained'))))
        nodes[gid] = n
    # process-level form
    pform = None
    for form in pm.find('{*}form-map').iterfind('.//{*}form'):
        ii = form.find('{*}interfaceInformation')
        if ii is not None and txt(form.find('{*}enabled')) == 'true':
            pform = dict(name=txt(ii.find('{*}name')), uuid=txt(ii.find('{*}uuid')), inputs=[(txt(ri.find('{*}name')), txt(ri.find('{*}value'))) for ri in ii.iterfind('.//{*}ruleInput')])
    folder = txt(root.find('folderUuid'))
    PM[uuid] = dict(uuid=uuid, name=name, desc=loc(meta.find('{*}desc')), file=f'processModel/{fn}', folder=folder, processNameExpr=loc(meta.find('{*}process-name')),
                    alertRecipientsExpr=txt(notif.find('{*}recipients-exp')), notifyInitiator=txt(notif.find('{*}notify-initiator')), notifyOwner=txt(notif.find('{*}notify-owner')),
                    cleanup=txt(meta.find('{*}cleanup-action')), archiveDelayDays=txt(meta.find('{*}auto-archive-delay')), deleteDelayDays=txt(meta.find('{*}auto-delete-delay')),
                    timeZone=txt(meta.find('{*}timeZoneId')), pvs=pvs, lanes=lanes, nodes=nodes, startForm=pform, roles=role_map(root.find('roleMap')) if root.find('roleMap') is not None else [])
    OBJ[uuid] = dict(kind='processModel', name=name, uuid=uuid, description=PM[uuid]['desc'], parent=folder, file=f'processModel/{fn}', roles=PM[uuid]['roles'], raw=raw)

# ---------------- resolve helpers
IDX = {u: o['name'] for u, o in OBJ.items()}
for u, e in ENT.items():
    IDX[u] = 'Data Store / ' + e['name']
for RT in [o for o in OBJ.values() if o['kind'] == 'recordType']:
    for f in RT['extra']['fields']:
        IDX[f['uuid']] = RT['name'] + '.' + f['name']

KIND_TO_TYPE = {'rule': 'rule', 'constant': 'constant'}
UUID_PAT = re.compile(r'_[aegh]-[0-9a-f]{4,}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]+_\d+|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')


def clean(text):
    """strip comments and string literals for function counting"""
    text = re.sub(r'/\*.*?\*/', ' ', text, flags=re.S)
    text = re.sub(r'"(?:[^"\\]|\\.|"")*"', '""', text)
    return text


FN_COUNT = collections.Counter()
FN_BY_OBJ = collections.defaultdict(collections.Counter)


def count_functions(text, owner):
    nocomment = re.sub(r'/\*.*?\*/', ' ', text, flags=re.S)
    for m in re.finditer(r'#"SYSTEM_SYSRULES_([A-Za-z0-9]+?)(?:_v\d+)?"', nocomment):
        FN_COUNT['SYSTEM_SYSRULES_' + m.group(1)] += 1
        FN_BY_OBJ[owner]['SYSTEM_SYSRULES_' + m.group(1)] += 1
    for m in re.finditer(r'okey=(a!\w+)', nocomment):
        FN_COUNT[m.group(1)] += 1
        FN_BY_OBJ[owner][m.group(1)] += 1
    t = clean(nocomment)
    for m in re.finditer(r'(?<![\w!.])(a!\w+)\s*\(', t):
        FN_COUNT[m.group(1)] += 1
        FN_BY_OBJ[owner][m.group(1)] += 1
    for m in re.finditer(r'(?<![\w!.:"#])([a-z][a-z0-9_]*)\s*\(', t):
        f = m.group(1)
        if f in ('or', 'and', 'not') or True:
            FN_COUNT['fn!' + f] += 1
            FN_BY_OBJ[owner]['fn!' + f] += 1


# ---------------- reference edges
EDGES = []   # dict(from,to,toLabel,context)


def add_edge(src, tgt, context, node=None, line=None):
    e = dict(src=src, tgt=tgt, context=context, node=node)
    if line:
        e['line'] = line          # 1-based line inside the object's definition text (V3: becomes dependencies[].locationRef 'line N')
    EDGES.append(e)


for u, o in OBJ.items():
    if o['kind'] in ('rule',):
        text = o['definition']
        count_functions(text, u)
        for m in re.finditer(r'#"(' + UUID_PAT.pattern + r')"', text):
            if m.group(1) in OBJ or m.group(1) in ENT:
                # context: 80 chars before
                s = text[max(0, m.start() - 160):m.start()]
                add_edge(u, m.group(1), re.sub(r'\s+', ' ', s)[-120:], line=text.count(chr(10), 0, m.start()) + 1)
        for m in re.finditer(r'urn:appian:record-type:v1:([0-9a-f-]{36})', text):
            add_edge(u, m.group(1), 'record-type reference (grid data / record link)', line=text.count(chr(10), 0, m.start()) + 1)
    elif o['kind'] == 'recordType':
        text = o['definition']
        count_functions(re.sub(r'<[^>]+>', ' ', text), u)
        for m in re.finditer(r'#"(' + UUID_PAT.pattern + r')"', text):
            if m.group(1) in OBJ:
                add_edge(u, m.group(1), 'record view / list view expression', line=text.count(chr(10), 0, m.start()) + 1)
    elif o['kind'] == 'site':
        for p in o['extra']['pages']:
            if p['target'] in OBJ:
                add_edge(u, p['target'], 'site page "%s"' % p['name'])
            for m in re.finditer(r'#"(' + UUID_PAT.pattern + r')"', p['visibility']):
                add_edge(u, m.group(1), 'page visibility "%s"' % p['name'])
        add_edge(u, o['extra']['logo'], 'site logo')
        add_edge(u, o['extra']['favicon'], 'site favicon')
    elif o['kind'] == 'constant':
        for v in o.get('const_values', []):
            if v in OBJ or v in ENT or v.split('@')[0] in ENT:
                add_edge(u, v, 'constant value')
        # data store entity constants:  ns0:id="entityUuid@dataStoreUuid"
        m = re.search(r'id="([0-9a-f-]{36})@(_a-[^"]+)"', o.get('const_value_xml') or '')
        if m:
            add_edge(u, m.group(1), 'constant value (data store entity)')
        m = re.search(r'id="([0-9a-f-]{36})"', o.get('const_value_xml') or '')
        if m and m.group(1) in OBJ:
            add_edge(u, m.group(1), 'constant value')
    elif o['kind'] == 'outboundIntegration':
        raw = o['raw_xml']
        count_functions(re.sub(r'<[^>]+>', ' ', raw), u)
        add_edge(u, o['connectedSystemUuid'], 'connected system')
        for m in re.finditer(r'#"(' + UUID_PAT.pattern + r')"', raw):
            add_edge(u, m.group(1), 'url expression')
    elif o['kind'] in ('report', 'webApi'):
        raw = o.get('raw_xml') or o.get('raw') or ''
        if raw:
            count_functions(re.sub(r'<[^>]+>', ' ', raw), u)
            for m in re.finditer(r'#"(' + UUID_PAT.pattern + r')"', raw):
                add_edge(u, m.group(1), '%s reference' % o['kind'])

# process model node edges
for uuid, pm in PM.items():
    for m in re.finditer(r'#"(' + UUID_PAT.pattern + r')"', pm['alertRecipientsExpr']):
        add_edge(uuid, m.group(1), 'process alert recipients', 'process-level')
    if pm['startForm']:
        add_edge(uuid, pm['startForm']['uuid'], 'start form', 'process-level')
    for gid, n in pm['nodes'].items():
        texts = [e['expr'] for e in n['exprs']] + n['outputs']
        count_functions('\n'.join(texts), uuid)
        label = f"node {gid} \"{n['name']}\" ({n['cls']})"
        for e in n['exprs']:
            for m in re.finditer(r'#"(' + UUID_PAT.pattern + r')"', e['expr']):
                add_edge(uuid, m.group(1), f"{label} / {e['param']}", gid)
            if e.get('ref'):
                add_edge(uuid, e['ref'], f"{label} / {e['param']}", gid)
        for ot in n['outputs']:
            for m in re.finditer(r'#"(' + UUID_PAT.pattern + r')"', ot):
                add_edge(uuid, m.group(1), f"{label} / output", gid)
        if n['form']:
            add_edge(uuid, n['form']['uuid'], f"{label} / task form", gid)
        for a in n['assignees']:
            for g in re.findall(r'_e-[0-9a-f-]+_\d+', a['text']):
                add_edge(uuid, g, f"{label} / assignment", gid)
        for t in n['timers']:
            for m in re.finditer(r'(_a-[0-9a-f-]+_\d+)', t['xml']):
                add_edge(uuid, m.group(1), f"{label} / timer", gid)
    # role map groups
    for r in pm['roles']:
        for g in r['groups']:
            add_edge(uuid, g, 'process model role ' + str(r['role']), 'security')

# role map edges for all objects
SEC_EDGES = []
for u, o in OBJ.items():
    for r in o.get('roles', []):
        for g in r['groups']:
            SEC_EDGES.append(dict(src=u, tgt=g, role=r['role'], inherit=r['inherit']))

# resolve edges
resolved = []
for e in EDGES:
    t = e['tgt']
    if t in ENT:
        name = IDX[t]
    else:
        name = IDX.get(t)
    resolved.append(dict(e, tgtName=name, srcName=IDX.get(e['src'])))

# unresolved UUIDs inside object text (excluding history, associated objects, internal node ids)
unres = collections.defaultdict(set)
for root_, _, files in os.walk(A):
    for fn in files:
        if not fn.endswith('.xml') or 'META-INF' in root_:
            continue
        t = read(os.path.join(root_, fn))
        t = re.sub(r'<history>.*?</history>', '', t, flags=re.S)
        t = re.sub(r'<versionUuid[^>]*>[^<]*</versionUuid>', '', t)
        t = re.sub(r'<associatedObjects>.*?</associatedObjects>', '', t, flags=re.S)
        t = re.sub(r'<associatedApplications>.*?</associatedApplications>', '', t, flags=re.S)
        for m in set(UUID_PAT.findall(t)):
            if m not in IDX:
                unres[m].add(os.path.join(root_, fn).replace(A, '').replace('\\', '/'))
# process model internal node/trigger ids look like 000Xe...-7f0000014e7a: not references
unres_final = {k: sorted(v) for k, v in unres.items()}

# data store entity usage per constant
ENT_CONST = {}
for u, o in OBJ.items():
    if o['kind'] == 'constant' and o.get('const_type') == 'DataStoreEntity':
        m = re.search(r'id="([0-9a-f-]{36})@', o.get('const_value_xml') or '')
        if m:
            ENT_CONST[u] = m.group(1)

# ---------------- per-object source facts for the manifest (V3): sha256 of the raw file, versionId (<versionUuid> of the haul), Appian version
import hashlib


def detect_appian_version(app_dir):
    """Appian version of the export from META-INF/MANIFEST.MF ('Appian-Version: 21.4.400.0' -> '21.4'); 'UNKNOWN' when absent."""
    try:
        for line in open(os.path.join(app_dir, 'META-INF', 'MANIFEST.MF'), encoding='utf-8', errors='replace'):
            m = re.match(r'\s*Appian-Version:\s*(\d+)\.(\d+)', line)
            if m:
                return '%s.%s' % (m.group(1), m.group(2))
    except OSError:
        pass
    return 'UNKNOWN'


APPIAN_VERSION = detect_appian_version(A)
FILE_META = {}
for u, o in OBJ.items():
    p_ = os.path.join(A, o.get('file') or '')
    meta = {'sha256': None, 'versionId': None}
    if o.get('file') and os.path.isfile(p_):
        data = open(p_, 'rb').read()
        meta['sha256'] = hashlib.sha256(data).hexdigest()
        m_ = re.search(rb'<versionUuid[^>]*>([^<]*)</versionUuid>', data[:4000])
        meta['versionId'] = m_.group(1).decode('utf-8', 'replace').strip() if m_ else None
    FILE_META[u] = meta
    o['versionId'] = meta['versionId']
    o['appianVersion'] = APPIAN_VERSION

parsed = dict(
    objects={u: {k: v for k, v in o.items() if k not in ('raw', 'raw_xml')} for u, o in OBJ.items()},
    entities=ENT, groups=GROUPS, processModels={u: {k: v for k, v in p.items()} for u, p in PM.items()},
    edges=resolved, secEdges=SEC_EDGES, associated=associated,
    functionCounts=FN_COUNT.most_common(), functionByObj={k: dict(v) for k, v in FN_BY_OBJ.items()},
    unresolvedUuids=unres_final, entityConstants=ENT_CONST)
# nodes' xml is bulky; drop
for p in parsed['processModels'].values():
    for n in p['nodes'].values():
        n.pop('xml', None)

if STREAM:
    # Streaming mode: write JSON Lines first, then assemble
    jsonl_path = OUT + '.jsonl'
    with open(jsonl_path, 'w', encoding='utf-8') as f:
        for u, o in parsed['objects'].items():
            json.dump({'type': 'object', 'uuid': u, 'data': o}, f, default=list); f.write('\n')
        for u, p in parsed['processModels'].items():
            json.dump({'type': 'processModel', 'uuid': u, 'data': p}, f, default=list); f.write('\n')
        for e in parsed['edges']:
            json.dump({'type': 'edge', 'data': e}, f, default=list); f.write('\n')
        for e in parsed['secEdges']:
            json.dump({'type': 'secEdge', 'data': e}, f, default=list); f.write('\n')
        json.dump({'type': 'meta', 'data': {
            'entities': parsed['entities'], 'groups': parsed['groups'],
            'associated': parsed['associated'], 'functionCounts': parsed['functionCounts'],
            'functionByObj': parsed['functionByObj'], 'unresolvedUuids': parsed['unresolvedUuids'],
            'entityConstants': parsed['entityConstants']
        }}, f, default=list); f.write('\n')
    # Assemble from JSON Lines into parsed.json
    assembled = {'objects': {}, 'processModels': {}, 'edges': [], 'secEdges': [],
                 'entities': {}, 'groups': {}, 'associated': {}, 'functionCounts': [],
                 'functionByObj': {}, 'unresolvedUuids': {}, 'entityConstants': {}}
    for line in open(jsonl_path, encoding='utf-8'):
        row = json.loads(line)
        t = row['type']
        if t == 'object':
            assembled['objects'][row['uuid']] = row['data']
        elif t == 'processModel':
            assembled['processModels'][row['uuid']] = row['data']
        elif t in ('edge', 'secEdge'):
            key = 'edges' if t == 'edge' else 'secEdges'
            assembled[key].append(row['data'])
        elif t == 'meta':
            for mk, mv in row['data'].items():
                assembled[mk] = mv
    json.dump(assembled, open(OUT, 'w', encoding='utf-8'), indent=1, default=list)
    print('Streaming mode: %d objects via JSON Lines (%s)' % (len(parsed['objects']), jsonl_path))
else:
    json.dump(parsed, open(OUT, 'w', encoding='utf-8'), indent=1, default=list)
print('objects', len(OBJ), 'edges', len(resolved), 'pms', len(PM), 'unresolved', len(unres_final), 'distinct fns', len(FN_COUNT))

# ---------------- source manifest (contract docs/V3-CONTRACT.md section 2.5): keyed by uuid, paths relative to roots.export
manifest_dir = os.path.dirname(os.path.abspath(OUT))
APP_CODE = sys.argv[sys.argv.index('--app-code') + 1] if '--app-code' in sys.argv else ''
manifest = {'schemaVersion': '1.0', 'application': APP_CODE, 'appCode': APP_CODE, 'source': 'export',
            'generatedAt': __import__('datetime').datetime.now().replace(microsecond=0).isoformat(),
            'roots': {'export': os.path.relpath(os.path.abspath(A), manifest_dir).replace(os.sep, '/')}, 'objects': {}, 'outOfPackage': []}
for u, o in OBJ.items():
    fm = FILE_META.get(u, {})
    manifest['objects'][u] = {
        'id': '',                       # filled by inv_merge.py once OBJ ids exist
        'name': o['name'], 'type': o['kind'], 'origin': 'export', 'appianVersion': APPIAN_VERSION, 'versionId': fm.get('versionId') or '',
        'files': [{'path': (o.get('file') or '').replace(os.sep, '/'), 'kind': 'export-xml', 'sha256': fm.get('sha256') or ''}] if o.get('file') else [],
        'mcpCalls': []}
manifest_path = sys.argv[sys.argv.index('--manifest-out') + 1] if '--manifest-out' in sys.argv else os.path.join(manifest_dir, 'sourceManifest.json')
tmp_ = manifest_path + '.tmp'
with open(tmp_, 'w', encoding='utf-8') as f_:
    json.dump(manifest, f_, indent=1, default=str)
    f_.flush()
os.replace(tmp_, manifest_path)
print('sourceManifest written: %d objects (Appian version %s)' % (len(manifest['objects']), APPIAN_VERSION))
