#!/usr/bin/env python3
"""Portfolio Index builder (docs/V3-CONTRACT.md section 2.3; agents/shared/known-issue-handling.md section 10).

Usage: python -I portfolio_build.py --project ROOT [--apps A,B] [--out ROOT/registry] [--include-single] [--no-lock] [--run-id RUN-...]

Reads   ROOT/apps/<APP>/inventory/inventory.json (every application in scope), ROOT/registry/known-issues.json (links only),
        ROOT/registry/portfolio-confirmations.json (confirmed matches from the BA or the coordinator), ROOT/registry/portfolio-ids.json
Writes  <out>/portfolio-index.json, <out>/portfolio-links.json, <out>/portfolio-ids.json   (<out> relative to ROOT unless absolute;
        atomic; under registry/run.lock unless --no-lock because the caller holds it)
It never edits an inventory or the registry. It is derived: delete and rebuild any time; ids ES-/SA-/AE- stay stable because
portfolio-ids.json maps every normalized key to its id.

What it builds
  applications      one row per inventory
  externalSystems   one row per external system (connected system objects and external interfaces), merged across applications when the
                    normalized key matches; per property (authentication, baseUrl, contract, owner) known or UNKNOWN and in which
                    application it is known (the 'one inventory knows what the other lacks' case)
  sharedAssets      tables, groups, constants, folders, documents, queues, connected systems, integrations, plugins, record types that
                    appear in two or more applications (--include-single: all)
  edges             application-to-application edges: unresolvedReferences that resolve in another inventory (by uuid: exact; by name
                    and type: name-and-type; by normalized name: normalized-name) and 'shares-<kind>' edges through shared assets
  unresolvedReferences  (extra key) every reference that did not resolve, so nothing is silently dropped
Matches by name are candidates (confirmed false) until portfolio-confirmations.json lists them; a uuid match is exact and confirmed.
portfolio-confirmations.json: {"confirmed": ["group|claimsadmins", "connectedSystem|paymentsgateway", "A:OBJ-0001->B:OBJ-0002|references"]}
(keys are '<kind>|<normalizedKey>' for assets and systems, the edge key for edges; the coordinator or the BA writes the file under registry/run.lock).
Exit 0 ok, 1 refused, 2 usage. Standard library only.
"""
import argparse
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ba_common as bc  # noqa: E402

TYPE_ALIAS = {'datatype': 'cdt', 'cdt': 'cdt', 'recordtype': 'recordType', 'connectedsystem': 'connectedSystem'}
ASSET_KINDS = {'dbTable': 'table', 'group': 'group', 'constant': 'constant', 'folder': 'folder', 'document': 'document', 'queue': 'queue',
               'connectedSystem': 'connectedSystem', 'integration': 'integration', 'plugin': 'plugin', 'recordType': 'recordType'}
UNKNOWN_WORDS = ('unknown', 'n/a', 'not in source', 'not found')


def norm(s):
    return re.sub(r'[^a-z0-9]+', '', str(s or '').lower())


def norm_uuid(u):
    return str(u or '').strip().strip('{}').lower()


def ref_name(u):
    u = str(u or '')
    return u.split('}', 1)[1] if '}' in u else ''


def alias_type(t):
    return TYPE_ALIAS.get(str(t or '').lower(), t)


class Ids:
    """Stable ids: key -> id, never reused."""

    def __init__(self, data):
        self.map = dict(data or {})
        self.next = {}
        for k, v in self.map.items():
            self.next[v.split('-')[0]] = max(self.next.get(v.split('-')[0], 0), bc.id_number(v))

    def get(self, prefix, key):
        full = '%s|%s' % (prefix, key)
        if full not in self.map:
            self.next[prefix] = self.next.get(prefix, 0) + 1
            self.map[full] = '%s-%03d' % (prefix, self.next[prefix])
        return self.map[full]


def load_apps(root, only):
    apps = {}
    for p in sorted(glob.glob(os.path.join(root, 'apps', '*', 'inventory', 'inventory.json'))):
        folder = os.path.basename(os.path.dirname(os.path.dirname(p)))
        inv = bc.read_json(p)
        code = inv.get('sourceRun', {}).get('appCode') or folder
        if only and code not in only and folder not in only:
            continue
        apps[code] = {'folder': folder, 'path': p, 'inv': inv}
    return apps


def known(value):
    v = str(value or '').strip()
    return bool(v) and not any(v.lower().startswith(w) for w in UNKNOWN_WORDS)


