"""Adds `subtype` and the derived `counts` block to every object of an inventory.json (schema 3.0). Scripts count, the agent explains.

Usage:
  python -I inv_subtypes.py <inventory.json> [--out <inventory.json>] [--force]

* subtype: the kind of the object (folder kind, integration kind, record type data-access style, ...). Values and rules:
  agents/appian-inventory/catalogs/object-types.md section 1a. `n/a` = the type has no subtypes, `UNKNOWN` = cannot be determined from the package
  (the agent raises a candidate issue). A subtype deduced from a name or purpose text instead of read from a field is written without any suffix and
  marked `objects[].basis.subtype = "interpreted"` (3.0 replaces the "(inferred)" suffix). An existing subtype is kept unless --force is given.
* counts: flat dict of integer counts, always recomputed, never typed by hand: what the object holds inside (pages of a site, fields of a record
  type, nodes of a process model, ...) from `details`, plus `ruleInputs`, `fanIn` and `fanOut` (dependency edges pointing at / leaving the object).
* Never changes schemaVersion. Idempotent.

Also importable: derive(obj, names), parts_summary(obj).
"""
import sys, re, json

FOLDER_KINDS = {'rulesFolder': 'rule folder', 'folder': 'document folder', 'communityKnowledgeCenter': 'knowledge center',
                'processModelFolder': 'process model folder'}
IMAGE_EXT = {'PNG': 'PNG', 'JPG': 'JPG', 'JPEG': 'JPG', 'ICO': 'ICO', 'GIF': 'GIF', 'SVG': 'SVG'}
USAGE_ORDER = [('site page', 'site page'), ('start form', 'start form'), ('task form', 'task form'), ('record view', 'record view'),
               ('detail view', 'record view'), ('child of', 'child component')]


def _n(v):
    """count from a list, a dict or an int"""
    if isinstance(v, (list, dict)): return len(v)
    if isinstance(v, int): return v
    return 0


def _truthy(v):
    return str(v).strip().lower() in ('true', '1', 'yes')


def _pm(o, d):
    nodes = d.get('nodes') or []
    cats = d.get('nodeCategories') or {}
    ev = sum(v for k, v in cats.items() if k in ('start', 'end') or 'event' in k)
    gw = sum(v for k, v in cats.items() if k.startswith('gateway'))
    ut, sc, ss, ic = cats.get('user-task', 0), cats.get('script-task', 0), cats.get('smart-service', 0), cats.get('integration-call', 0)
    sub = cats.get('subprocess', 0)
    other = sum(cats.values()) - ev - gw - ut - sc - ss - ic - sub
    groups = {a for n in nodes for a in (n.get('assignees') or [])}
    parts = {'nodes': len(nodes), 'nodes.events': ev, 'nodes.gateways': gw, 'nodes.userTasks': ut, 'nodes.scriptTasks': sc,
             'nodes.smartServices': ss, 'nodes.integrationCalls': ic, 'nodes.subprocesses': sub, 'nodes.other': max(other, 0),
             'flows': sum(len(n.get('flows') or []) for n in nodes), 'lanes': _n(d.get('lanes')), 'variables': _n(d.get('processVariables')),
             'parameters': _n(d.get('parameters')), 'timers': sum(1 for n in nodes if n.get('timers')), 'assigneeGroups': len(groups)}
    start_timer = any(n.get('cls') == 'Start Node' and n.get('timers') for n in nodes)
    sub_t = 'scheduled, unattended' if start_timer else ('attended (has user tasks)' if ut else 'unattended (no user tasks)')
    return sub_t, parts


def _site(o, d, names):
    pages = d.get('pages') or []
    kinds = {}
    for p in pages:
        target = str(p).split('->', 1)[-1].strip() if '->' in str(p) else ''
        if target.lower().startswith('record type'): k = 'recordList'
        elif names.get(target) == 'interface': k = 'interface'
        elif names.get(target) == 'processModel': k = 'action'
        else: k = 'other'
        kinds[k] = kinds.get(k, 0) + 1
    parts = {'pages': len(pages)}
    parts.update({'pages.' + k: v for k, v in sorted(kinds.items())})
    return 'n/a', parts


