#!/usr/bin/env python3
"""Upgrade a 2.2 inventory to schema 3.0 (docs/V3-CONTRACT.md section 7.2).

Usage: python -I upgrade_inventory_v3_0.py <inventory-2.2.json> <out dir> [--app-code APP] [--source-root EXPORT_DIR] [--mcp-root MCP_RAW_DIR]

Never modifies the input and refuses to write onto it. Writes into <out dir>:
  inventory.json            schema 3.0, sourceRun.upgradedFrom = "2.2"
  target-hints.json         only when state models carried needsOptimisticLocking
  work/sourceManifest.json  best effort, built from source.file / source.mcpCall of the 2.2 objects (keyed by uuid). roots.export / roots.mcp
                            come from --source-root / --mcp-root (stored relative to work/); without them the roots are empty and marked
                            'rootsStatus: unknown'. A file record gets sha256 when its raw file is found, otherwise sha256 "" and
                            sha256Status 'unknown: ...'; manifest.hashCoverage counts both. Every such gap is also a report warning.
  upgrade-report.json       every dropped value count, every mapping, every warning

What the upgrade does and does not do
  * old Q-/LD- ids stay as temporary ids of candidateIssues; no KI-/GR-/RK- code is ever written (the registry import does that);
  * every 2.2 legacy defect becomes a Defect Candidate (a person's approval cannot be known from a 2.2 file);
  * interpreted records without evidence keep working: an upgraded file gets warnings, not errors (sourceRun.upgradedFrom).
Standard library only. Exit 0 ok, 1 refused, 2 usage.
"""
import argparse
import copy
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ba_common as bc  # noqa: E402
try:
    from inv_derive import OBS_EP  # fixed 'how to observe' phrases per pattern kind (same wording as the generated entries)
except Exception:  # pragma: no cover - the upgrade must not depend on it
    OBS_EP = {}

TOP_ORDER = ['schemaVersion', 'sourceRun', 'baseline', 'objects', 'dependencies', 'unresolvedReferences', 'systemFunctionUsage',
             'entryPoints', 'orphans', 'personas', 'capabilities', 'journeys', 'businessRules', 'stateModels', 'notStateful',
             'candidateIssues', 'candidateRisks', 'executionPatterns', 'interfaceFlows', 'couplings', 'externalInterfaces',
             'testBasis', 'dataModel', 'dbObjects', 'plugins', 'securityMatrix', 'groupUsage', 'configuration',
             'dismissedCandidates', 'summary']
REMOVED_TOP = ['openQuestions', 'legacyDefects', 'risks', 'operations', 'observables', 'integrations', 'qualityGate']
EP_KINDS = {'cycle', 'mni', 'subprocess-repeat', 'timer', 'schedule', 'loop-ui', 'async-refresh', 'paging-batch', 'retry', 'reentry',
            'idempotency', 'time-dependence', 'alert', 'notification', 'archiving', 'sla', 'export', 'audit', 'platform'}
OBJ_ORDER = ['id', 'uuid', 'name', 'type', 'subtype', 'counts', 'folder', 'description', 'purpose', 'businessCapability', 'status',
             'inputs', 'details', 'security', 'environmentSpecific', 'businessRuleIds', 'precedents', 'dependents', 'source']
OBJ_DROP = ['assessment', 'scopeDecision', 'confidence', 'containsPII', 'outputs', 'notes', 'subKind', 'parts', 'metrics']


class Report:
    def __init__(self):
        self.dropped = {}
        self.mapped = {}
        self.warnings = []
        self.links = []

    def drop(self, key, n=1):
        if n:
            self.dropped[key] = self.dropped.get(key, 0) + n

    def map(self, key, n=1):
        if n:
            self.mapped[key] = self.mapped.get(key, 0) + n

    def warn(self, msg):
        self.warnings.append(msg)


def pop_count(rec, key, rep, label):
    if key in rec:
        rec.pop(key)
        rep.drop(label)


def derive_app_code(inv, given):
    if given:
        return given
    sr = inv.get('sourceRun', {})
    m = re.match(r'^\s*([A-Za-z][A-Za-z0-9]{1,7})\b', str(sr.get('prefix', '')))
    if m:
        return m.group(1).upper()
    words = re.findall(r'[A-Za-z0-9]+', str(sr.get('application', 'APP')))
    return (''.join(w[0] for w in words) or 'APP')[:8].upper().ljust(2, 'X')


