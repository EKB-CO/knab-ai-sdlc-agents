"""Shared helpers for the inventory tools (standard library only).

* SCHEMA_VERSION            current schema version written by inv_merge.py (3.0)
* load / save               JSON IO (UTF-8, indent 1, ensure_ascii False); save is atomic (temp file, flush, rename)
* version_tuple             (3, 0) from "3.0"
* is_out_of_package(obj)    True for objects that are not part of the exported package
* loc_ref(text)             reduces a free-text reference location to a plain reference: 'line 246' | 'node: <name>' | short label | 'n/a'
* recompute_summary(inv)    rebuilds inventory["summary"] from the registers (never typed by hand; no assessment figures in 3.0)
* assessment_of / split_target_hints   kept only for the historical upgrader upgrade_inventory_v2_2.py (2.1 -> 2.2); not used for 3.0
"""
import json, os, re

SCHEMA_VERSION = '3.0'


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def save(obj, path, indent=1):
    """Atomic write: <path>.tmp is written and flushed, then renamed over <path>."""
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, indent=indent, ensure_ascii=False)
        f.flush()
        try:
            os.fsync(f.fileno())
        except OSError:
            pass
    os.replace(tmp, path)


def pass_dir(work):
    """The folder whose pass*.json files are THE pass files of a work folder: <work>/assembled when it holds any pass*.json (written by
    inv_assemble.py), else <work> itself. Batch files of the subagents stay in <work> and are never merged twice."""
    d = os.path.join(work, 'assembled')
    if os.path.isdir(d) and any(f.startswith('pass') and f.endswith('.json') for f in os.listdir(d)):
        return d
    return work


def version_tuple(v):
    try:
        return tuple(int(x) for x in str(v).split('.')[:2])
    except ValueError:
        return (0, 0)


def is_out_of_package(o):
    origin = (o.get('source') or {}).get('origin')
    if origin:
        return origin == 'out-of-package'
    return o.get('folder') == '(out-of-package)'


_LINE = re.compile(r'(?i)\bline\s+(\d+)')
_MORE = re.compile(r'\(\+(\d+) more locations?\)')
_CODEY = re.compile(r'[()\[\]{}!=<>\\]')


def loc_ref(text, node_name=None):
    """Plain reference for dependencies[].locationRef: no code text.
    'SAIL line 246: cons!X (+33 more locations)' -> 'line 246'; a process node -> 'node: <name>'; a short descriptive label is kept; anything that
    looks like code or is long -> 'n/a'."""
    if node_name:
        return 'node: %s' % node_name
    t = (text or '').strip()
    if not t:
        return 'n/a'
    m = _LINE.search(t)
    if m:
        return 'line %s' % m.group(1)
    if re.match(r'^(n/a|line \d+|node: .+)$', t):
        return t
    if len(t) <= 48 and not _CODEY.search(t):
        return t
    return 'n/a'


def extra_occurrences(text):
    """'(+33 more locations)' in an old location text -> 33 (extra occurrences beyond the first), else 0"""
    m = _MORE.search(text or '')
    return int(m.group(1)) if m else 0


def recompute_summary(inv):
    objs = inv.get('objects', [])
    oop = sum(1 for o in objs if is_out_of_package(o))
    st = {}
    for o in objs:
        st[o.get('status')] = st.get(o.get('status'), 0) + 1
    ci = inv.get('candidateIssues', [])
    s = {'objectsExported': len(objs) - oop, 'objectsTotal': len(objs), 'status': st,
         'businessRules': len(inv.get('businessRules', [])), 'stateMachines': len(inv.get('stateModels', [])),
         'candidateIssues': len(ci), 'openQuestions': sum(1 for c in ci if str(c.get('id', '')).startswith('Q-')),
         'defectCandidates': sum(1 for c in ci if str(c.get('id', '')).startswith('LD-')),
         'blockers': sum(1 for c in ci if c.get('blocker')), 'candidateRisks': len(inv.get('candidateRisks', [])),
         'edges': len(inv.get('dependencies', [])), 'personas': len(inv.get('personas', [])), 'capabilities': len(inv.get('capabilities', [])),
         'journeys': len(inv.get('journeys', []))}
    for k in ('executionPatterns', 'interfaceFlows', 'couplings', 'externalInterfaces', 'testBasis'):
        if k in inv:
            s[k] = len(inv[k])
    inv['summary'] = s
    return s


# ---------------------------------------------------------------- historical helpers (2.1 -> 2.2 upgrader only)
def assessment_of(o):
    """2.2 objects carry `assessment`; 2.1 objects carry `target`. Not used for 3.0 (assessment is on hold)."""
    return o.get('assessment') or o.get('target') or {}


def split_target_hints(inv):
    """Moves target-technology fields out of a 2.1 inventory (in place) and returns the overlay (target-hints.json content). 2.1 -> 2.2 only."""
    ov = {'schemaVersion': '2.2', 'objects': {}, 'dataModel': {}, 'stateModels': {}, 'configuration': {}, 'plugins': {}}
    for o in inv.get('objects', []):
        t = o.pop('target', None)
        if t is None:
            continue
        h, c = t.pop('hint', ''), t.pop('component', '')
        o['assessment'] = {'disposition': t.get('disposition'), 'complexity': t.get('complexity'), 'drivers': t.get('drivers', [])}
        if h or c:
            ov['objects'][o['id']] = {'hint': h, 'component': c}
    for d in inv.get('dataModel', []):
        for f in d.get('fields', []):
            pg = f.pop('postgresType', None)
            if pg:
                ov['dataModel'].setdefault(d['cdt'], {})[f['cdtField']] = {'postgresType': pg}
    for sm in inv.get('stateModels', []):
        h = sm.pop('targetHint', None)
        if h:
            ov['stateModels'][sm['id']] = h
    for c in inv.get('configuration', []):
        h = c.pop('targetHint', None)
        if h:
            ov['configuration'][c['key']] = h
    for p in inv.get('plugins', []):
        h = p.pop('replacementHint', None)
        if h:
            ov['plugins'][p['id']] = h
    return ov
