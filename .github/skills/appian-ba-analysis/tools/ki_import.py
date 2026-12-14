#!/usr/bin/env python3
"""Registry import: application inventories -> project Registry of Known Issues (agents/shared/known-issue-handling.md section 9,
docs/V3-CONTRACT.md sections 2.2 and 2.4).

Usage: python -I ki_import.py --project ROOT [--apps A,B] [--dry-run] [--run-id RUN-...] [--force-gate] [--force-close]

Reads   ROOT/apps/<APP>/inventory/inventory.json   (candidateIssues, candidateRisks; temporary ids Q-/LD-/R-)
        ROOT/apps/<APP>/work/quality-gate.json     (must say passed: true; --force-gate overrides and is recorded)
        ROOT/project.json                          (appCodes: unique, pattern ^[A-Z][A-Z0-9]{1,7}$; checked when the file exists)
Writes  ROOT/registry/known-issues.json            (atomic; under ROOT/registry/run.lock)
        ROOT/registry/import-report.json           (per application: counts, inventoryHash, changedCodes {added, updated, closed, reopened, groupsChanged})
        ROOT/registry/run-log.jsonl                (one event per application)
        ROOT/apps/<APP>/inventory/issue-map.json   ({"issues": {"Q-A01": "KI-001"}, "risks": {"R-A01": "RK-001"}, "inventoryHash", "changedCodes"})
Never writes into an inventory. Idempotent: a second run allocates nothing.

Rules
  * a candidate not yet in the registry (by application + local id) gets the next KI-xxx (or RK-xxx); codes are never reused;
  * a known record is updated only in the fields the inventory owns (description, evidence, components, source, category, basis);
    type, status, blocker, owner, resolution, approval and every group belong to the registry from the first import on and are never overwritten;
  * a record the inventory no longer raises is not deleted: it is set to Closed with the resolution 'no longer raised by the inventory'
    (a Legacy Defect is never touched); if the inventory raises it again it reopens with the status it had before it was closed;
  * the import refuses to close more than 30% of an application's open issues in one run (--force-close overrides);
  * an inventory that carries a KI-/GR-/RK- code is refused; two application folders with the same appCode are refused;
  * lock: the import takes registry/run.lock. When started inside a run (--run-id or env BA_RUN_ID = the id printed by `ba_state.py init`)
    it re-enters that run's lock and leaves it held; a lock held by another run is refused.
Exit: 0 ok, 1 refused (lock, gate, bad inventory, mass close), 2 usage. Standard library only.
"""
import argparse
import copy
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ba_common as bc  # noqa: E402

IMPORT_OWNED = ('description', 'evidence', 'components', 'source', 'category', 'basis')
OWNED_BY_REGISTRY = ['type', 'status', 'blocker', 'owner', 'resolution', 'approval']
APPCODE_RE = re.compile(r'^[A-Z][A-Z0-9]{1,7}$')
MAX_CLOSE_SHARE = 0.30


class Refused(Exception):
    pass


FORBIDDEN_IN_INVENTORY = re.compile(r'\b(?:KI|RK)-[0-9]{3,}\b|\bGR-(?:SIM|BLK|CAU|LNK)-[0-9]{3,}\b')


def new_registry(project):
    return {'schemaVersion': '1.0', 'project': project, 'generatedAt': bc.now_iso(), 'lastImportRun': '',
            'counters': {'KI': 0, 'GR-SIM': 0, 'GR-BLK': 0, 'GR-CAU': 0, 'GR-LNK': 0, 'RK': 0},
            'knownIssues': [], 'groups': [], 'riskRegister': [], 'mapping': [], 'importLog': [], 'decisions': []}


def find_apps(root, only):
    apps = {}
    for p in sorted(glob.glob(os.path.join(root, 'apps', '*', 'inventory', 'inventory.json'))):
        folder = os.path.basename(os.path.dirname(os.path.dirname(p)))
        apps[folder] = p
    if only:
        missing = [a for a in only if a not in apps]
        if missing:
            bc.die('application(s) without inventory: %s' % ', '.join(missing), 1)
        apps = {a: apps[a] for a in only}
    return apps


