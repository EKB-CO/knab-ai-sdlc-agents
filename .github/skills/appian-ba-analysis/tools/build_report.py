"""Generates inventory-report.md from inventory.json (schema 3.0). Every sentence comes from inventory fields; no application is named here. Optional tool.

Usage: python -I build_report.py <inventory.json> <out.md> [--hints <target-hints.json>] [--gate <quality-gate.json>]
  --hints  optional overlay with hints about a target technology. Without it the report contains no target-technology wording at all.
  --gate   work/quality-gate.json (default: ../work/quality-gate.json or work/quality-gate.json next to the inventory)

3.0: the report holds no assessment (no complexity, disposition, drivers, risk rating, impact or priority), no PII flags and no scope decisions: the agents run
without an assessment until the method is reviewed (docs/assessment-methodology-for-review.md). Candidate issues and candidate risks carry temporary ids; the
final KI-, GR- and RK- codes exist only in the registry.
"""
import sys, os, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # works under -I as well
from inv_subtypes import parts_summary
from inv_common import is_out_of_package

ARGS = sys.argv[1:]
if len(ARGS) < 2:
    print(__doc__)
    sys.exit(2)
INV = json.load(open(ARGS[0], encoding='utf-8'))
OUT = ARGS[1]
HINTS = json.load(open(ARGS[ARGS.index('--hints') + 1], encoding='utf-8')) if '--hints' in ARGS else None
_inv_dir = os.path.dirname(os.path.abspath(ARGS[0]))
GATE_PATH = ARGS[ARGS.index('--gate') + 1] if '--gate' in ARGS else next((p for p in (os.path.join(_inv_dir, '..', 'work', 'quality-gate.json'), os.path.join(_inv_dir, 'work', 'quality-gate.json')) if os.path.exists(p)), None)
GATE = json.load(open(GATE_PATH, encoding='utf-8')) if GATE_PATH else None
OBJ = {o['id']: o for o in INV['objects']}
S = INV.get('summary', {})
L = []


def w(s=''):
    L.append(s)


def esc(x):
    return str(x if x is not None else '').replace('|', '\\|').replace('\n', ' ')


def table(headers, rows):
    w('| ' + ' | '.join(headers) + ' |')
    w('|' + '|'.join(['---'] * len(headers)) + '|')
    for r in rows:
        w('| ' + ' | '.join(esc(c) for c in r) + ' |')
    w()


def names(ids, limit=6):
    ns = [OBJ[i]['name'] for i in ids if i in OBJ]
    s = ', '.join(ns[:limit])
    return s + (' (+%d)' % (len(ns) - limit) if len(ns) > limit else '')


def comp_names(comps, limit=4):
    return names([c['objectId'] for c in comps if isinstance(c, dict)], limit)


run = INV['sourceRun']
origins = collections.Counter((o.get('source') or {}).get('origin') or ('out-of-package' if is_out_of_package(o) else 'export') for o in INV['objects'])
CI = INV.get('candidateIssues', [])
oq = [c for c in CI if str(c['id']).startswith('Q-')]
dc = [c for c in CI if str(c['id']).startswith('LD-')]
w('# Inventory report: %s (%s)' % (run['application'], run.get('appCode', '')))
w()
w('Generated from `inventory.json` (single source of truth, schema %s). Appian %s, exported %s. Run date %s. Objects by origin: %s.' % (
    INV.get('schemaVersion', '?'), run.get('appianVersion', 'unknown'), run.get('exportDate', 'unknown'), run.get('agentRunDate', 'unknown'), ', '.join('%s %d' % (k, v) for k, v in sorted(origins.items()))))
w()
w('The inventory documents the application **as it is**. It holds no assessment (assessment logic is on hold until human review) and no PII classification. Run limitations: %s' % (' | '.join(run.get('limitations') or []) or 'none recorded.'))
w()

# ------------------------------------------------------------------ 1
w('## 1. Summary')
w()
if run.get('applicationDescription'):
    w('**%s.** %s' % (run['application'], run['applicationDescription'].strip()))
    w()
if INV.get('personas'):
    w('- **Users:** %s.' % '; '.join('%s (%s)%s' % (p['name'], ', '.join(p.get('groups') or []) or 'no group', ' - ' + p['remark'] if p.get('remark') else '') for p in INV['personas']))
