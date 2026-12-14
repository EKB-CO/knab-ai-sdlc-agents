#!/usr/bin/env python3
"""Builds the fetch plan (input of mcp_fetch.py) for a whole application from its object list. No application names.

Usage: python -I mcp_plan.py <listApplicationObjects.json> <application uuid> <out plan.json> [--wave2 <raw dir> <out plan2.json>] [--wave3 <raw dir> <out plan3.json>]

Wave 1 (from the object list): the application, every process model (+ its node list), interface, expression rule,
constant, integration, record type (+ actions, views, user filters, events), web API, portal, AI skill, folder (+ contents), the data source list, and for
EVERY object, documents included (decision N-022): getObjectSecurity (`security/<uuid>`) and versions; dependents for every logic-bearing object
(not constants, folders, documents). No call that reads document content or text is ever planned (documents are metadata only).
Wave 2 (from the wave-1 responses, `--wave2`): connected systems named by integrations, groups named by the application's
default objects, process models that record actions point to but the list does not contain, the node list of any
process model whose full read failed, and the table list of every data source (`dataTables/<data source>`).
Wave 3 (`--wave3 <raw dir> <out plan3.json>`): the column list of every table found in wave 2 (`dataColumns/<data source>/<table>`).
Read-only paths only (mcp_fetch.py enforces the allowlist).
"""
import sys, json, os

KINDS = [  # list key, raw kind, path
    ('processModels', 'processModel', '/process-models/%s'),
    ('interfaces', 'interface', '/interfaces/%s'),
    ('expressionRules', 'expressionRule', '/expression-rules/%s'),
    ('constants', 'constant', '/constants/%s'),
    ('integrations', 'integration', '/integrations/%s'),
    ('recordTypes', 'recordType', '/record-types/%s'),
    ('folders', 'folder', '/folders/%s'),
    ('webApis', 'webApi', '/web-apis/%s'),
    ('portals', 'portal', '/portals/%s'),
    ('aiSkills', 'aiSkill', '/design-objects/ai-skills/%s'),
]
NO_DEPENDENTS = ('constants', 'folders', 'documents')
# Call-skipping rules to reduce redundant MCP calls.
# getConstant is skipped when the list already holds a typed value.
# listProcessModelNodes is skipped when getProcessModel is expected to succeed
#   (it is added in wave2 as a fallback only for models that actually failed).
# getRecordEventsConfig is called only when hasRecordEvents is true
#   (the plan generator cannot see this from the list alone, but wave2 can
#    skip it after reading the record type; the plan still includes it in wave1
#    and the caller filters it out with --skip-uneeded-events).
SKIP_CONSTANT_GET = True   # skip getConstant when list value is sufficient
SKIP_REDUNDANT_NODES = True  # don't plan listProcessModelNodes alongside getProcessModel


def items(l, key):
    v = l.get(key) or {}
    return v.get('items', []) if isinstance(v, dict) else v


def wave1(l, app):
    plan = [{'name': 'application/' + app, 'path': '/applications/' + app}]
    seen = set()

    def add(name, path, query=None):
        if name not in seen:
            seen.add(name)
            p = {'name': name, 'path': path}
            if query:
                p['query'] = query
            plan.append(p)
    for key, kind, path in KINDS:
        for it in items(l, key):
            u = it['uuid']
            add('%s/%s' % (kind, u), path % u)
            if kind == 'processModel':
                if not SKIP_REDUNDANT_NODES:
                    add('processModelNodes/' + u, '/process-models/%s/nodes' % u)
            if kind == 'recordType':
                add('recordTypeActions/' + u, '/record-types/%s/actions' % u)
                add('recordTypeViews/' + u, '/record-types/%s/views' % u)
                add('recordTypeUserFilters/' + u, '/record-types/%s/user-filters' % u)
                add('recordEventsConfig/' + u, '/record-types/%s/events' % u)
            if kind == 'folder':
                add('folderContents/' + u, '/folders/%s/contents' % u)
            if kind == 'constant' and SKIP_CONSTANT_GET and isinstance(it.get('value'), (int, float, str, bool, type(None))):
                continue  # list already holds the typed value; getConstant adds only versionId
    add('dataSources', '/data-sources')
    for key in [k for k, v in l.items()]:
        for it in items(l, key):
            if not isinstance(it, dict) or not it.get('uuid'):
                continue
            u = it['uuid']
            add('security/' + u, '/objects/%s/security' % u)          # every object, documents included (N-022); never skipped
            add('versions/' + u, '/objects/%s/versions' % u, {'limit': 5})
            if key not in NO_DEPENDENTS:
                add('dependents/' + u, '/objects/%s/dependents' % u)
    return plan