def derive(o, names=None):
    """-> (subtype or None, parts dict). names: {object name: type} for resolving site page targets."""
    t, d = o['type'], (o.get('details') or {})
    names = names or {}
    parts, sub = {}, None
    if t == 'processModel': sub, parts = _pm(o, d)
    elif t == 'site': sub, parts = _site(o, d, names)
    elif t == 'recordType':
        sync = str(d.get('sync') or '').lower()
        sub = 'synced' if sync.startswith('replica') else ('unsynced' if 'direct' in sync else 'UNKNOWN')
        parts = {'fields': _n(d.get('fields')), 'relationships': _n(d.get('relationships')), 'views': 1 if d.get('detailView') else 0,
                 'recordActions': _n(d.get('recordActions')), 'relatedActions': _n(d.get('relatedActions'))}
    elif t == 'dataStore': sub, parts = 'n/a', {'entities': _n(d.get('entities'))}
    elif t == 'cdt': sub, parts = ('table-mapped' if d.get('table') else 'process-only'), {'fields': _n(d.get('fields'))}
    elif t == 'group':
        pol = str(d.get('memberPolicy') or '').replace('MEMBERPOLICY_', '').lower()
        sub, parts = (pol + ' membership') if pol else 'UNKNOWN', {'subgroups': _n(d.get('memberGroups'))}
    elif t == 'interface':
        used = str(d.get('usedAs') or '').lower()
        sub = next((v for k, v in USAGE_ORDER if k in used), 'not referenced' if not used or used == 'none' else 'other use')
        parts = {'ruleInputs': len(o.get('inputs') or [])}
    elif t == 'expressionRule':
        sub, parts = 'UNKNOWN', {'ruleInputs': len(o.get('inputs') or [])}      # inv_subkind.py writes queryOnly | calculation | decision-like
    elif t == 'constant': sub = str(d.get('constantType') or 'UNKNOWN')
    elif t == 'integration':
        it = str(d.get('integrationType') or '')
        kind = 'HTTP' if it == 'system.http' else ('plugin' if it.lower().startswith('plugin') else (it or 'UNKNOWN'))
        w = d.get('isWrite')
        sub = kind + (' · modifies data' if _truthy(w) else ' · reads data') if w is not None else kind
    elif t == 'connectedSystem':
        it = str(d.get('integrationType') or '')
        m = re.findall(r'\[([^\]]+)\]', it)
        sub = 'HTTP' if it == 'system.http' else ('plugin: ' + m[1] if it.lower().startswith('plugin') and len(m) > 1 else (it or 'UNKNOWN'))
    elif t == 'folder': sub = FOLDER_KINDS.get(str(d.get('appianObjectType') or ''), 'UNKNOWN')
    elif t == 'document':
        ext = str(o.get('name', '')).rsplit('_', 1)[-1].upper()
        sub = ('image ' + IMAGE_EXT[ext]) if ext in IMAGE_EXT else 'UNKNOWN'
    elif t == 'report':
        purpose = str(o.get('purpose') or '')
        kind = next((k for k in ('task report', 'process model report', 'process report') if k in purpose.lower()), None)   # most specific first
        sub = kind if kind else 'UNKNOWN'
    elif t == 'dbTable': sub = 'table'
    elif t in ('application', 'plugin', 'user', 'other'): sub = 'n/a'
    return sub, parts


