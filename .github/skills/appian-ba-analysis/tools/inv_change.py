#!/usr/bin/env python3
"""Change-mode tooling for the Inventory Agent (agents/shared/change-mode.md, section 2).

Usage: python -I inv_change.py plan       --findings <findings.json> --inventory <inventory.json> --out <changePlan.json>
       python -I inv_change.py baseline   --inventory <inventory.json> --out <work/change/baseline-hashes.json>
       python -I inv_change.py apply-check --baseline <baseline-hashes.json> --inventory <inventory.json> --plan <changePlan.json>
                                          --out <changeset.json> [--from-run RUN-...] [--to-run RUN-...] [--application <APP>]

plan        Writes the changePlan.json SKELETON from the findings routed to `inventory` or `both`: one entry per target id with register
            (from the id prefix), recordId, whether the record exists, the finding id and the finding's action as `reason`. The agent then
            fills `field`, `old`, `new` (and `action`: modify | add | remove) BEFORE it changes anything. A finding with no target id is
            invalid and is listed under `rejected` (it goes back to its author); a target that is not an inventory id (a story id) is skipped.
baseline    Hashes every record of every list register (canonical JSON, sorted keys) and the small dict registers (baseline, personas
            fallback blocks and so on). Fields the field-basis map declares Derived (precedents, dependents, counts, status, expectedLegacy ...)
            are left out, so a legitimate re-derivation of an untouched record is not a change. Volatile blocks (summary, sourceRun) are skipped.
            Run it BEFORE the patch. The file lives outside the inventory.
apply-check Run AFTER the patch (and after inv_subtypes / inv_derive / inv_merge). Compares the hashes with the baseline:
            * a record modified or removed that no plan entry names, or a record added in a register without a planned `add` entry,
              is a VIOLATION (exit 1): revert it and log it;
            * a planned record that did not change is a warning.
            Writes changeset.json ({added, modified, removed, groupsChanged: []}; ids of any inventory register; candidate issues by
            temporary id; records without an id are listed as `<register>:<hash8>`) and <out dir>/change-check-report.json (violations,
            warnings, counts). groupsChanged is filled by the registry step, not here.

Records are keyed by `id`; dependencies by from|to|kind; records with no id by their content hash (a change shows as removed + added).
Exit codes: 0 ok, 1 violations, 2 usage or unreadable input. Stdlib only; never modifies the inventory.
"""
import sys, os, re, json, hashlib, argparse, datetime
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
FIELD_BASIS = os.path.join(HERE, '..', 'agents', 'appian-inventory', 'schema', 'field-basis.json')
SKIP_TOP = {'schemaVersion', 'summary', 'sourceRun', 'qualityGate'}
PREFIX_REGISTER = {'OBJ': 'objects', 'BR': 'businessRules', 'TB': 'testBasis', 'EP': 'executionPatterns', 'SM': 'stateModels', 'TR': 'stateModels', 'EI': 'externalInterfaces',
                   'CP': 'couplings', 'IF': 'interfaceFlows', 'CAP': 'capabilities', 'PER': 'personas', 'UJ': 'journeys', 'Q': 'candidateIssues', 'LD': 'candidateIssues',
                   'R': 'candidateRisks', 'EN': 'entryPoints'}


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def sha(o):
    return hashlib.sha256(canon(o).encode('utf-8')).hexdigest()


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def save(obj, path):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, indent=1, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def derived_keys():
    """register -> record-level keys the field-basis map declares Derived (top-level keys of the record only)"""
    out = {}
    try:
        fields = load(FIELD_BASIS)['fields']
    except (OSError, ValueError, KeyError):
        return out
    for path, basis in fields.items():
        m = re.match(r'^([A-Za-z]+)\[\]\.([A-Za-z]+)$', path)
        if m and basis == 'Derived':
            out.setdefault(m.group(1), set()).add(m.group(2))
    return out


def record_key(reg, rec):
    if isinstance(rec, dict):
        if rec.get('id'):
            return str(rec['id'])
        if reg == 'dependencies' and 'from' in rec:
            return '%s|%s|%s' % (rec.get('from'), rec.get('to'), rec.get('kind'))
    return None


def hashes(inv):
    """{key: hash} where key is '<register>/<record key>'"""
    dk = derived_keys()
    out = {}
    for reg, val in inv.items():
        if reg in SKIP_TOP:
            continue
        if isinstance(val, list):
            skip = dk.get(reg, set())
            for rec in val:
                body = {k: v for k, v in rec.items() if k not in skip} if isinstance(rec, dict) else rec
                key = record_key(reg, rec) or ('~' + sha(body)[:8])
                out['%s/%s' % (reg, key)] = sha(body)
        elif isinstance(val, dict):
            out['%s/_' % reg] = sha(val)
    return out


def register_of(rid):
    m = re.match(r'^([A-Z]+)-', str(rid))
    return PREFIX_REGISTER.get(m.group(1)) if m else None