def check_inventory(app, inv):
    errs = []
    ids = [c.get('id') for c in inv.get('candidateIssues', [])] + [r.get('id') for r in inv.get('candidateRisks', [])]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        errs.append('duplicate temporary ids: %s' % ', '.join(dup))
    blob = json.dumps({k: inv.get(k) for k in ('candidateIssues', 'candidateRisks')}, ensure_ascii=False)
    hit = sorted(set(FORBIDDEN_IN_INVENTORY.findall(blob)))
    if hit:
        errs.append('registry codes inside the inventory: %s' % ', '.join(hit[:5]))
    for c in inv.get('candidateIssues', []):
        if c.get('type') not in ('Open Question', 'Defect Candidate'):
            errs.append('%s has type %r (only Open Question and Defect Candidate are written by agents)' % (c.get('id'), c.get('type')))
    return ['%s: %s' % (app, e) for e in errs]


def components(app, comps):
    return [{'application': app, 'objectId': c.get('objectId', ''), 'specifics': c.get('specifics', '')} for c in comps or []]


def issue_fields(app, c):
    f = {'source': c.get('source', ''), 'owner': c.get('owner', ''), 'description': c.get('description', ''),
         'evidence': c.get('evidence', ''), 'components': components(app, c.get('components')), 'basis': c.get('basis', 'interpreted')}
    if c.get('type') == 'Defect Candidate':
        f['category'] = c.get('category', 'other')
    return f


def index(rows, key=lambda r: r['code']):
    return {key(r): r for r in rows}