if INV.get('capabilities'):
    w('- **Capabilities (%d):** %s.' % (len(INV['capabilities']), '; '.join('%s %s' % (c['id'], c['name']) for c in INV['capabilities'])))
cnt_all = collections.Counter(o['type'] for o in INV['objects'])
exp_cnt = collections.Counter(o['type'] for o in INV['objects'] if not is_out_of_package(o))
oop_cnt = collections.Counter(o['type'] for o in INV['objects'] if is_out_of_package(o))
w('- **Size:** %d exported objects (%s) plus %d out-of-package items (%s). %d business rules, %d state machines, %d candidate issues (%d Open Questions, %d Defect Candidates, %d blockers), %d candidate risks.' % (
    S.get('objectsExported', len(INV['objects'])), ', '.join('%d %s' % (n, t) for t, n in exp_cnt.most_common()), S.get('objectsTotal', len(INV['objects'])) - S.get('objectsExported', len(INV['objects'])),
    ', '.join('%d %s' % (n, t) for t, n in oop_cnt.most_common()) or 'none', len(INV.get('businessRules', [])), len(INV.get('stateModels', [])), len(CI), len(oq), len(dc),
    sum(1 for c in CI if c.get('blocker')), len(INV.get('candidateRisks', []))))
if INV.get('externalInterfaces'):
    w('- **Systems outside Appian:** %s.' % '; '.join('%s (%s, %s)' % (e['counterpart'], e['direction'], e.get('locality', '')) for e in INV['externalInterfaces']))
w()
w('The migration reproduces today\'s behavior as-is. Candidate issues are not decisions: Open Questions ask for information, Defect Candidates are suspected defects that stay reproduced as the source behaves until the client approves them (the registry turns approved ones into Legacy Defects).')
w()

# ------------------------------------------------------------------ 2
w('## 2. Scope and counts')
w()
table(['Type', 'Exported', 'Out-of-package', 'Total'], [[t, exp_cnt[t], oop_cnt[t], cnt_all[t]] for t in sorted(cnt_all)] + [['**Total**', len(INV['objects']) - sum(oop_cnt.values()), sum(oop_cnt.values()), len(INV['objects'])]])
base = INV.get('baseline', {})
if base.get('reconciliation'):
    w('**Reconciliation**')
    w()
    for r in base['reconciliation']:
        w('- %s -> *%s*' % (r['issue'], r['resolution']))
    w()
table(['Status', 'Objects'], [[k, v] for k, v in (S.get('status') or collections.Counter(o['status'] for o in INV['objects'])).items()])
w('**Blockers and external team dependencies**')
w()
for q in [q for q in CI if q.get('blocker')]:
    w('- %s (%s): %s' % (q['id'], q['owner'], q['description']))
for e in INV.get('externalInterfaces', []):
    if not e.get('consumerKnown'):
        w('- Owner of "%s": the other side of this %s interface is outside the package (%s).' % (e['counterpart'], e['direction'], e['id']))
w()

# ------------------------------------------------------------------ 3
w('## 3. Personas, capabilities and user journeys')
w()
if INV.get('personas'):
    table(['ID', 'Persona', 'Groups', 'Responsibilities', 'Remark'], [[p['id'], p['name'], ', '.join(p.get('groups') or []), p.get('responsibilities', ''), p.get('remark', '')] for p in INV['personas']])
if INV.get('capabilities'):
    table(['ID', 'Capability', 'Description', 'Objects'], [[c['id'], c['name'], c.get('description', ''), len(c.get('objectIds', []))] for c in INV['capabilities']])
for j in INV.get('journeys', []):
    w('### %s %s (actor: %s, basis: %s)' % (j['id'], j['name'], j.get('actor', ''), j.get('basis', '')))
    w()
    w('Trigger: %s' % j.get('trigger', ''))
    w()
    table(['Step', 'Actor', 'Action', 'Objects', 'Outcome'], [[s['n'], s.get('actor', ''), s.get('action', ''), names(s.get('objectIds', []), 3), s.get('outcome', '')] for s in j['steps']])

