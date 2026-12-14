#!/usr/bin/env python3
"""Project-level helper for the BA run: project.json, the S0 gate, the handoff keys of the inventory phase, the verification loop counter,
and the freshness test between an inventory and the registry import (docs/V3-CONTRACT.md 2.6, 2.9 and 8; RUN-SEQUENCE.md).

Usage
  python -I ba_project.py init     --project ROOT --name NAME --app APP[:Display name] [--app ...] [--export APP=PATH] [--mcp APP=URL]
                                    [--out-of-package APP=PATH] [--max-loops 3]
  python -I ba_project.py check    --project ROOT                        S0 gate: appCodes unique and valid, source paths exist, folders agree
  python -I ba_project.py handoff  --project ROOT [--app APP[,APP]]       write the keys inventory, sourceManifest, registry, portfolioIndex of
                                                                          apps/<APP>/handoff.json (Phase G6); other keys are left alone
  python -I ba_project.py loop     --project ROOT --app APP [--status | --reset --reason TEXT]
                                    default: start the next verification loop; refuses when limits.maxVerificationLoops is reached
  python -I ba_project.py fresh    --project ROOT --app APP               exit 0 when the inventory hash recorded by the last registry import
                                                                          equals the hash of inventory/inventory.json now, else exit 1

Files: ROOT/project.json (section 2.9); ROOT/apps/<APP>/handoff.json (2.6); ROOT/apps/<APP>/verification/loop.json
       {"application", "count", "max", "history": [{"n", "ts", "runId"}], "resets": [...]}
Every write is atomic. Exit: 0 ok, 1 gate failed or refused, 2 usage. Standard library only.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ba_common as bc  # noqa: E402

APPCODE_RE = re.compile(r'^[A-Z][A-Z0-9]{1,7}$')
HANDOFF_KEYS = ('inventory', 'sourceManifest', 'registry', 'portfolioIndex')


def project_path(root):
    return os.path.join(root, 'project.json')


def load_project(root):
    p = bc.read_json(project_path(root))
    if p is None:
        bc.die('no project.json under %s (run: ba_project.py init)' % root, 1)
    return p


def app_codes(proj, only=None):
    codes = [x.get('appCode') for x in proj.get('applications', [])]
    if only:
        miss = [c for c in only if c not in codes]
        if miss:
            bc.die('application(s) not in project.json: %s' % ', '.join(miss), 1)
        return only
    return codes


def parse_kv(items, what):
    out = {}
    for it in items or []:
        if '=' not in it:
            bc.die('%s expects APP=VALUE, got %r' % (what, it), 2)
        k, v = it.split('=', 1)
        out.setdefault(k.strip(), []).append(v.strip())
    return out


def cmd_init(a):
    root = a.project
    if os.path.exists(project_path(root)):
        bc.die('REFUSED: %s already exists; edit it by hand or remove it first' % project_path(root), 1)
    exports, mcps, oop = parse_kv(a.export, '--export'), parse_kv(a.mcp, '--mcp'), parse_kv(a.out_of_package, '--out-of-package')
    apps = []
    errs = []
    for spec in a.app:
        code, _, name = spec.partition(':')
        code = code.strip()
        if not APPCODE_RE.match(code):
            errs.append('appCode %r does not match %s' % (code, APPCODE_RE.pattern))
        if any(x['appCode'] == code for x in apps):
            errs.append('appCode %s given twice' % code)
        apps.append({'appCode': code, 'name': name.strip(), 'folder': 'apps/%s' % code,
                     'sources': {'export': (exports.get(code) or [None])[0], 'mcp': {'site': (mcps.get(code) or [None])[0]},
                                 'outOfPackage': oop.get(code, [])}})
    for kv in (exports, mcps, oop):
        for k in kv:
            if k not in [x['appCode'] for x in apps]:
                errs.append('source given for unknown application %s' % k)
    if errs:
        bc.die('REFUSED:\n  ' + '\n  '.join(errs), 1)
    proj = {'schemaVersion': '1.0', 'project': a.name, 'createdAt': bc.now_iso(), 'applications': apps,
            'runOrder': ['inventory', 'registry-import', 'stories', 'verification'],
            'limits': {'maxVerificationLoops': a.max_loops, 'staleLockMinutes': bc.STALE_LOCK_MINUTES},
            'excel': {'dynamicArrays': 'unknown'}}
    os.makedirs(os.path.join(root, 'registry'), exist_ok=True)
    for x in apps:
        for sub in ('work', 'inventory', 'stories', 'verification'):
            os.makedirs(os.path.join(root, 'apps', x['appCode'], sub), exist_ok=True)
    bc.write_json_atomic(project_path(root), proj)
    print('project %s created: %d application(s) (%s), registry/ and apps/<APP>/{work,inventory,stories,verification} made' %
          (a.name, len(apps), ', '.join(x['appCode'] for x in apps)))
    return 0


def cmd_check(a):
    root = a.project
    proj = load_project(root)
    errs, warns = [], []
    apps = proj.get('applications', [])
    codes = [x.get('appCode') for x in apps]
    if not apps:
        errs.append('project.json lists no application')
    for c in sorted({c for c in codes if codes.count(c) > 1}):
        errs.append('appCode %s is listed twice' % c)
    for x in apps:
        c = x.get('appCode')
        if not APPCODE_RE.match(str(c)):
            errs.append('appCode %r does not match %s' % (c, APPCODE_RE.pattern))
        exp = (x.get('sources') or {}).get('export')
        if exp and not os.path.exists(exp):
            errs.append('%s: export path does not exist: %s' % (c, exp))
        for o in (x.get('sources') or {}).get('outOfPackage', []):
            if not os.path.exists(o):
                errs.append('%s: out-of-package path does not exist: %s' % (c, o))
        if not exp and not ((x.get('sources') or {}).get('mcp') or {}).get('site'):
            errs.append('%s: neither an export path nor an MCP site is given' % c)
        folder = os.path.join(root, x.get('folder') or 'apps/%s' % c)
        if not os.path.isdir(folder):
            errs.append('%s: folder %s does not exist' % (c, x.get('folder')))
        inv = bc.read_json(os.path.join(root, 'apps', str(c), 'inventory', 'inventory.json'))
        if inv is not None and inv.get('sourceRun', {}).get('appCode') != c:
            errs.append('%s: inventory.json says appCode %r' % (c, inv.get('sourceRun', {}).get('appCode')))
    on_disk = sorted(d for d in os.listdir(os.path.join(root, 'apps'))) if os.path.isdir(os.path.join(root, 'apps')) else []
    for d in on_disk:
        if d not in codes:
            warns.append('apps/%s exists but is not listed in project.json' % d)
    lim = proj.get('limits') or {}
    if not isinstance(lim.get('maxVerificationLoops'), int) or lim['maxVerificationLoops'] < 1:
        errs.append('limits.maxVerificationLoops must be an integer >= 1')
    for w in warns:
        print('WARN ' + w)
    for e in errs:
        print('FAIL ' + e)
    print('S0 gate: %d application(s), %d finding(s), %d warning(s)' % (len(apps), len(errs), len(warns)))
    return 1 if errs else 0


def cmd_handoff(a):
    root = a.project
    proj = load_project(root)
    only = [x.strip() for x in a.app.split(',')] if a.app else None
    codes = app_codes(proj, only)
    reg_p = os.path.join(root, 'registry', 'known-issues.json')
    pi_p = os.path.join(root, 'registry', 'portfolio-index.json')
    problems = []
    plans = []
    for c in codes:
        d = os.path.join(root, 'apps', c)
        inv_p = os.path.join(d, 'inventory', 'inventory.json')
        map_p = os.path.join(d, 'inventory', 'issue-map.json')
        man_p = os.path.join(d, 'work', 'sourceManifest.json')
        inv = bc.read_json(inv_p)
        for what, p in (('inventory.json', inv_p), ('issue-map.json', map_p), ('work/sourceManifest.json', man_p),
                        ('registry/known-issues.json', reg_p), ('registry/portfolio-index.json', pi_p)):
            if not os.path.isfile(p):
                problems.append('%s: missing %s' % (c, what))
        if inv is None:
            continue
        counts = {k: len(inv.get(k) or []) for k in ('objects', 'businessRules', 'stateModels', 'candidateIssues', 'executionPatterns', 'testBasis')}
        plans.append((c, d, inv, counts, inv_p, man_p))
    if problems:
        bc.die('REFUSED (nothing written):\n  ' + '\n  '.join(problems), 1)
    for c, d, inv, counts, inv_p, man_p in plans:
        hp = os.path.join(d, 'handoff.json')
        h = bc.read_json(hp) or {'schemaVersion': '1.0', 'application': c}
        h['application'] = c
        h['updatedAt'] = bc.now_iso()
        h['inventory'] = {'path': 'inventory/inventory.json', 'schemaVersion': inv.get('schemaVersion', ''), 'hash': bc.sha256_file(inv_p), 'counts': counts}
        h['sourceManifest'] = {'path': 'work/sourceManifest.json', 'hash': bc.sha256_file(man_p)}
        h['registry'] = {'path': '../../registry/known-issues.json', 'issueMap': 'inventory/issue-map.json', 'hash': bc.sha256_file(reg_p)}
        h['portfolioIndex'] = {'path': '../../registry/portfolio-index.json', 'hash': bc.sha256_file(pi_p)}
        bc.write_json_atomic(hp, h)
        print('handoff %s: keys %s written (inventory hash %s...)' % (c, ', '.join(HANDOFF_KEYS), h['inventory']['hash'][:12]))
    return 0


def loop_path(root, app):
    return os.path.join(root, 'apps', app, 'verification', 'loop.json')


def cmd_loop(a):
    root = a.project
    proj = load_project(root)
    app_codes(proj, [a.app])
    mx = int((proj.get('limits') or {}).get('maxVerificationLoops', 3))
    p = loop_path(root, a.app)
    st = bc.read_json(p) or {'application': a.app, 'count': 0, 'max': mx, 'history': [], 'resets': []}
    st['max'] = mx
    if a.status:
        print(json.dumps({'application': a.app, 'count': st['count'], 'max': mx, 'remaining': max(0, mx - st['count'])}))
        return 0
    if a.reset:
        if not (a.reason or '').strip():
            bc.die('REFUSED: --reason is required (the BA decides after the limit is reached)', 1)
        st['resets'].append({'ts': bc.now_iso(), 'afterLoops': st['count'], 'reason': a.reason.strip()})
        st['count'] = 0
        bc.write_json_atomic(p, st)
        print('loop counter of %s reset (decision recorded)' % a.app)
        return 0
    if st['count'] >= mx:
        print('REFUSED: %s has already used %d of %d verification loops; stop and let the BA decide (ba_project.py loop --reset --reason "...")'
              % (a.app, st['count'], mx))
        return 1
    st['count'] += 1
    st['history'].append({'n': st['count'], 'ts': bc.now_iso(), 'runId': os.environ.get('BA_RUN_ID', '')})
    bc.write_json_atomic(p, st)
    print(json.dumps({'application': a.app, 'loop': st['count'], 'max': mx, 'remaining': mx - st['count']}))
    return 0


def cmd_fresh(a):
    root = a.project
    inv_p = os.path.join(root, 'apps', a.app, 'inventory', 'inventory.json')
    if not os.path.isfile(inv_p):
        print(json.dumps({'application': a.app, 'fresh': False, 'why': 'inventory.json is missing'}))
        return 1
    now = bc.sha256_file(inv_p)
    m = bc.read_json(os.path.join(root, 'apps', a.app, 'inventory', 'issue-map.json')) or {}
    recorded = m.get('inventoryHash')
    src = 'issue-map.json'
    if not recorded:
        rep = bc.read_json(os.path.join(root, 'registry', 'import-report.json')) or {}
        recorded = (rep.get('apps', {}).get(a.app) or {}).get('inventoryHash')
        src = 'import-report.json'
    if not recorded:
        print(json.dumps({'application': a.app, 'fresh': False, 'why': 'no import has recorded this inventory (registry import needed)'}))
        return 1
    ok = recorded == now
    print(json.dumps({'application': a.app, 'fresh': ok, 'recordedBy': src, 'importHash': recorded[:16], 'inventoryHash': now[:16],
                      'why': '' if ok else 'inventory.json changed after the last registry import (registry import needed)'}))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd')
    p = sub.add_parser('init'); p.add_argument('--project', required=True); p.add_argument('--name', required=True)
    p.add_argument('--app', action='append', required=True, help='APP or APP:Display name; repeat for every application')
    p.add_argument('--export', action='append'); p.add_argument('--mcp', action='append'); p.add_argument('--out-of-package', action='append')
    p.add_argument('--max-loops', type=int, default=3); p.set_defaults(fn=cmd_init)
    p = sub.add_parser('check'); p.add_argument('--project', required=True); p.set_defaults(fn=cmd_check)
    p = sub.add_parser('handoff'); p.add_argument('--project', required=True); p.add_argument('--app'); p.set_defaults(fn=cmd_handoff)
    p = sub.add_parser('loop'); p.add_argument('--project', required=True); p.add_argument('--app', required=True)
    p.add_argument('--status', action='store_true'); p.add_argument('--reset', action='store_true'); p.add_argument('--reason')
    p.set_defaults(fn=cmd_loop)
    p = sub.add_parser('fresh'); p.add_argument('--project', required=True); p.add_argument('--app', required=True); p.set_defaults(fn=cmd_fresh)
    a = ap.parse_args(argv)
    if not getattr(a, 'fn', None):
        ap.print_help()
        return 2
    return a.fn(a)


if __name__ == '__main__':
    sys.exit(main())