def run_import(reg, apps, run_id, rep, hashes=None, force_close=False):
    hashes = hashes or {}
    issues_by_origin = {(k['origin']['application'], k['origin']['localId']): k for k in reg['knownIssues'] if k.get('origin')}
    risks_by_origin = {(r['origin']['application'], r['origin']['localId']): r for r in reg['riskRegister'] if r.get('origin')}
    mapping = {(m['application'], m['localId']): m for m in reg['mapping']}
    issue_maps = {}
    now = bc.now_iso()
    for app, inv in apps.items():
        st = {'allocated': 0, 'updated': 0, 'unchanged': 0, 'closed': 0, 'reopened': 0, 'risksAllocated': 0, 'risksUpdated': 0, 'risksClosed': 0,
              'inventoryHash': hashes.get(app, '')}
        chg = {'added': [], 'updated': [], 'closed': [], 'reopened': [], 'groupsChanged': []}
        raised = set()
        first_new, last_new = None, None
        for c in inv.get('candidateIssues', []):
            lid = c['id']
            raised.add(lid)
            f = issue_fields(app, c)
            rec = issues_by_origin.get((app, lid))
            if rec is None:
                code = bc.next_code(reg['counters'], 'KI', 'KI')
                first_new = first_new or code
                last_new = code
                rec = {'code': code, 'type': c['type'], 'status': 'Open', 'blocker': bool(c.get('blocker')), 'source': f['source'],
                       'owner': f['owner'], 'description': f['description'], 'evidence': f['evidence'], 'components': f['components'],
                       'resolution': [], 'origin': {'application': app, 'localId': lid}, 'basis': f['basis'],
                       'createdAt': now, 'updatedAt': now, 'ownedFields': list(OWNED_BY_REGISTRY)}
                if 'category' in f:
                    rec['category'] = f['category']
                reg['knownIssues'].append(rec)
                issues_by_origin[(app, lid)] = rec
                st['allocated'] += 1
                chg['added'].append(code)
            else:
                changed = False
                fields_changed = False
                if 'owner' not in rec.get('ownedFields', []):
                    rec.setdefault('ownedFields', []).append('owner')       # records created before this rule: owner is registry-owned from now on
                for k in IMPORT_OWNED:
                    if k in f and k not in rec.get('ownedFields', []) and rec.get(k) != f[k]:
                        rec[k] = f[k]
                        changed = fields_changed = True
                reopened = False
                if rec.get('closedByImport'):
                    back = rec.pop('statusBeforeClose', None) or 'Open'
                    rec['status'] = back if back != 'Closed' else 'Open'
                    rec.pop('closedByImport', None)
                    rec.setdefault('resolution', []).append({'date': now, 'by': 'ki_import',
                                                             'text': 'raised again by the inventory (%s); status restored to %s' % (run_id, rec['status'])})
                    changed = reopened = True
                    st['reopened'] += 1
                if fields_changed:
                    chg['updated'].append(rec['code'])
                if reopened:
                    chg['reopened'].append(rec['code'])
                if rec.get('type') != c['type'] and rec.get('type') != 'Legacy Defect' and not (rec.get('type') == 'Defect Candidate' and c['type'] == 'Open Question'):
                    rep['warnings'].append('%s (%s/%s): inventory type %r differs from registry type %r; registry keeps its own' %
                                           (rec['code'], app, lid, c['type'], rec.get('type')))
                if changed:
                    rec['updatedAt'] = now
                    st['updated'] += 1
                else:
                    st['unchanged'] += 1
            m = mapping.setdefault((app, lid), {'application': app, 'localId': lid, 'code': rec['code']})
            m['code'] = rec['code']
        # risks (after the issues so relatedIssues can be translated)
        local_to_ki = {lid: issues_by_origin[(app, lid)]['code'] for (a, lid) in issues_by_origin if a == app}
        for r in inv.get('candidateRisks', []):
            lid = r['id']
            raised.add(lid)
            related = [local_to_ki.get(x, x) for x in r.get('relatedIssues', [])]
            f = {'description': r.get('description', ''), 'evidence': r.get('evidence', ''), 'components': [{'application': app, 'objectId': c.get('objectId', '')} for c in r.get('components', [])],
                 'relatedIssues': related, 'source': r.get('source', ''), 'basis': r.get('basis', 'interpreted')}
            rec = risks_by_origin.get((app, lid))
            if rec is None:
                code = bc.next_code(reg['counters'], 'RK', 'RK')
                rec = dict({'code': code}, **f)
                rec.update({'origin': {'application': app, 'localId': lid}, 'state': 'active'})
                reg['riskRegister'].append(rec)
                risks_by_origin[(app, lid)] = rec
                st['risksAllocated'] += 1
            else:
                changed = any(rec.get(k) != v for k, v in f.items())
                rec.update(f)
                if rec.get('state') == 'closed':
                    rec['state'] = 'active'
                    changed = True
                st['risksUpdated'] += 1 if changed else 0
            mapping.setdefault((app, lid), {'application': app, 'localId': lid, 'code': rec['code']})['code'] = rec['code']
        # closing what the inventory no longer raises (guard: never close more than 30% of the open issues of an application in one run)
        open_now = [rec for (a, lid), rec in issues_by_origin.items()
                    if a == app and rec.get('status') != 'Closed' and rec.get('type') != 'Legacy Defect']
        to_close = [rec for (a, lid), rec in issues_by_origin.items()
                    if a == app and lid not in raised and rec.get('status') != 'Closed' and rec.get('type') != 'Legacy Defect']
        if to_close and len(to_close) > MAX_CLOSE_SHARE * len(open_now):
            if not force_close:
                raise Refused('%s: this import would close %d of %d open issues (%d%%; the limit is %d%%): %s. A wrong or incomplete inventory looks like this. '
                              'Check the inventory, or run again with --force-close.' %
                              (app, len(to_close), len(open_now), round(100 * len(to_close) / len(open_now)), int(100 * MAX_CLOSE_SHARE),
                               ', '.join(r['code'] for r in to_close[:8]) + (' ...' if len(to_close) > 8 else '')))
            rep['warnings'].append('%s: --force-close used, %d of %d open issues closed' % (app, len(to_close), len(open_now)))
            rep.setdefault('forced', []).append('force-close:%s' % app)
        for (a, lid), rec in list(issues_by_origin.items()):
            if a != app or lid in raised or rec.get('status') == 'Closed' or rec.get('type') == 'Legacy Defect':
                continue
            chg['closed'].append(rec['code'])
            rec['statusBeforeClose'] = rec['status']
            rec['status'] = 'Closed'
            rec['closedByImport'] = True
            rec.setdefault('resolution', []).append({'date': now, 'by': 'ki_import', 'text': 'no longer raised by the inventory (%s)' % run_id})
            rec['updatedAt'] = now
            st['closed'] += 1
        for (a, lid), rec in risks_by_origin.items():
            if a == app and lid not in raised and rec.get('state') != 'closed':
                rec['state'] = 'closed'
                st['risksClosed'] += 1
        touched = set(chg['updated']) | set(chg['closed']) | set(chg['reopened'])
        chg['groupsChanged'] = sorted(g['code'] for g in reg['groups'] if g.get('state') != 'closed'
                                      and any(m.get('issue') in touched for m in g.get('members', [])))
        for k in chg:
            chg[k] = sorted(set(chg[k]), key=bc.id_number)
        st['changedCodes'] = chg
        issue_maps[app] = {'application': app, 'importRun': run_id, 'generatedAt': now, 'inventoryHash': st['inventoryHash'],
                           'changedCodes': chg,
                           'issues': {m['localId']: m['code'] for m in mapping.values() if m['application'] == app and m['code'].startswith('KI-')},
                           'risks': {m['localId']: m['code'] for m in mapping.values() if m['application'] == app and m['code'].startswith('RK-')}}
        reg['importLog'].append(dict({'ts': now, 'runId': run_id, 'application': app, 'inventoryHash': st['inventoryHash'], 'changedCodes': chg},
                                     **{k: st[k] for k in ('allocated', 'updated', 'unchanged', 'closed')}))
        if st['allocated']:
            reg['decisions'].append({'ts': now, 'what': 'import %s: allocated %s to %s (%d codes)' % (app, first_new, last_new, st['allocated']),
                                     'why': 'registry import %s' % run_id})
        rep['apps'][app] = st
    reg['mapping'] = sorted(mapping.values(), key=lambda m: (m['application'], m['localId']))
    reg['knownIssues'].sort(key=lambda k: bc.id_number(k['code']))
    reg['riskRegister'].sort(key=lambda k: bc.id_number(k['code']))
    return issue_maps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--project', required=True, help='project root (holds apps/ and registry/)')
    ap.add_argument('--apps', help='comma-separated application folders (default: all)')
    ap.add_argument('--dry-run', action='store_true', help='compute and print the report; write nothing, take no lock')
    ap.add_argument('--run-id', help='run id of the enclosing run (as printed by ba_state.py init); default: env BA_RUN_ID, else a new run')
    ap.add_argument('--force-gate', action='store_true', help='import although work/quality-gate.json is missing or failed (recorded in the log)')
    ap.add_argument('--force-close', action='store_true', help='allow closing more than 30%% of an application\'s open issues in one run')
    a = ap.parse_args(argv)
    root = a.project
    only = [x.strip() for x in a.apps.split(',')] if a.apps else None
    apps_paths = find_apps(root, only)
    if not apps_paths:
        bc.die('no apps/*/inventory/inventory.json under %s' % root, 1)
    reg_dir = os.path.join(root, 'registry')
    reg_path = os.path.join(reg_dir, 'known-issues.json')
    run_id, inherited = bc.resolve_run_id(a.run_id, 'ki-import')
    invs, folders, hashes, errors, forced = {}, {}, {}, [], []
    for app, p in apps_paths.items():
        inv = bc.read_json(p)
        errors += check_inventory(app, inv)
        code = inv.get('sourceRun', {}).get('appCode') or app
        if not APPCODE_RE.match(str(code)):
            errors.append('%s: appCode %r does not match %s' % (app, code, APPCODE_RE.pattern))
        if code in invs:
            errors.append('%s and %s both declare appCode %s; two folders must not share an application code (the second would overwrite the first)'
                          % (folders[code], app, code))
            continue
        invs[code] = inv
        folders[code] = app
        hashes[code] = bc.sha256_file(p)
        gate_path = os.path.join(root, 'apps', app, 'work', 'quality-gate.json')
        gate = bc.read_json(gate_path)
        if not (isinstance(gate, dict) and gate.get('passed') is True):
            why = 'work/quality-gate.json is missing' if gate is None else 'work/quality-gate.json says passed: false'
            if a.force_gate:
                forced.append('force-gate:%s (%s)' % (code, why))
            else:
                errors.append('%s: %s; the inventory has not passed its gate (run inv_validate.py --write-gate), or use --force-gate' % (app, why))
    proj = bc.read_json(os.path.join(root, 'project.json'))
    if proj is not None:
        listed = [x.get('appCode') for x in proj.get('applications', [])]
        bad = [c for c in listed if not APPCODE_RE.match(str(c))]
        dup = sorted({c for c in listed if listed.count(c) > 1})
        if bad:
            errors.append('project.json: invalid appCode(s): %s' % ', '.join(map(str, bad)))
        if dup:
            errors.append('project.json: duplicate appCode(s): %s' % ', '.join(dup))
        for c in invs:
            if c not in listed:
                errors.append('%s: appCode %s is not listed in project.json' % (folders[c], c))
    else:
        forced.append('no project.json: appCodes not cross-checked')
    if errors:
        bc.die('REFUSED:\n  ' + '\n  '.join(errors), 1)

    def do(reg, took=False):
        rep = {'runId': run_id, 'inheritedRun': inherited, 'generatedAt': bc.now_iso(), 'dryRun': a.dry_run, 'tookOverStaleLock': took,
               'apps': {}, 'warnings': [], 'forced': [x for x in forced if not x.startswith('no project.json')]}
        if any(x.startswith('no project.json') for x in forced):
            rep['warnings'].append('no project.json: appCodes were not cross-checked (ba_project.py init creates it)')
        before = copy.deepcopy(reg['counters'])
        try:
            maps = run_import(reg, invs, run_id, rep, hashes, a.force_close)
        except Refused as e:
            bc.die('REFUSED: %s' % e, 1)
        reg['lastImportRun'] = run_id
        reg['generatedAt'] = bc.now_iso()
        rep['counters'] = {'before': before, 'after': reg['counters']}
        rep['totals'] = {'knownIssues': len(reg['knownIssues']), 'riskRegister': len(reg['riskRegister']), 'mapping': len(reg['mapping'])}
        return rep, maps

    if a.dry_run:
        reg = bc.read_json(reg_path) or new_registry(os.path.basename(os.path.abspath(root)))
        rep, _ = do(reg)
        print(json.dumps(rep, ensure_ascii=False, indent=1))
        return 0
    try:
        with bc.shared_lock(os.path.join(reg_dir, 'run.lock'), run_id) as (info, took, reentered):
            reg = bc.read_json(reg_path) or new_registry(os.path.basename(os.path.abspath(root)))
            bc.append_jsonl(os.path.join(reg_dir, 'run-log.jsonl'), {'ts': bc.now_iso(), 'runId': run_id, 'agent': 'ki-import', 'unit': 'import',
                                                                  'event': 'takeover' if took else 'start', 'message': 'apps: %s' % ', '.join(invs)})
            for x in forced:
                bc.append_jsonl(os.path.join(reg_dir, 'run-log.jsonl'), {'ts': bc.now_iso(), 'runId': run_id, 'agent': 'ki-import', 'unit': 'import',
                                                                      'event': 'warn', 'message': 'override: ' + x})
            rep, maps = do(reg, took)
            for x in rep['forced']:
                reg.setdefault('decisions', []).append({'ts': bc.now_iso(), 'what': 'import override %s' % x, 'why': 'recorded by ki_import (run %s)' % run_id})
            bc.write_json_atomic(reg_path, reg)
            bc.write_json_atomic(os.path.join(reg_dir, 'import-report.json'), rep)
            for app, m in maps.items():
                bc.write_json_atomic(os.path.join(root, 'apps', folders[app], 'inventory', 'issue-map.json'), m)
            for app, st in rep['apps'].items():
                bc.append_jsonl(os.path.join(reg_dir, 'run-log.jsonl'), {'ts': bc.now_iso(), 'runId': run_id, 'agent': 'ki-import', 'unit': 'import:%s' % app,
                                                                      'event': 'done', 'counts': {k: v for k, v in st.items() if k != 'changedCodes'}})
    except RuntimeError as e:
        bc.die('REFUSED: %s' % e, 1)
    tot = {k: sum(st[k] for st in rep['apps'].values()) for k in ('allocated', 'updated', 'unchanged', 'closed', 'risksAllocated')}
    print('import %s: %s; registry now holds %d issues, %d risks (warnings: %d)' % (run_id, json.dumps(tot), rep['totals']['knownIssues'],
                                                                                   rep['totals']['riskRegister'], len(rep['warnings'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