def location_ref(loc):
    """2.2 free text -> (locationRef, occurrences)."""
    s = str(loc or '')
    occ = 1
    m = re.search(r'\(\+(\d+) more locations?\)', s)
    if m:
        occ = int(m.group(1)) + 1
    m = re.search(r'(?:SAIL\s+)?line\s+(\d+)', s)
    if m:
        return 'line %s' % m.group(1), occ
    m = re.search(r'\bnode\s+(\d+)(?:\s*"([^"]+)")?', s, re.I)
    if m:
        return ('node: %s' % m.group(2)) if m.group(2) else 'node %s' % m.group(1), occ
    return 'n/a', occ


def unresolved_reason(note):
    n = str(note or '').lower()
    if 'associated' in n and ('not exported' in n or 'invalid' in n):
        return 'associated-not-exported'
    if 'other application' in n or 'another application' in n:
        return 'other-application'
    if 'outside' in n or 'out-of-package' in n or 'out of package' in n:
        return 'outside-package'
    if 'not in the object list' in n or 'name reference' in n or 'unresolved' in n or 'internal id' in n:
        return 'unresolved-name'
    return 'other'


def issue_source(q):
    t = ' '.join(str(q.get(k, '')) for k in ('question', 'why', 'lookedIn')).lower()
    if '403' in t or 'denied' in t or 'forbidden' in t or 'not readable' in t:
        return 'access-denied'
    if re.search(r'not provided|not delivered|was not supplied|missing file|no file', t):
        return 'input-not-provided'
    if re.search(r'conflict|disagree|differs? between|contradict', t):
        return 'source-conflict'
    if re.search(r'counterpart|external system|contract|endpoint|provider|consumer', t):
        return 'external-counterpart-unknown'
    if re.search(r'scope|in use|still used|obsolete|deprecated|retire', t):
        return 'scope-undecided'
    if re.search(r'\bwhy\b|intent|reason|purpose|business meaning|hard-coded|always (on|off)', t):
        return 'intent-unknown'
    if re.search(r'missing|timeout|property|not set|absent|not exposed|empty', t):
        return 'missing-property'
    return 'unclear-source'


def first_object(objs_by_id, ids):
    for i in ids or []:
        o = objs_by_id.get(i)
        if o:
            return '%s %s' % (i, o.get('name', ''))
    return ''