# ------------------------------------------------------------------ 4
w('## 4. Business rules, state machines, candidate issues, execution patterns')
w()
w('### 4a. Business rules')
w()
table(['ID', 'Type', 'Statement', 'Values', 'Objects', 'Location', 'Evidence'], [[b['id'], b['type'], b['statement'], b.get('values', ''), names(b['objectIds'], 3), b.get('location', ''), b.get('evidence', '')] for b in INV.get('businessRules', [])])
w('### 4b. State machines')
w()
for sm in INV.get('stateModels', []):
    w('#### %s %s (%s, basis: %s)' % (sm['id'], sm['name'], sm.get('kind', ''), sm.get('basis', '')))
    w()
    w('%s Entity: %s.' % (sm.get('purpose', ''), sm.get('entity', '')))
    w()
    w('**Storage:** ' + '; '.join('%s [%s]' % (s['location'], OBJ[s['objectId']]['name'] if s.get('objectId') in OBJ else s.get('objectId', '')) for s in sm.get('storage', [])))
    w()
    if sm.get('mermaid'):
        w('```mermaid')
        w(sm['mermaid'])
        w('```')
        w()
    table(['ID', 'From', 'To', 'Trigger', 'Guard', 'Actor', 'Location', 'Rules', 'Test case in source'], [[t['id'], t['from'], t['to'], t['trigger'], t.get('guard', ''), t.get('actor', ''), t.get('location', ''), ', '.join(t.get('ruleIds', [])), 'yes' if t.get('testCovered') else 'no'] for t in sm.get('transitions', [])])
    if sm.get('problems'):
        w('Problems: ' + '; '.join('%s (%s): %s' % (p['type'], p['issueId'], p.get('description', '')) for p in sm['problems']))
        w()
w('### 4c. Candidate issues')
w()
w('Temporary ids (Q- Open Question, LD- Defect Candidate). The registry import allocates the final KI- codes (`inventory/issue-map.json` shows the mapping after the import).')
w()
table(['ID', 'Type', 'Source', 'Owner', 'Blocker', 'Description', 'Evidence', 'Objects', 'Category'], [[c['id'], c['type'], c['source'], c['owner'], 'YES' if c.get('blocker') else 'no', c['description'], c['evidence'], comp_names(c['components']), c.get('category', '')] for c in CI])
if INV.get('candidateRisks'):
    w('### 4d. Candidate risks (observations; no rating, no mitigation)')
    w()
    table(['ID', 'Description', 'Evidence', 'Objects', 'Related issues', 'Basis'], [[r['id'], r['description'], r['evidence'], comp_names(r['components']), ', '.join(r.get('relatedIssues', [])), r.get('basis', '')] for r in INV['candidateRisks']])
if INV.get('executionPatterns'):
    w('### 4e. Execution patterns (loops, timers, schedules, retries, alerts, notifications, archiving, SLAs, exports, audit)')
    w()
    table(['ID', 'Kind', 'Where', 'Driver', 'Bound', 'Side effects', 'Termination', 'Explanation', 'Evidence'], [[e['id'], e['kind'], e['where'], e['driver'], e.get('bound', ''), e.get('sideEffects', ''), e.get('termination', ''), e.get('explanation', ''), e.get('evidence', '')] for e in INV['executionPatterns']])

# ------------------------------------------------------------------ 5
w('## 5. Data model and integrations')
w()
for d in INV.get('dataModel', []):
    w('- **%s** -> entity %s, table %s, record type %s: %d fields.%s' % (d['cdt'], d.get('entity', ''), d.get('table', ''), d.get('recordType', ''), len(d.get('fields', [])), (' Issues: ' + '; '.join(d['issues'])) if d.get('issues') else ''))
w()
if INV.get('externalInterfaces'):
    table(['ID', 'Locality', 'Direction', 'Counterpart', 'Protocol', 'Auth', 'Objects', 'Trigger', 'Error handling', 'Env-specific'], [[e['id'], e.get('locality', ''), e['direction'], e['counterpart'], e.get('protocol', ''), e.get('auth', ''), names(e.get('objectIds', []), 3), e.get('trigger', ''), e.get('errorHandling', ''), 'yes' if e.get('envSpecific') else 'no'] for e in INV['externalInterfaces']])
if INV.get('plugins'):
    table(['Plugin', 'Version', 'Used by'], [['%s (%s)' % (p['name'], p['id']), p.get('version', ''), names(p.get('usedBy', []), 4)] for p in INV['plugins']])

# ------------------------------------------------------------------ 6
w('## 6. Structure: interface flow, couplings, subtypes and counts')
w()
if INV.get('couplings'):
    table(['ID', 'Medium', 'Name', 'Writers', 'Readers'], [[c['id'], c['medium'], c['name'], '; '.join(c['writers'][:4]) or '-', '; '.join(c['readers'][:4]) or '-'] for c in INV['couplings']])