def merge_prop(cur, value, app):
    """Keep the first known value; remember where it is known."""
    if cur.get('status') == 'known':
        return cur
    if known(value):
        return {'status': 'known', 'value': str(value), 'knownIn': app}
    return {'status': 'UNKNOWN'}


def build(apps, registry, confirmations, ids, include_single):
    obj_index, by_uuid, by_name = {}, {}, {}
    for code, a in apps.items():
        for o in a['inv'].get('objects', []):
            rec = {'application': code, 'objectId': o['id'], 'uuid': o.get('uuid', ''), 'name': o.get('name', ''), 'type': o.get('type', '')}
            obj_index[(code, o['id'])] = rec
            if o.get('uuid'):
                by_uuid.setdefault(norm_uuid(o['uuid']), []).append(rec)
            by_name.setdefault(norm(o.get('name')), []).append(rec)
    conf_keys = {c if isinstance(c, str) else c.get('key') for c in (confirmations or {}).get('confirmed', [])}

    # ------------------------------------------------------------ edges from unresolvedReferences
    edges, unresolved = [], []
    for code, a in apps.items():
        for u in a['inv'].get('unresolvedReferences', []):
            hit, conf = None, ''
            for rec in by_uuid.get(norm_uuid(u.get('uuid')), []):
                if rec['application'] != code:
                    hit, conf = rec, 'exact'
                    break
            if hit is None:
                nm = ref_name(u.get('uuid')) or ''
                if nm:
                    cands = [r for r in by_name.get(norm(nm), []) if r['application'] != code]
                    typed = [r for r in cands if alias_type(r['type']) == alias_type(u.get('probableType'))]
                    if typed:
                        hit, conf = typed[0], 'name-and-type'
                    elif cands:
                        hit, conf = cands[0], 'normalized-name'
            if hit is None:
                unresolved.append({'application': code, 'uuid': u.get('uuid', ''), 'foundIn': u.get('foundIn', ''),
                                   'probableType': u.get('probableType', ''), 'reason': u.get('reason', '')})
                continue
            key = '%s:%s->%s:%s|references' % (code, u.get('foundIn'), hit['application'], hit['objectId'])
            edges.append({'id': ids.get('AE', key), 'from': {'application': code, 'objectId': u.get('foundIn', '')},
                          'to': {'application': hit['application'], 'objectId': hit['objectId'], 'uuid': hit['uuid']},
                          'kind': 'references' + ('-' + str(u['probableType']) if u.get('probableType') else ''), 'via': 'unresolvedReferences',
                          'matchConfidence': conf, 'confirmed': conf == 'exact' or key in conf_keys})

    # ------------------------------------------------------------ shared assets
    assets = {}

    def add_asset(kind, name, app, object_id, uuid=''):
        key = '%s|%s' % (kind, norm(name))
        a = assets.setdefault(key, {'kind': kind, 'names': set(), 'uses': {}, 'uuids': set()})
        a['names'].add(name)
        a['uses'].setdefault((app, object_id), True)
        if uuid:
            a['uuids'].add(norm_uuid(uuid))

    for code, a in apps.items():
        inv = a['inv']
        for o in inv.get('objects', []):
            kind = ASSET_KINDS.get(o.get('type'))
            if kind:
                add_asset(kind, o.get('name', ''), code, o['id'], o.get('uuid', ''))
            for s in o.get('security', []) or []:
                if s.get('group'):
                    add_asset('group', s['group'], code, o['id'])
        for g in inv.get('groupUsage', []):
            # groupUsage[].usedBy holds readable names, not object ids: the group counts as used by the application
            add_asset('group', g.get('group', ''), code, '')
        for d in inv.get('dbObjects', []):
            if d.get('kind') == 'table':
                add_asset('table', d.get('name', ''), code, '')
        for d in inv.get('dataModel', []):
            if d.get('table'):
                add_asset('table', d['table'], code, '')
        for p in inv.get('plugins', []):
            for oid in [x.get('id') if isinstance(x, dict) else x for x in p.get('usedBy', [])] or ['']:
                add_asset('plugin', p.get('id') or p.get('name', ''), code, oid or '')
    shared = []
    for key, a in sorted(assets.items()):
        apps_using = sorted({app for app, _ in a['uses']})
        if len(apps_using) < 2 and not include_single:
            continue
        same_uuid = len(a['uuids']) == 1 and len(apps_using) > 1
        names = sorted(a['names'])
        conf = 'exact' if same_uuid else ('name-and-type' if len(names) == 1 else 'normalized-name')
        sid = ids.get('SA', key)
        shared.append({'id': sid, 'kind': a['kind'], 'key': names[0], 'normalizedKey': key.split('|', 1)[1],
                       'usedBy': [{'application': app, 'objectId': oid} for (app, oid) in sorted(a['uses'])],
                       'matchConfidence': conf, 'confirmed': conf == 'exact' or key in conf_keys, 'knownIssues': []})
        if len(apps_using) > 1:
            pairs = {}
            for (app, oid) in sorted(a['uses']):
                pairs.setdefault(app, (app, oid))
            plist = [pairs[x] for x in sorted(pairs)]
            for i, (fa, fo) in enumerate(plist):
                for (ta, to) in plist[i + 1:]:
                    k = '%s:%s->%s:%s|shares-%s|%s' % (fa, fo, ta, to, a['kind'], key)
                    edges.append({'id': ids.get('AE', k), 'from': {'application': fa, 'objectId': fo},
                                  'to': {'application': ta, 'objectId': to, 'uuid': ''}, 'kind': 'shares-' + a['kind'], 'via': 'shared-asset',
                                  'matchConfidence': conf, 'confirmed': conf == 'exact' or key in conf_keys, 'asset': sid})

    # ------------------------------------------------------------ external systems
    systems = {}

    def system(kind, name, app):
        key = '%s|%s' % (kind, norm(name))
        s = systems.setdefault(key, {'kind': kind, 'names': set(), 'usedBy': [], 'apps': set(),
                                     'properties': {p: {'status': 'UNKNOWN'} for p in ('authentication', 'baseUrl', 'contract', 'owner')}})
        s['names'].add(name)
        s['apps'].add(app)
        return key, s

    for code, a in apps.items():
        inv = a['inv']
        objs = {o['id']: o for o in inv.get('objects', [])}
        cs_of_object = {}
        for o in inv.get('objects', []):
            if o.get('type') == 'connectedSystem':
                key, s = system('connectedSystem', o.get('name', ''), code)
                d = o.get('details') or {}
                url = d.get('baseUrl') or d.get('url') or d.get('endpoint') or d.get('baseURL')
                s['properties']['baseUrl'] = merge_prop(s['properties']['baseUrl'], url, code)
                for dep in [d.get('id') if isinstance(d, dict) else d for d in o.get('dependents', []) or []]:
                    if not dep:
                        continue
                    s['usedBy'].append({'application': code, 'objectId': dep, 'externalInterface': ''})
                    cs_of_object.setdefault(dep, set()).add(key)
                s['usedBy'].append({'application': code, 'objectId': o['id'], 'externalInterface': ''})
        for ei in inv.get('externalInterfaces', []):
            if ei.get('locality') == 'internal':
                continue
            target = None
            for oid in ei.get('objectIds', []):
                for key in sorted(cs_of_object.get(oid, ())):
                    target = key
                    break
                if target:
                    break
            if target:
                s = systems[target]
                s['apps'].add(code)
            else:
                kind = 'database' if ei.get('locality') == 'database' else ('http-endpoint' if re.search(r'http|rest|soap|web', str(ei.get('protocol', '')), re.I) else 'other')
                target, s = system(kind, ei.get('counterpart') or ei.get('id', ''), code)
            s['properties']['authentication'] = merge_prop(s['properties']['authentication'], ei.get('auth'), code)
            s['properties']['contract'] = merge_prop(s['properties']['contract'], ei.get('data'), code)
            for oid in ei.get('objectIds', []) or ['']:
                s['usedBy'].append({'application': code, 'objectId': oid, 'externalInterface': ei.get('id', '')})
        _ = objs
    ext = []
    for key, s in sorted(systems.items()):
        names = sorted(s['names'])
        multi = len(s['apps']) > 1
        conf = 'name-and-type' if len(names) == 1 else 'normalized-name'
        uses, seen = [], set()
        for u in s['usedBy']:
            t = (u['application'], u['objectId'], u['externalInterface'])
            if t not in seen:
                seen.add(t)
                uses.append(u)
        uses.sort(key=lambda u: (u['application'], u['objectId'], u['externalInterface']))
        ext.append({'id': ids.get('ES', key), 'name': names[0], 'normalizedKey': key.split('|', 1)[1], 'kind': s['kind'], 'usedBy': uses,
                    'properties': s['properties'], 'matchConfidence': conf,
                    'confirmed': (not multi) or key in conf_keys, 'knownIssues': []})

    # ------------------------------------------------------------ links to the registry
    by_comp = {}
    for k in (registry or {}).get('knownIssues', []):
        for c in k.get('components', []):
            by_comp.setdefault((c.get('application'), c.get('objectId')), set()).add(k['code'])
    links = {}
    for entry in ext + shared:
        codes = set()
        for u in entry['usedBy']:
            codes |= by_comp.get((u['application'], u['objectId']), set())
        entry['knownIssues'] = sorted(codes, key=bc.id_number)
        for c in codes:
            links.setdefault(c, []).append(entry['id'])
    links = {k: sorted(v) for k, v in sorted(links.items(), key=lambda kv: bc.id_number(kv[0]))}
    uniq = {}
    for e in edges:
        uniq.setdefault(e['id'], e)
    edges = sorted(uniq.values(), key=lambda e: e['id'])
    ext.sort(key=lambda e: e['id'])
    shared.sort(key=lambda e: e['id'])
    unresolved.sort(key=lambda u: (u['application'], u['uuid'], u['foundIn']))
    return ext, shared, edges, unresolved, links


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--project', required=True)
    ap.add_argument('--apps')
    ap.add_argument('--out', default='registry')
    ap.add_argument('--include-single', action='store_true', help='list shared-asset candidates used by one application too')
    ap.add_argument('--no-lock', action='store_true', help='the caller already holds registry/run.lock')
    ap.add_argument('--run-id', help='run id of the enclosing run (as printed by ba_state.py init); default: env BA_RUN_ID, else a new run. '
                    'The same run id re-enters registry/run.lock; the lock of another run is refused')
    a = ap.parse_args(argv)
    root = a.project
    only = [x.strip() for x in a.apps.split(',')] if a.apps else None
    apps = load_apps(root, only)
    if not apps:
        bc.die('no apps/*/inventory/inventory.json under %s' % root, 1)
    out = a.out if os.path.isabs(a.out) else os.path.join(root, a.out)
    reg_dir = os.path.join(root, 'registry')
    run_id, _inh = bc.resolve_run_id(a.run_id, 'portfolio-build')
    held = None
    if not a.no_lock:
        held = bc.shared_lock(os.path.join(reg_dir, 'run.lock'), run_id)
        try:
            held.__enter__()
        except RuntimeError as e:
            bc.die('REFUSED: %s' % e, 1)
    try:
        registry = bc.read_json(os.path.join(reg_dir, 'known-issues.json'), {})
        conf = bc.read_json(os.path.join(reg_dir, 'portfolio-confirmations.json'), {})
        ids = Ids(bc.read_json(os.path.join(out, 'portfolio-ids.json'), {}) or bc.read_json(os.path.join(reg_dir, 'portfolio-ids.json'), {}))
        ext, shared, edges, unresolved, links = build(apps, registry, conf, ids, a.include_single)
        index = {'schemaVersion': '1.0', 'project': os.path.basename(os.path.abspath(root)), 'generatedAt': bc.now_iso(),
                 'builtBy': 'tools/portfolio_build.py',
                 'inputs': [{'application': c, 'inventory': os.path.relpath(x['path'], root).replace('\\', '/'), 'hash': bc.sha256_file(x['path'])}
                            for c, x in sorted(apps.items())],
                 'applications': [{'appCode': c, 'name': x['inv'].get('sourceRun', {}).get('application', ''),
                                   'uuid': x['inv'].get('sourceRun', {}).get('applicationUuid', ''),
                                   'appianVersion': x['inv'].get('sourceRun', {}).get('appianVersion', '')} for c, x in sorted(apps.items())],
                 'externalSystems': ext, 'sharedAssets': shared, 'edges': edges, 'unresolvedReferences': unresolved}
        bc.write_json_atomic(os.path.join(out, 'portfolio-index.json'), index)
        bc.write_json_atomic(os.path.join(out, 'portfolio-links.json'), links)
        bc.write_json_atomic(os.path.join(out, 'portfolio-ids.json'), dict(sorted(ids.map.items())))
    finally:
        if held is not None:
            held.__exit__(None, None, None)
    n_unconf = sum(1 for x in ext + shared if not x['confirmed']) + sum(1 for e in edges if not e['confirmed'])
    print('portfolio index: %d applications, %d external systems, %d shared assets, %d edges, %d unresolved references left; '
          '%d candidates not confirmed; links for %d issues' % (len(apps), len(ext), len(shared), len(edges), len(unresolved), n_unconf, len(links)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