LABELS = {'nodes': 'nodes', 'nodes.events': 'events', 'nodes.gateways': 'gateways', 'nodes.userTasks': 'user tasks', 'nodes.scriptTasks': 'script tasks',
          'nodes.smartServices': 'smart services', 'nodes.integrationCalls': 'integration calls', 'nodes.subprocesses': 'subprocesses', 'nodes.other': 'other nodes',
          'flows': 'flows', 'lanes': 'lanes', 'variables': 'variables', 'parameters': 'parameters', 'timers': 'timers', 'assigneeGroups': 'assignee groups',
          'pages': 'pages', 'pages.interface': 'interface', 'pages.recordList': 'record list', 'pages.action': 'action', 'pages.other': 'other',
          'fields': 'fields', 'relationships': 'relationships', 'views': 'views', 'recordActions': 'record actions', 'relatedActions': 'related actions',
          'entities': 'entities', 'subgroups': 'subgroups', 'ruleInputs': 'rule inputs'}


SINGULAR = {'subprocesses': 'subprocess', 'entities': 'entity', 'relationships': 'relationship'}


def _lab(label, n):
    """plural label -> singular when n == 1"""
    if n != 1: return label
    words = label.split(' ')
    last = words[-1]
    words[-1] = SINGULAR.get(last, last[:-1] if last.endswith('s') else last)
    return ' '.join(words)


def parts_summary(o):
    """short text for Excel / report from objects[].counts, e.g. '20 nodes (3 user tasks, 5 script tasks, ...), 3 lanes, 11 variables'"""
    p = o.get('counts') or {}
    if not p: return ''
    t = o['type']
    def g(k): return p.get(k, 0)
    def f(n, label): return '%d %s' % (n, _lab(label, n))
    if t == 'processModel':
        det = ', '.join(f(g(k), LABELS[k]) for k in ('nodes.events', 'nodes.gateways', 'nodes.userTasks', 'nodes.scriptTasks', 'nodes.smartServices', 'nodes.integrationCalls', 'nodes.subprocesses', 'nodes.other') if g(k))
        return '%s (%s); %s, %s, %s' % (f(g('nodes'), 'nodes'), det, f(g('lanes'), 'lanes'), f(g('variables'), 'variables'), f(g('flows'), 'flows'))
    if t == 'site':
        det = ', '.join('%d %s' % (v, LABELS.get(k, k)) for k, v in p.items() if k.startswith('pages.'))
        return '%s (%s)' % (f(g('pages'), 'pages'), det) if det else f(g('pages'), 'pages')
    if t == 'recordType':
        return ', '.join(f(g(k), LABELS[k]) for k in ('fields', 'relationships', 'views', 'recordActions', 'relatedActions'))
    return ', '.join(f(v, LABELS.get(k, k)) for k, v in p.items())


DEDUCED_FROM_NAME = {'document', 'report'}


def apply(inv, force=False):
    names = {o['name']: o['type'] for o in inv['objects']}
    fan_in, fan_out = {}, {}
    for e in inv.get('dependencies', []):
        fan_out[e['from']] = fan_out.get(e['from'], 0) + 1
        fan_in[e['to']] = fan_in.get(e['to'], 0) + 1
    changed = 0
    for o in inv['objects']:
        sub, parts = derive(o, names)
        if force or not o.get('subtype'):
            o['subtype'] = sub if sub is not None else 'UNKNOWN'   # type not covered by the script: the agent classifies it
            if o['type'] in DEDUCED_FROM_NAME and o['subtype'] != 'UNKNOWN':
                o.setdefault('basis', {})['subtype'] = 'interpreted'
        counts = dict(parts)
        counts['ruleInputs'] = len(o.get('inputs') or [])
        counts['fanIn'] = fan_in.get(o['id'], 0)
        counts['fanOut'] = fan_out.get(o['id'], 0)
        o['counts'] = counts
        changed += 1
    return changed


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit(2)
    src = a[0]
    out = a[a.index('--out') + 1] if '--out' in a else src
    inv = json.load(open(src, encoding='utf-8'))
    n = apply(inv, force='--force' in a)
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import inv_common as C
    C.save(inv, out)
    unknown = [o['id'] for o in inv['objects'] if o.get('subtype') == 'UNKNOWN']
    print('objects %d | schemaVersion %s | UNKNOWN subtypes: %s' % (n, inv.get('schemaVersion'), unknown or 'none'))