def upgrade(inv, app_code, source_root, rep, mcp_root=None):
    out = {}
    hashed = [0, 0]                       # manifest files with / without a sha256
    objs_by_id = {o['id']: o for o in inv.get('objects', [])}
    target_hints = {}

    out['schemaVersion'] = '3.0'
    sr = copy.deepcopy(inv.get('sourceRun', {}))
    sr['appCode'] = app_code
    sr['upgradedFrom'] = '2.2'
    sr.setdefault('legacyNotes', [])
    out['sourceRun'] = sr
    out['baseline'] = copy.deepcopy(inv.get('baseline', {}))

    # ---------------------------------------------------------------- objects
    manifest_objs = {}
    objects = []
    for o in inv.get('objects', []):
        o = copy.deepcopy(o)
        src = o.get('source', {}) or {}
        counts = {}
        for blk in (o.get('parts') or {}, o.get('metrics') or {}):
            for k, v in blk.items():
                if isinstance(v, (int, float)) and not isinstance(v, bool) and k != 'expressionChars':
                    counts[k] = int(v)
        if (o.get('metrics') or {}).get('expressionChars') is not None:
            rep.drop('objects[].metrics.expressionChars')
        if 'parts' in o or 'metrics' in o:
            rep.map('objects[].parts+metrics -> counts')
        if not o.get('subtype') and o.get('subKind'):
            o['subtype'] = o['subKind']
            rep.map('objects[].subKind -> subtype')
        note = str(o.get('notes') or '').strip()
        if note.lower().startswith('legacy:'):
            sr['legacyNotes'].append('legacy: %s: %s' % (o['id'], note[7:].strip()))
            rep.map('objects[].notes (legacy:) -> sourceRun.legacyNotes')
        elif note:
            rep.drop('objects[].notes')
        for k in OBJ_DROP:
            if k in o and k not in ('notes', 'subKind', 'parts', 'metrics'):
                rep.drop('objects[].' + k)
        status = o.get('status')
        if status not in ('active', 'unreferenced'):
            rep.warn('%s status %r clamped to active' % (o['id'], status))
            o['status'] = 'active'
            rep.map('objects[].status clamped to active')
        details = o.get('details') or {}
        version_id = details.get('versionId') or details.get('versionUuid') or src.get('versionId') or ''
        new_src = {'origin': src.get('origin', 'export')}
        if src.get('appianVersion'):
            new_src['appianVersion'] = src['appianVersion']
        new_src['versionId'] = version_id
        for k in ('file', 'location', 'mcpCall'):
            if src.get(k):
                rep.drop('objects[].source.' + k)
        o['source'] = new_src
        o['counts'] = counts
        for k in OBJ_DROP:
            o.pop(k, None)
        ordered = {k: o[k] for k in OBJ_ORDER if k in o}
        for k in o:
            if k not in ordered:
                ordered[k] = o[k]
                rep.warn('%s carries unexpected key %r (kept)' % (o['id'], k))
        objects.append(ordered)
        # manifest entry (best effort, keyed by uuid)
        files, calls = [], []
        f = src.get('file')
        if f:
            for p in (f if isinstance(f, list) else [f]):
                kind = 'mcp-raw' if src.get('origin') == 'mcp' else 'export-xml'
                rec = {'path': str(p).replace('\\', '/'), 'kind': kind, 'sha256': ''}
                root = mcp_root if kind == 'mcp-raw' else source_root
                if root and os.path.isfile(os.path.join(root, str(p))):
                    rec['sha256'] = bc.sha256_file(os.path.join(root, str(p)))
                    hashed[0] += 1
                else:
                    rec['sha256Status'] = 'unknown: raw file not available at upgrade time'
                    hashed[1] += 1
                files.append(rec)
        mc = str(src.get('mcpCall') or '')
        m = re.match(r'^([A-Za-z][A-Za-z0-9]*)\((.*)\)$', mc)
        if m:
            args = {}
            for part in m.group(2).split(','):
                if '=' in part:
                    k, v = part.split('=', 1)
                    args[k.strip()] = v.strip()
            call = {'tool': m.group(1), 'args': args}
            if f and src.get('origin') == 'mcp':
                call['file'] = str(f).replace('\\', '/')
            calls.append(call)
        manifest_objs[o.get('uuid') or o['id']] = {
            'id': o['id'], 'name': o.get('name', ''), 'type': o.get('type', ''), 'origin': new_src['origin'],
            'appianVersion': new_src.get('appianVersion', ''), 'versionId': version_id, 'files': files, 'mcpCalls': calls}
    out['objects'] = objects
    # baseline: every catalog type has a count, zeros included (3.0 added 'user' and 'testCase' to the list)
    try:
        from inv_validate import CATALOG_TYPES
    except Exception:  # pragma: no cover
        CATALOG_TYPES = []
    cbt = out['baseline'].setdefault('countsByType', {})
    actual = {}
    for o in objects:
        actual[o.get('type')] = actual.get(o.get('type'), 0) + 1
    for t in CATALOG_TYPES:
        if t not in cbt:
            cbt[t] = actual.get(t, 0)
            rep.map('baseline.countsByType: missing catalog type added with its actual count')

    # ---------------------------------------------------------------- dependencies and references
    deps, dep_ix = [], {}
    for d in inv.get('dependencies', []):
        ref, occ = location_ref(d.get('location'))
        key = (d['from'], d['to'], d.get('kind', ''))
        if key in dep_ix:                       # one edge per (from, to, kind): occurrences add up, the first real reference is kept
            e = deps[dep_ix[key]]
            e['occurrences'] += occ
            if e['locationRef'] == 'n/a' and ref != 'n/a':
                e['locationRef'] = ref
            rep.map('dependencies: duplicate edge collapsed (same from, to, kind), occurrences summed')
        else:
            dep_ix[key] = len(deps)
            deps.append({'from': d['from'], 'to': d['to'], 'kind': d.get('kind', ''), 'locationRef': ref, 'occurrences': occ})
        if d.get('location'):
            rep.map('dependencies[].location -> locationRef/occurrences')
    out['dependencies'] = deps
    unresolved = []
    for u in inv.get('unresolvedReferences', []):
        u = dict(u)
        u['reason'] = unresolved_reason(u.pop('note', ''))
        unresolved.append(u)
        rep.map('unresolvedReferences[].note -> reason')
    out['unresolvedReferences'] = unresolved
    for k in ('systemFunctionUsage', 'entryPoints', 'orphans'):
        out[k] = copy.deepcopy(inv.get(k, []))

    # ---------------------------------------------------------------- personas, capabilities, journeys
    personas = []
    for p in inv.get('personas', []):
        p = dict(p)
        pop_count(p, 'confidence', rep, 'personas[].confidence')
        p.setdefault('generic', False)
        personas.append(p)
    out['personas'] = personas
    caps = []
    for c in inv.get('capabilities', []):
        c = dict(c)
        c.setdefault('anchors', [])
        caps.append(c)
    out['capabilities'] = caps
    journeys = []
    for j in inv.get('journeys', []):
        j = dict(j)
        j.setdefault('basis', 'interpreted')
        journeys.append(j)
    out['journeys'] = journeys

    # ---------------------------------------------------------------- business rules and test hints
    rule_hint = {}
    rules = []
    for b in inv.get('businessRules', []):
        b = dict(b)
        if b.get('testHint'):
            rule_hint[b['id']] = b['testHint']
        pop_count(b, 'testHint', rep, 'businessRules[].testHint')
        pop_count(b, 'confidence', rep, 'businessRules[].confidence')
        if not b.get('evidence'):
            rep.warn('%s has no evidence (upgraded file: warning)' % b['id'])
        rules.append(b)
    out['businessRules'] = rules

    # ---------------------------------------------------------------- state models
    sms = []
    for s in inv.get('stateModels', []):
        s = copy.deepcopy(s)
        for k in ('risk', 'riskReason'):
            pop_count(s, k, rep, 'stateModels[].' + k)
        lock = s.pop('needsOptimisticLocking', None)
        if lock:
            target_hints[s['id']] = 'needs optimistic locking' if lock is True else str(lock)
            rep.map('stateModels[].needsOptimisticLocking -> target-hints.json')
        for p in s.get('problems', []):
            if 'defectId' in p:
                p['issueId'] = p.pop('defectId')
                rep.map('stateModels[].problems[].defectId -> issueId')
        s['basis'] = 'observed' if s.get('kind') == 'explicit' else 'interpreted'
        sms.append(s)
    out['stateModels'] = sms
    out['notStateful'] = copy.deepcopy(inv.get('notStateful', []))

    # ---------------------------------------------------------------- candidate issues
    cands = []
    for q in inv.get('openQuestions', []):
        comp_ids = q.get('objectIds', [])
        evid = q.get('lookedIn') or q.get('evidence') or first_object(objs_by_id, comp_ids)
        if not q.get('lookedIn') and not q.get('evidence'):
            rep.warn('%s evidence taken from the first object (no lookedIn in 2.2)' % q['id'])
        for k in ('impact',):
            if k in q:
                rep.drop('openQuestions[].impact')
        desc = str(q.get('question', '')).strip()
        if q.get('why'):
            desc += (' ' if not desc.endswith(('.', '?')) else ' ') + 'Why it matters: %s' % str(q['why']).strip()
        cands.append({'id': q['id'], 'type': 'Open Question', 'source': issue_source(q), 'owner': q.get('owner') or 'BA',
                      'blocker': bool(q.get('blocking')), 'description': desc, 'evidence': evid or 'n/a (upgraded from 2.2)',
                      'components': [{'objectId': i, 'specifics': ''} for i in comp_ids], 'basis': 'interpreted'})
        rep.map('openQuestions -> candidateIssues (Open Question)')
        if not comp_ids:
            rep.warn('%s has no objectIds, so no component' % q['id'])
    ld_hint = {}
    for d in inv.get('legacyDefects', []):
        comp_ids = d.get('objectIds', [])
        if d.get('testHint'):
            ld_hint[d['id']] = d['testHint']
        if d.get('relatedIds'):
            rep.links.append({'issue': d['id'], 'relatedTo': list(d['relatedIds'])})
        for k in ('impact', 'testHint', 'confidence', 'disposition', 'relatedIds'):
            if k in d:
                rep.drop('legacyDefects[].' + k)
        desc = str(d.get('currentBehavior', '')).strip()
        if d.get('whySuspicious'):
            desc += ' Suspicious because: %s' % str(d['whySuspicious']).strip()
        rec = {'id': d['id'], 'type': 'Defect Candidate', 'source': 'suspicious-behavior', 'owner': 'BusinessOwner', 'blocker': False,
               'description': desc, 'evidence': d.get('evidence') or d.get('location') or first_object(objs_by_id, comp_ids) or 'n/a (upgraded from 2.2)',
               'components': [{'objectId': i, 'specifics': ''} for i in comp_ids], 'category': d.get('category', 'other'),
               'basis': 'interpreted'}
        cands.append(rec)
        rep.map('legacyDefects -> candidateIssues (Defect Candidate)')
    out['candidateIssues'] = cands

    risks = []
    for r in inv.get('risks', []):
        m = re.search(r'([0-9]+)$', str(r.get('id', '')))
        rid = 'R-%03d' % int(m.group(1)) if m else 'R-%03d' % (len(risks) + 1)
        related = sorted(set(re.findall(r'\b(?:Q|LD)-[A-Z]?[0-9]{2,3}\b', str(r.get('description', '')))))
        risks.append({'id': rid, 'description': str(r.get('description', '')).strip(), 'evidence': '', 'relatedIssues': related,
                      'components': [{'objectId': i} for i in r.get('objectIds', [])], 'source': 'upgraded from the 2.2 risks register',
                      'basis': 'interpreted'})
        for k in ('impact', 'mitigation'):
            if r.get(k) is not None:
                rep.drop('risks[].' + k)
        rep.map('risks -> candidateRisks')
    if risks:
        rep.warn('candidateRisks carry no evidence (2.2 risks had none)')
    out['candidateRisks'] = risks

    # ---------------------------------------------------------------- execution patterns (+ operations)
    ep_hint = {}
    eps = []
    max_ep = 0
    for e in inv.get('executionPatterns', []):
        e = dict(e)
        max_ep = max(max_ep, bc.id_number(e.get('id', '')))
        if e.get('testHint'):
            ep_hint[e['id']] = e['testHint']
        for k in ('risk', 'testHint', 'confidence'):
            pop_count(e, k, rep, 'executionPatterns[].' + k)
        expl = str(e.get('driver', '')).strip()
        if e.get('sideEffects') and str(e['sideEffects']).lower() not in ('none', 'n/a'):
            expl = (expl + '. ' if expl else '') + str(e['sideEffects']).strip()
        e['explanation'] = expl or e.get('where', '')
        e.setdefault('evidence', '')
        if not e['evidence']:
            rep.warn('%s has no evidence (upgraded file: warning)' % e['id'])
        e['basis'] = 'interpreted'
        eps.append(e)
    for op in inv.get('operations', []):
        max_ep += 1
        kind = op.get('kind') if op.get('kind') in EP_KINDS else 'platform'
        eps.append({'id': 'EP-%03d' % max_ep, 'kind': kind, 'objectIds': op.get('objectIds', []), 'where': '', 'driver': '',
                    'bound': 'n/a', 'sideEffects': 'n/a', 'termination': 'n/a', 'explanation': str(op.get('description', '')).strip(),
                    'evidence': '', 'basis': 'interpreted'})
        rep.map('operations -> executionPatterns')
        rep.warn('operation merged as EP-%03d has no evidence (2.2 had none)' % max_ep)
    out['executionPatterns'] = eps

    # ---------------------------------------------------------------- interface flows, couplings, external interfaces
    out['interfaceFlows'] = copy.deepcopy(inv.get('interfaceFlows', []))
    cps = []
    for c in inv.get('couplings', []):
        c = dict(c)
        for k in ('risk', 'note'):
            pop_count(c, k, rep, 'couplings[].' + k)
        cps.append(c)
    out['couplings'] = cps
    eis = []
    max_ei = 0
    for e in inv.get('externalInterfaces', []):
        e = dict(e)
        max_ei = max(max_ei, bc.id_number(e.get('id', '')))
        pop_count(e, 'note', rep, 'externalInterfaces[].note')
        e.setdefault('auth', '')
        e.setdefault('envSpecific', False)
        e['locality'] = 'internal' if re.search(r'internal', str(e.get('counterpart', '')) + ' ' + str(e.get('protocol', '')), re.I) else 'external'
        eis.append(e)
    for it in inv.get('integrations', []):
        match = next((e for e in eis if it.get('objectId') in e.get('objectIds', []) and
                      (e.get('counterpart') == it.get('counterpart') or not it.get('counterpart'))), None)
        if match is None:
            cand = [e for e in eis if it.get('objectId') in e.get('objectIds', [])]
            match = cand[0] if len(cand) == 1 else None
        if match is not None:
            match['auth'] = it.get('auth', match.get('auth', ''))
            match['envSpecific'] = bool(it.get('envSpecific', match.get('envSpecific', False)))
            rep.map('integrations merged into externalInterfaces')
        else:
            max_ei += 1
            eis.append({'id': 'EI-%03d' % max_ei, 'locality': 'external', 'direction': it.get('direction', ''), 'counterpart': it.get('counterpart', ''),
                        'protocol': it.get('protocol', ''), 'auth': it.get('auth', ''), 'envSpecific': bool(it.get('envSpecific', False)),
                        'objectIds': [it['objectId']] if it.get('objectId') else [], 'trigger': it.get('trigger', ''),
                        'data': it.get('data', ''), 'errorHandling': it.get('errorHandling', ''), 'consumerKnown': False})
            rep.map('integrations added as new externalInterfaces')
    for e in eis:
        proto = str(e.get('protocol', '')).lower()
        if re.search(r'jdbc|database|\bsql\b|stored proc', proto):
            e['locality'] = 'database'
    out['externalInterfaces'] = eis

    # ---------------------------------------------------------------- test basis
    hint_values = set(rule_hint.values()) | set(ep_hint.values()) | set(ld_hint.values())
    all_hint = {}
    all_hint.update(rule_hint)
    all_hint.update(ep_hint)
    all_hint.update(ld_hint)
    tbs = []
    for t in inv.get('testBasis', []):
        t = dict(t)
        for k in ('priority', 'derivedFrom'):
            pop_count(t, k, rep, 'testBasis[].' + k)
        t['basis'] = 'interpreted' if t.get('input') in hint_values and t.get('input') else 'derived'
        if not t.get('input'):
            for cid in t.get('covers', []):
                if cid in all_hint:
                    t['input'] = all_hint[cid]
                    t['basis'] = 'interpreted'
                    rep.map('testHint -> testBasis.input (was empty)')
                    break
        tbs.append(t)
    max_tb = max([bc.id_number(t['id']) for t in tbs] or [0])
    for ob in inv.get('observables', []):
        max_tb += 1
        desc = str(ob.get('description', '')).strip()
        # the observable text is what the legacy object does: it becomes the expected result; the way to observe it is a fixed phrase
        tbs.append({'id': 'TB-%03d' % max_tb, 'covers': [ob.get('objectId')], 'precondition': 'n/a',
                    'input': 'n/a (observable carried over from 2.2: no trigger was recorded)', 'expectedLegacy': desc or 'n/a',
                    'observe': 'Process monitor, the written data, the created documents, the integration log and the task list', 'basis': 'derived'})
        rep.map('observables -> testBasis')
        rep.map('testBasis: observable entry completed (expectedLegacy = 2.2 description, observe = fixed phrase, input n/a)')
    # execution patterns without any test basis entry (merged operations, patterns without a testHint): script-built like inv_derive does
    covered_now = {c for t in tbs for c in t.get('covers', [])}
    for e in eps:
        if e['id'] in covered_now:
            continue
        max_tb += 1
        tbs.append({'id': 'TB-%03d' % max_tb, 'covers': [e['id']], 'precondition': 'see explanation',
                    'input': 'Run the situation: %s' % (e.get('driver') or e.get('where') or 'n/a (not recorded in 2.2)'),
                    'expectedLegacy': e.get('explanation') or 'n/a', 'observe': OBS_EP.get(e.get('kind'), 'UI and database'), 'basis': 'derived'})
        rep.map('testBasis: entry added for an execution pattern without one (script-built, input from driver/where or n/a)')
    # external interfaces that came from the merged 2.2 integrations register have no entry yet: same fixed phrases as inv_derive.py
    covered_now = {c for t in tbs for c in t.get('covers', [])}
    for e in eis:
        if e['id'] in covered_now:
            continue
        max_tb += 1
        tbs.append({'id': 'TB-%03d' % max_tb, 'covers': [e['id']], 'precondition': 'A stub of "%s" is available' % (e.get('counterpart') or 'n/a'),
                    'input': 'Trigger: %s. Respond with success, failure, empty and timeout' % (e.get('trigger') or 'n/a'),
                    'expectedLegacy': 'Error handling in legacy: %s' % (e.get('errorHandling') or 'n/a'),
                    'observe': 'The stub request log and the resulting status', 'basis': 'derived'})
        rep.map('testBasis: entry added for an external interface without one (script-built, fixed phrases)')
    # expectedLegacy of an entry that covers exactly one rule or pattern is a script copy of its statement / explanation (D32)
    text_of = {b['id']: b.get('statement') for b in inv.get('businessRules', [])}
    text_of.update({e['id']: e.get('explanation') for e in eps if e.get('explanation')})
    for t in tbs:
        c = t.get('covers', [])
        if len(c) == 1 and text_of.get(c[0]) and t.get('expectedLegacy') != text_of[c[0]]:
            t['expectedLegacy'] = text_of[c[0]]
            rep.map('testBasis[].expectedLegacy re-copied from the covered statement / explanation (D32)')
    out['testBasis'] = tbs

    # ---------------------------------------------------------------- data and the rest
    dm = copy.deepcopy(inv.get('dataModel', []))
    for ent in dm:
        for f in ent.get('fields', []):
            pop_count(f, 'pii', rep, 'dataModel[].fields[].pii')
    out['dataModel'] = dm
    out['dbObjects'] = copy.deepcopy(inv.get('dbObjects', []))
    out['plugins'] = copy.deepcopy(inv.get('plugins', []))
    sm = []
    for s in inv.get('securityMatrix', []):
        s = dict(s)
        s.setdefault('basis', 'interpreted')
        sm.append(s)
    out['securityMatrix'] = sm
    out['groupUsage'] = copy.deepcopy(inv.get('groupUsage', []))
    out['configuration'] = copy.deepcopy(inv.get('configuration', []))
    out['dismissedCandidates'] = copy.deepcopy(inv.get('dismissedCandidates', []))
    if inv.get('qualityGate'):
        rep.drop('qualityGate[]', len(inv['qualityGate']))
    for k in ('operations', 'observables', 'integrations', 'openQuestions', 'legacyDefects', 'risks'):
        if inv.get(k):
            rep.drop('%s[] (replaced or merged)' % k, len(inv[k]))

    # ---------------------------------------------------------------- derived summary
    st = {}
    for o in objects:
        st[o['status']] = st.get(o['status'], 0) + 1
    out['summary'] = {
        'objectsTotal': len(objects), 'status': st, 'businessRules': len(rules), 'stateMachines': len(sms),
        'candidateIssues': {'Open Question': sum(1 for c in cands if c['type'] == 'Open Question'),
                            'Defect Candidate': sum(1 for c in cands if c['type'] == 'Defect Candidate')},
        'blockerIssues': sum(1 for c in cands if c['blocker']), 'candidateRisks': len(risks), 'edges': len(deps),
        'personas': len(personas), 'capabilities': len(caps), 'journeys': len(journeys), 'executionPatterns': len(eps),
        'interfaceFlows': len(out['interfaceFlows']), 'couplings': len(cps), 'externalInterfaces': len(eis), 'testBasis': len(tbs)}

    # keep unknown top-level keys at the end
    for k in inv:
        if k not in out and k not in REMOVED_TOP and k != 'schemaVersion' and k not in TOP_ORDER:
            out[k] = copy.deepcopy(inv[k])
            rep.warn('unknown top-level key %r kept as is' % k)
    ordered = {k: out[k] for k in TOP_ORDER if k in out}
    ordered.update({k: v for k, v in out.items() if k not in ordered})

    origins = {o['source']['origin'] for o in objects}
    oop = []
    for a in (inv.get('baseline') or {}).get('outOfPackageArtifacts', []) or []:
        if isinstance(a, dict) and a.get('file'):
            k = str(a.get('kind', '')).lower()
            oop.append({'name': a['file'], 'path': a['file'], 'kind': 'ddl' if ('ddl' in k or 'sql' in k) else 'doc'})
    roots = {'export': source_root or '', 'mcp': mcp_root or ''}
    manifest = {'schemaVersion': '1.0', 'application': sr.get('application', ''), 'appCode': app_code,
                'source': 'both' if {'export', 'mcp'} <= origins else ('mcp' if 'mcp' in origins else 'export'),
                'generatedAt': bc.now_iso(), 'roots': roots,
                'hashCoverage': {'hashed': hashed[0], 'unknown': hashed[1]},
                'objects': manifest_objs, 'outOfPackage': oop}
    missing = [k for k in ('export', 'mcp') if not roots[k] and k in origins]
    if missing:
        manifest['rootsStatus'] = ('unknown: roots.%s not set; pass --source-root (export folder) / --mcp-root (MCP raw folder) '
                                   'or set them before the evidence check' % '/'.join(missing))
        rep.warn('sourceManifest roots.%s are empty (raw folders unknown at upgrade time)' % '/'.join(missing))
    if hashed[1]:
        rep.warn('sourceManifest: %d of %d file records have no sha256 (raw file not available at upgrade time); %d hashed'
                 % (hashed[1], sum(hashed), hashed[0]))
    return ordered, manifest, target_hints


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('inventory')
    ap.add_argument('outdir')
    ap.add_argument('--app-code', help='the <APP> code (pattern ^[A-Z][A-Z0-9]{1,7}$); default: from sourceRun.prefix')
    ap.add_argument('--source-root', help='export folder holding the raw files named by source.file of export objects (hashes and roots.export in the manifest)')
    ap.add_argument('--mcp-root', help='folder holding the saved MCP raw responses named by source.file of MCP objects (hashes and roots.mcp in the manifest)')
    a = ap.parse_args(argv)
    if not os.path.isfile(a.inventory):
        bc.die('input not found: %s' % a.inventory, 2)
    out_inv = os.path.join(a.outdir, 'inventory.json')
    if os.path.abspath(out_inv) == os.path.abspath(a.inventory):
        bc.die('REFUSED: the output would overwrite the input', 1)
    inv = bc.read_json(a.inventory)
    if str(inv.get('schemaVersion', '')).split('.')[0] != '2':
        bc.die('REFUSED: expected a 2.x inventory, found schemaVersion %r' % inv.get('schemaVersion'), 1)
    code = derive_app_code(inv, a.app_code)
    if not bc.is_id('APP', code):
        bc.die('app code %r does not match ^[A-Z][A-Z0-9]{1,7}$' % code, 2)
    rep = Report()
    src_root = os.path.abspath(a.source_root) if a.source_root else None
    mcp_root = os.path.abspath(a.mcp_root) if a.mcp_root else None
    new, manifest, hints = upgrade(inv, code, src_root, rep, mcp_root)
    man_dir = os.path.abspath(os.path.join(a.outdir, 'work'))
    for k, r in list(manifest['roots'].items()):          # roots are stored relative to the manifest folder so the project can move
        if r:
            try:
                manifest['roots'][k] = os.path.relpath(r, man_dir).replace('\\', '/')
            except ValueError:                             # another drive: keep absolute
                manifest['roots'][k] = r.replace('\\', '/')
    bc.write_json_atomic(out_inv, new)
    bc.write_json_atomic(os.path.join(a.outdir, 'work', 'sourceManifest.json'), manifest)
    if hints:
        bc.write_json_atomic(os.path.join(a.outdir, 'target-hints.json'),
                             {'schemaVersion': '2.2', 'objects': {}, 'dataModel': {}, 'stateModels': hints, 'configuration': {}, 'plugins': {}})
    report = {'input': os.path.abspath(a.inventory), 'inputHash': bc.sha256_file(a.inventory), 'output': os.path.abspath(out_inv),
              'appCode': code, 'generatedAt': bc.now_iso(), 'objectCounts': {'in': len(inv.get('objects', [])), 'out': len(new['objects'])},
              'mapped': rep.mapped, 'dropped': rep.dropped, 'relatedIdsForGroups': rep.links, 'warnings': rep.warnings,
              'note': 'Defect Candidates and Open Questions keep their temporary ids; no KI-/GR-/RK- code is written. '
                      'Interpreted records without evidence are warnings on an upgraded file.'}
    bc.write_json_atomic(os.path.join(a.outdir, 'upgrade-report.json'), report)
    print('upgraded %s -> %s (app %s): %d objects, %d candidate issues, %d candidate risks, %d test basis; %d dropped value groups, %d warnings'
          % (os.path.basename(a.inventory), out_inv, code, len(new['objects']), len(new['candidateIssues']),
             len(new['candidateRisks']), len(new['testBasis']), len(rep.dropped), len(rep.warnings)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
