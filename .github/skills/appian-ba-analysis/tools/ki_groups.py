#!/usr/bin/env python3
"""Known Issue groups: lifecycle and mechanical checks (agents/shared/known-issue-handling.md section 8, docs/V3-CONTRACT.md 2.2).

Usage
  python -I ki_groups.py check --registry known-issues.json
  python -I ki_groups.py add --registry F --type SIM|BLK|CAU|LNK --members KI-001,KI-002[,...] --reasoning "..." --confirmed-by NAME
        members of a BLK group carry roles:  KI-001:blocker,KI-002:blocked   (CAU: cause / effect)
  python -I ki_groups.py add-member --registry F --code GR-BLK-001 --member KI-005[:role] --confirmed-by NAME
  python -I ki_groups.py close --registry F --code GR-SIM-001 --reason "..."
  python -I ki_groups.py effective-blockers --registry F [--out effective-blockers.json]

Groups link issues; nothing is merged. Codes GR-SIM-001, GR-BLK-001, GR-CAU-001, GR-LNK-001 (counter per type, never reused). The type of
a group is fixed at creation: to change it, add a new group and close the old one. add, add-member and close take registry/run.lock and write atomically.
Lock: started inside a run (--run-id or env BA_RUN_ID = the id printed by `ba_state.py init`) they re-enter that run's lock and leave it held;
a lock held by another run is refused.

Mechanical checks (run by `check`, by `add` before writing): at least 2 members; every member code exists; no cycle in the BLK graph or the
CAU graph; reasoning present; a role on every member of a directed group and at least one member of each role; no issue in more than one
active SIM group; no Closed issue that is blocked by an open issue.
Effective blocker (derived, never stored): an issue is held while its own blocker flag is Yes and it is not Closed, or while any issue that
blocks it (directly or along a chain) is not Closed.
Exit: 0 ok, 1 check failed or refused, 2 usage. Standard library only.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ba_common as bc  # noqa: E402
import ki_similarity as ks  # noqa: E402

DIRECTED = {'BLK': ('blocker', 'blocked'), 'CAU': ('cause', 'effect')}
TYPES = ('SIM', 'BLK', 'CAU', 'LNK')


def active_groups(reg):
    return [g for g in reg.get('groups', []) if g.get('state', 'active') == 'active']


def issue_index(reg):
    return {k['code']: k for k in reg.get('knownIssues', [])}


def groups_by_issue(reg):
    """{issue code: [group codes]} (active groups only)."""
    m = {}
    for g in active_groups(reg):
        for mem in g.get('members', []):
            m.setdefault(mem['issue'], []).append(g['code'])
    return {k: sorted(v) for k, v in m.items()}


def edges(reg, gtype):
    """Directed edges (from, to) of the active groups of a type: blocker -> blocked, cause -> effect."""
    first, second = DIRECTED[gtype]
    out = []
    for g in active_groups(reg):
        if g.get('type') != gtype:
            continue
        a = [m['issue'] for m in g.get('members', []) if m.get('role') == first]
        b = [m['issue'] for m in g.get('members', []) if m.get('role') == second]
        out += [(x, y) for x in a for y in b]
    return out


def find_cycle(edge_list):
    graph = {}
    for a, b in edge_list:
        graph.setdefault(a, []).append(b)
    state = {}

    def dfs(n, path):
        state[n] = 1
        for m in graph.get(n, []):
            if state.get(m) == 1:
                return path + [n, m]
            if state.get(m) is None:
                r = dfs(m, path + [n])
                if r:
                    return r
        state[n] = 2
        return None

    for n in sorted(graph):
        if state.get(n) is None:
            r = dfs(n, [])
            if r:
                i = r.index(r[-1])
                return r[i:]
    return None


def check_group_shape(g, issues):
    errs = []
    code = g.get('code', '?')
    members = g.get('members', [])
    if not re.fullmatch(r'GR-(SIM|BLK|CAU|LNK)-[0-9]{3,}', str(code)) or g.get('type') != str(code).split('-')[1]:
        errs.append('%s: code does not match the group type %r' % (code, g.get('type')))
    if len(members) < 2:
        errs.append('%s: fewer than 2 members' % code)
    if len({m.get('issue') for m in members}) != len(members):
        errs.append('%s: an issue appears twice in the group' % code)
    for m in members:
        if m.get('issue') not in issues:
            errs.append('%s: member %s does not exist' % (code, m.get('issue')))
    if not str(g.get('reasoning', '')).strip():
        errs.append('%s: reasoning is empty' % code)
    if g.get('type') in DIRECTED:
        roles = DIRECTED[g['type']]
        for m in members:
            if m.get('role') not in roles:
                errs.append('%s: member %s has role %r (expected %s)' % (code, m.get('issue'), m.get('role'), ' or '.join(roles)))
        for r in roles:
            if not any(m.get('role') == r for m in members):
                errs.append('%s: no member with role %s' % (code, r))
    else:
        if any(m.get('role') for m in members):
            errs.append('%s: %s groups carry no roles' % (code, g.get('type')))
    return errs


def run_checks(reg):
    issues = issue_index(reg)
    errs = []
    codes = [g.get('code') for g in reg.get('groups', [])]
    for c in sorted({c for c in codes if codes.count(c) > 1}):
        errs.append('%s: group code used twice' % c)
    for g in active_groups(reg):
        errs += check_group_shape(g, issues)
    sim = {}
    for g in active_groups(reg):
        if g.get('type') == 'SIM':
            for m in g.get('members', []):
                sim.setdefault(m['issue'], []).append(g['code'])
    for i, gs in sorted(sim.items()):
        if len(gs) > 1:
            errs.append('%s: in more than one active SIM group (%s); close all but one and add one SIM group with all the members' % (i, ', '.join(gs)))
    for t in DIRECTED:
        cyc = find_cycle(edges(reg, t))
        if cyc:
            errs.append('cycle in the %s graph: %s' % (t, ' -> '.join(cyc)))
    for a, b in edges(reg, 'BLK'):
        if a in issues and b in issues and issues[b].get('status') == 'Closed' and issues[a].get('status') != 'Closed':
            errs.append('%s is Closed but is blocked by %s, which is not Closed' % (b, a))
    # counters must be ahead of every code
    for g in reg.get('groups', []):
        key = 'GR-' + str(g.get('type'))
        if bc.id_number(g.get('code', '')) > int(reg.get('counters', {}).get(key, 0)):
            errs.append('%s: counter %s is behind the code' % (g.get('code'), key))
    return errs


def effective_blockers(reg):
    issues = issue_index(reg)
    blocked_by = {}
    for a, b in edges(reg, 'BLK'):
        blocked_by.setdefault(b, set()).add(a)

    def ancestors(n, seen):
        out = set()
        for p in blocked_by.get(n, ()):
            if p in seen:
                continue
            out.add(p)
            out |= ancestors(p, seen | {p})
        return out

    res = {}
    for code, k in sorted(issues.items(), key=lambda kv: bc.id_number(kv[0])):
        own = bool(k.get('blocker')) and k.get('status') != 'Closed'
        held_by = sorted(a for a in ancestors(code, {code}) if issues.get(a, {}).get('status') != 'Closed')
        res[code] = {'own': own, 'heldBy': held_by, 'effective': own or bool(held_by)}
    return res


def parse_members(spec, gtype):
    members = []
    for part in [p.strip() for p in spec.split(',') if p.strip()]:
        if ':' in part:
            code, role = part.split(':', 1)
            members.append({'issue': code.strip(), 'role': role.strip()})
        else:
            members.append({'issue': part})
    return members


def lock_path(registry):
    return os.path.join(os.path.dirname(os.path.abspath(registry)), 'run.lock')


def cmd_check(a):
    reg = bc.read_json(a.registry) or bc.die('registry not found: %s' % a.registry, 2)
    errs = run_checks(reg)
    for e in errs:
        print('FAIL ' + e)
    print('%d active groups, %d findings' % (len(active_groups(reg)), len(errs)))
    return 1 if errs else 0


def cmd_add(a):
    gtype = a.type.upper()
    if gtype not in TYPES:
        bc.die('type must be one of %s' % ', '.join(TYPES), 2)
    run_id, _inh = bc.resolve_run_id(a.run_id, 'ki-groups')
    try:
        ctx = bc.shared_lock(lock_path(a.registry), run_id)
        ctx.__enter__()
    except RuntimeError as e:
        bc.die('REFUSED: %s' % e, 1)
    try:
        reg = bc.read_json(a.registry) or bc.die('registry not found: %s' % a.registry, 2)
        issues = issue_index(reg)
        members = parse_members(a.members, gtype)
        n = int(reg['counters'].get('GR-' + gtype, 0)) + 1
        g = {'code': 'GR-%s-%03d' % (gtype, n), 'type': gtype, 'reasoning': (a.reasoning or '').strip(), 'members': members,
             'confirmedBy': a.confirmed_by or '', 'date': bc.now_iso()[:10], 'state': 'active'}
        errs = check_group_shape(g, issues)
        if gtype == 'SIM':
            have = groups_by_issue({'groups': [x for x in reg['groups'] if x.get('type') == 'SIM']})
            for m in members:
                if m['issue'] in have:
                    errs.append('%s is already in the active SIM group %s; close that group and add one new SIM group with all the members, or use add-member' % (m['issue'], have[m['issue']][0]))
            if not errs:
                toks = [ks.normalize(issues[m['issue']].get('description', '')) for m in members]
                low = min(ks.pair_similarity(x, y) for i, x in enumerate(toks) for y in toks[i + 1:])
                g['lowestSimilarity'] = low
        if not a.confirmed_by:
            errs.append('--confirmed-by is required (the coordinator or BA confirms every group)')
        if not errs and gtype in DIRECTED:
            trial = dict(reg, groups=reg['groups'] + [g])
            cyc = find_cycle(edges(trial, gtype))
            if cyc:
                errs.append('would create a cycle: %s' % ' -> '.join(cyc))
            if gtype == 'BLK':
                for x, y in edges(trial, 'BLK'):
                    if issues[y].get('status') == 'Closed' and issues[x].get('status') != 'Closed':
                        errs.append('%s is Closed but would be blocked by %s, which is not Closed' % (y, x))
        if errs:
            for e in errs:
                print('REFUSED ' + e)
            return 1
        reg['counters']['GR-' + gtype] = n
        reg['groups'].append(g)
        reg.setdefault('decisions', []).append({'ts': bc.now_iso(), 'what': 'group %s confirmed by %s (%d members)' % (g['code'], g['confirmedBy'], len(members)),
                                                'why': g['reasoning']})
        reg['generatedAt'] = bc.now_iso()
        bc.write_json_atomic(a.registry, reg)
        print('added %s (%s)' % (g['code'], ', '.join('%s%s' % (m['issue'], (':' + m['role']) if m.get('role') else '') for m in members)))
        return 0
    finally:
        ctx.__exit__(None, None, None)


def cmd_add_member(a):
    run_id, _inh = bc.resolve_run_id(a.run_id, 'ki-groups')
    try:
        ctx = bc.shared_lock(lock_path(a.registry), run_id)
        ctx.__enter__()
    except RuntimeError as e:
        bc.die('REFUSED: %s' % e, 1)
    try:
        reg = bc.read_json(a.registry) or bc.die('registry not found: %s' % a.registry, 2)
        g = next((x for x in reg['groups'] if x['code'] == a.code), None)
        if g is None:
            print('REFUSED unknown group %s' % a.code)
            return 1
        if g.get('state', 'active') != 'active':
            print('REFUSED %s is closed; add a new group instead' % a.code)
            return 1
        if not a.confirmed_by:
            print('REFUSED --confirmed-by is required (the coordinator or BA confirms every change of a group)')
            return 1
        issues = issue_index(reg)
        new = parse_members(a.member, g['type'])
        if len(new) != 1:
            print('REFUSED give exactly one member (KI-xxx or KI-xxx:role)')
            return 1
        m = new[0]
        if any(x['issue'] == m['issue'] for x in g['members']):
            print('REFUSED %s is already a member of %s' % (m['issue'], g['code']))
            return 1
        trial = dict(g, members=g['members'] + [m])
        errs = check_group_shape(trial, issues)
        if g['type'] == 'SIM':
            have = groups_by_issue({'groups': [x for x in reg['groups'] if x.get('type') == 'SIM']})
            if m['issue'] in have:
                errs.append('%s is already in the active SIM group %s; close that group and add one new SIM group with all the members' % (m['issue'], have[m['issue']][0]))
            if not errs:
                toks = [ks.normalize(issues[x['issue']].get('description', '')) for x in trial['members']]
                trial['lowestSimilarity'] = min(ks.pair_similarity(x, y) for i, x in enumerate(toks) for y in toks[i + 1:])
        if not errs and g['type'] in DIRECTED:
            t = dict(reg, groups=[trial if x['code'] == g['code'] else x for x in reg['groups']])
            cyc = find_cycle(edges(t, g['type']))
            if cyc:
                errs.append('would create a cycle: %s' % ' -> '.join(cyc))
            if g['type'] == 'BLK':
                for x, y in edges(t, 'BLK'):
                    if issues[y].get('status') == 'Closed' and issues[x].get('status') != 'Closed':
                        errs.append('%s is Closed but would be blocked by %s, which is not Closed' % (y, x))
        if errs:
            for e in errs:
                print('REFUSED ' + e)
            return 1
        g['members'] = trial['members']
        if 'lowestSimilarity' in trial:
            g['lowestSimilarity'] = trial['lowestSimilarity']
        reg.setdefault('decisions', []).append({'ts': bc.now_iso(), 'what': 'group %s: member %s added by %s' % (g['code'], m['issue'], a.confirmed_by),
                                                'why': a.reason or g.get('reasoning', '')})
        reg['generatedAt'] = bc.now_iso()
        bc.write_json_atomic(a.registry, reg)
        print('added %s%s to %s (%d members)' % (m['issue'], (':' + m['role']) if m.get('role') else '', g['code'], len(g['members'])))
        return 0
    finally:
        ctx.__exit__(None, None, None)


def cmd_close(a):
    run_id, _inh = bc.resolve_run_id(a.run_id, 'ki-groups')
    try:
        ctx = bc.shared_lock(lock_path(a.registry), run_id)
        ctx.__enter__()
    except RuntimeError as e:
        bc.die('REFUSED: %s' % e, 1)
    try:
        reg = bc.read_json(a.registry) or bc.die('registry not found: %s' % a.registry, 2)
        g = next((x for x in reg['groups'] if x['code'] == a.code), None)
        if g is None:
            print('REFUSED unknown group %s' % a.code)
            return 1
        if g.get('state') == 'closed':
            print('%s is already closed' % a.code)
            return 0
        if not (a.reason or '').strip():
            print('REFUSED a reason is required')
            return 1
        g['state'] = 'closed'
        g['reasoning'] = '%s [closed %s: %s]' % (g.get('reasoning', ''), bc.now_iso()[:10], a.reason.strip())
        reg.setdefault('decisions', []).append({'ts': bc.now_iso(), 'what': 'group %s closed' % a.code, 'why': a.reason})
        reg['generatedAt'] = bc.now_iso()
        bc.write_json_atomic(a.registry, reg)
        print('closed %s (code stays reserved)' % a.code)
        return 0
    finally:
        ctx.__exit__(None, None, None)


def cmd_effective(a):
    reg = bc.read_json(a.registry) or bc.die('registry not found: %s' % a.registry, 2)
    res = effective_blockers(reg)
    if a.out:
        bc.write_json_atomic(a.out, {'generatedAt': bc.now_iso(), 'issues': res})
    held = {k: v for k, v in res.items() if v['effective']}
    for k, v in held.items():
        print('%s effective blocker (own=%s, held by %s)' % (k, v['own'], ', '.join(v['heldBy']) or '-'))
    print('%d of %d issues are effective blockers' % (len(held), len(res)))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd')
    p = sub.add_parser('check'); p.add_argument('--registry', required=True); p.set_defaults(fn=cmd_check)
    p = sub.add_parser('add'); p.add_argument('--registry', required=True); p.add_argument('--type', required=True)
    p.add_argument('--members', required=True); p.add_argument('--reasoning', required=True); p.add_argument('--confirmed-by')
    p.add_argument('--run-id'); p.set_defaults(fn=cmd_add)
    p = sub.add_parser('add-member'); p.add_argument('--registry', required=True); p.add_argument('--code', required=True)
    p.add_argument('--member', required=True, help='KI-xxx, or KI-xxx:role for BLK and CAU groups'); p.add_argument('--confirmed-by')
    p.add_argument('--reason'); p.add_argument('--run-id'); p.set_defaults(fn=cmd_add_member)
    p = sub.add_parser('close'); p.add_argument('--registry', required=True); p.add_argument('--code', required=True)
    p.add_argument('--reason', required=True); p.add_argument('--run-id'); p.set_defaults(fn=cmd_close)
    p = sub.add_parser('effective-blockers'); p.add_argument('--registry', required=True); p.add_argument('--out')
    p.set_defaults(fn=cmd_effective)
    a = ap.parse_args(argv)
    if not getattr(a, 'fn', None):
        ap.print_help()
        return 2
    return a.fn(a)


if __name__ == '__main__':
    sys.exit(main())