if any(o.get('counts') for o in INV['objects']):
    w('Counts are derived by `tools/inv_subtypes.py` (what each object holds inside). A subtype deduced from a name carries `basis.subtype = interpreted`.')
    w()
    for typ in ('site', 'recordType', 'processModel'):
        rows = [[o['id'], o['name'], o.get('subtype', ''), parts_summary(o)] for o in INV['objects'] if o['type'] == typ]
        if rows:
            w('### ' + typ)
            w()
            table(['ID', 'Name', 'Subtype', 'Counts'], rows)

# ------------------------------------------------------------------ 7
w('## 7. Security, configuration and test basis')
w()
if INV.get('securityMatrix'):
    table(['Persona', 'Action', 'Allowed', 'Enforced by', 'Basis'], [[s['persona'], s['action'], 'yes' if s['allowed'] else 'no', names(s.get('enforcedBy', []), 3), s.get('basis', '')] for s in INV['securityMatrix']])
if INV.get('configuration'):
    table(['Key', 'Object', 'Value (masked)', 'Per environment'], [[c['key'], OBJ[c['objectId']]['name'] if c['objectId'] in OBJ else c['objectId'], c['valueOrMasked'], 'yes' if c.get('perEnvironment') else 'no'] for c in INV['configuration']])
if INV.get('testBasis'):
    w('The test basis is the single place for tests: `covers` names the record, `expectedLegacy` is copied from it. %d entries (%d with an input written by the analysis, %d templated).' % (
        len(INV['testBasis']), sum(1 for t in INV['testBasis'] if t.get('basis') == 'interpreted'), sum(1 for t in INV['testBasis'] if t.get('basis') == 'derived')))
    w()
    table(['ID', 'Covers', 'Precondition', 'Input', 'Expected (legacy)', 'Observe', 'Basis'], [[t['id'], ', '.join(t['covers']), t.get('precondition', ''), t.get('input', ''), t.get('expectedLegacy', ''), t.get('observe', ''), t.get('basis', '')] for t in INV['testBasis']])

# ------------------------------------------------------------------ 8
w('## 8. Open items by owner')
w()
for owner in ('BusinessOwner', 'Architect', 'AppianSME', 'Security', 'Ops', 'BA'):
    qs = [q for q in CI if owner in [x.strip() for x in str(q['owner']).split(',')]]
    if not qs:
        continue
    w('### %s (%d)' % (owner, len(qs)))
    w()
    table(['ID', 'Type', 'Blocker', 'Description', 'Objects'], [[q['id'], q['type'], 'YES' if q.get('blocker') else 'no', q['description'], comp_names(q['components'], 3)] for q in qs])
w('## 9. Quality gate')
w()
if GATE:
    table(['Check', 'Result', 'Evidence'], [[g['check'], 'PASS' if g['passed'] else 'FAIL', g['evidence']] for g in GATE.get('checks', [])])
else:
    w('No `work/quality-gate.json` found: run `tools/inv_validate.py --write-gate`.')
    w()
_items = [(b['id'], 'business rule', b['statement'][:140]) for b in INV.get('businessRules', [])]
_items += [(tr['id'], 'transition', '%s: %s -> %s' % (sm['name'], tr['from'], tr['to'])) for sm in INV.get('stateModels', []) for tr in sm.get('transitions', [])]
_items += [(l['id'], 'defect candidate', l['description'][:140]) for l in dc]
cov = set(c for t in INV.get('testBasis', []) for c in t['covers'])
w('Test basis coverage of the items above: %d of %d covered.' % (sum(1 for i, _, _ in _items if i in cov), len(_items)))
w()
if HINTS:
    w('## 10. Target hints (optional overlay)')
    w()
    table(['Object', 'Hint', 'Component'], [[link, h.get('hint', ''), h.get('component', '')] for link, h in ((OBJ[k]['name'] if k in OBJ else k, v) for k, v in (HINTS.get('objects') or {}).items())])

tmp = OUT + '.tmp'
with open(tmp, 'w', encoding='utf-8') as f:
    f.write('\n'.join(L) + '\n')
    f.flush()
os.replace(tmp, OUT)
print('wrote', OUT, '(%d lines)' % len(L))