def cmd_plan(a):
    findings = load(a.findings)
    inv = load(a.inventory)
    have = set()
    for reg, val in inv.items():
        if isinstance(val, list):
            for rec in val:
                k = record_key(reg, rec)
                if k:
                    have.add(k)
    entries, rejected, skipped = [], [], []
    for f in findings.get('findings', []):
        if f.get('routeTo') not in ('inventory', 'both'):
            continue
        tg = [t for t in (f.get('targets') or []) if t]
        if not tg:
            rejected.append({'findingId': f.get('id'), 'reason': 'no target id: returned to its author'})
            continue
        for t in tg:
            reg = register_of(t)
            if reg is None:
                skipped.append({'findingId': f.get('id'), 'target': t, 'reason': 'not an inventory id'})
                continue
            entries.append({'findingId': f.get('id'), 'register': reg, 'recordId': t, 'exists': t in have, 'field': '', 'old': None, 'new': None,
                            'action': 'modify', 'reason': f.get('action', ''), 'status': 'planned'})
    plan = {'schemaVersion': '1.0', 'application': findings.get('application') or (inv.get('sourceRun') or {}).get('appCode', ''), 'runId': findings.get('runId', ''),
            'createdAt': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'entries': entries, 'rejected': rejected, 'skipped': skipped}
    save(plan, a.out)
    print('changePlan skeleton: %d entries, %d rejected, %d skipped -> %s' % (len(entries), len(rejected), len(skipped), a.out))
    print('Fill field, old, new (and action) for every entry before changing anything; entries with exists=false need a decision.')
    return 0


def cmd_baseline(a):
    h = hashes(load(a.inventory))
    save({'schemaVersion': '1.0', 'createdAt': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'inventory': os.path.abspath(a.inventory),
          'records': len(h), 'hashes': h}, a.out)
    print('baseline: %d record hashes -> %s' % (len(h), a.out))
    return 0


def cmd_apply_check(a):
    base = load(a.baseline).get('hashes', {})
    inv = load(a.inventory)
    cur = hashes(inv)
    plan = load(a.plan)
    entries = plan.get('entries', [])
    planned = {str(e.get('recordId')) for e in entries if e.get('recordId')}
    add_regs = {e.get('register') for e in entries if e.get('action') == 'add'}
    added = sorted(k for k in cur if k not in base)
    removed = sorted(k for k in base if k not in cur)
    modified = sorted(k for k in cur if k in base and cur[k] != base[k])

    def rid(k):
        reg, _, key = k.partition('/')
        return key if not key.startswith('~') else '%s:%s' % (reg, key[1:])
    violations, warnings = [], []
    for k in modified + removed:
        reg, _, key = k.partition('/')
        if key not in planned:
            violations.append('%s %s is %s but no plan entry names it' % (reg, key, 'modified' if k in modified else 'removed'))
    for k in added:
        reg, _, key = k.partition('/')
        if key not in planned and reg not in add_regs:
            violations.append('%s %s was added but the plan has no add entry for %s' % (reg, key, reg))
    changed_ids = {k.partition('/')[2] for k in added + removed + modified}
    for e in entries:
        if e.get('recordId') and e.get('action', 'modify') in ('modify', 'remove') and str(e['recordId']) not in changed_ids:
            warnings.append('planned %s %s did not change' % (e.get('action', 'modify'), e['recordId']))
    cs = {'schemaVersion': '1.0', 'application': a.application or plan.get('application', ''), 'fromRun': a.from_run or plan.get('runId', ''), 'toRun': a.to_run or '',
          'added': [rid(k) for k in added], 'modified': [rid(k) for k in modified], 'removed': [rid(k) for k in removed], 'groupsChanged': []}
    save(cs, a.out)
    rep = {'schemaVersion': '1.0', 'violations': violations, 'warnings': warnings,
           'counts': {'added': len(added), 'modified': len(modified), 'removed': len(removed), 'recordsChecked': len(cur)}}
    save(rep, os.path.join(os.path.dirname(os.path.abspath(a.out)), 'change-check-report.json'))
    print('changeset: +%d ~%d -%d | checked %d records | violations %d, warnings %d -> %s' % (len(added), len(modified), len(removed), len(cur), len(violations), len(warnings), a.out))
    for v in violations[:20]:
        print('  VIOLATION', v)
    for w in warnings[:10]:
        print('  warning', w)
    return 1 if violations else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, prog='inv_change.py')
    sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('plan')
    p.add_argument('--findings', required=True), p.add_argument('--inventory', required=True), p.add_argument('--out', required=True)
    p.set_defaults(fn=cmd_plan)
    p = sp.add_parser('baseline')
    p.add_argument('--inventory', required=True), p.add_argument('--out', required=True)
    p.set_defaults(fn=cmd_baseline)
    p = sp.add_parser('apply-check')
    p.add_argument('--baseline', required=True), p.add_argument('--inventory', required=True), p.add_argument('--plan', required=True), p.add_argument('--out', required=True)
    p.add_argument('--from-run', default=''), p.add_argument('--to-run', default=''), p.add_argument('--application', default='')
    p.set_defaults(fn=cmd_apply_check)
    a = ap.parse_args(argv)
    try:
        return a.fn(a)
    except (OSError, ValueError) as e:
        print('ERROR:', e)
        return 2


if __name__ == '__main__':
    sys.exit(main())