def wave2(l, raw, app):
    plan, seen = [], set()
    listed = {it['uuid'] for k in l for it in items(l, k)}

    def rd(rel):
        p = os.path.join(raw, rel + '.json')
        try:
            return json.load(open(p, encoding='utf-8')) if os.path.getsize(p) else None
        except Exception:
            return None

    def add(name, path):
        if name not in seen and not os.path.exists(os.path.join(raw, name + '.json')):
            seen.add(name); plan.append({'name': name, 'path': path})
    for it in items(l, 'integrations'):
        r = rd('integration/' + it['uuid']) or {}
        cs = r.get('connectedSystemUuid')
        if cs:
            add('connectedSystem/' + cs, '/connected-systems/' + cs)
    a = rd('application/' + app) or {}
    for k, v in (a.get('defaultObjects') or {}).items():
        if isinstance(v, str) and 'roup' in k:
            add('group/' + v, '/groups/' + v)
            add('groupMembers/' + v, '/groups/%s/members' % v)
    ds = rd('dataSources') or {}
    for d_ in (ds.get('items', ds) if isinstance(ds, dict) else ds) or []:
        nm = d_ if isinstance(d_, str) else (d_.get('name') or d_.get('dataSourceName') or d_.get('key') or '')
        if nm:
            pl = {'name': 'dataTables/' + nm.replace('/', '_'), 'path': '/data-sources/tables', 'query': {'dataSourceName': nm}}
            if pl['name'] not in seen and not os.path.exists(os.path.join(raw, pl['name'] + '.json')):
                seen.add(pl['name']); plan.append(pl)
    for it in items(l, 'recordTypes'):
        for kind in ('recordTypeActions',):
            acts = rd(kind + '/' + it['uuid']) or []
            acts = acts.get('items', acts) if isinstance(acts, dict) else acts
            for ac in acts if isinstance(acts, list) else []:
                pu = ac.get('processModelUuid')
                if pu and pu not in listed:
                    add('processModel/' + pu, '/process-models/' + pu)
                    add('processModelNodes/' + pu, '/process-models/%s/nodes' % pu)
    return plan


def wave3(raw):
    """column lists of the tables found in wave 2"""
    plan = []
    d = os.path.join(raw, 'dataTables')
    for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        try:
            r = json.load(open(os.path.join(d, fn), encoding='utf-8')) if os.path.getsize(os.path.join(d, fn)) else None
        except Exception:
            r = None
        ds = fn[:-5]
        tables = (r.get('tables') or r.get('items')) if isinstance(r, dict) else r
        for t in tables or []:
            nm = t if isinstance(t, str) else (t.get('name') or t.get('tableName'))
            if nm:
                q = {'dataSourceName': (r.get('dataSourceName') if isinstance(r, dict) and r.get('dataSourceName') else ds), 'tableName': nm}
                plan.append({'name': 'dataColumns/%s/%s' % (ds, nm), 'path': '/data-sources/tables/columns', 'query': q})
    return plan


def main():
    a = sys.argv[1:]
    if len(a) < 3:
        print(__doc__); return 2
    l = json.load(open(a[0], encoding='utf-8'))
    p = wave1(l, a[1])
    json.dump(p, open(a[2], 'w', encoding='utf-8'), indent=0)
    print('wave1 calls:', len(p))
    if '--wave2' in a:
        i = a.index('--wave2')
        p2 = wave2(l, a[i + 1], a[1])
        json.dump(p2, open(a[i + 2], 'w', encoding='utf-8'), indent=0)
        print('wave2 calls:', len(p2))
    if '--wave3' in a:
        i = a.index('--wave3')
        p3 = wave3(a[i + 1])
        json.dump(p3, open(a[i + 2], 'w', encoding='utf-8'), indent=0)
        print('wave3 calls:', len(p3))
    return 0


if __name__ == '__main__':
    sys.exit(main())
