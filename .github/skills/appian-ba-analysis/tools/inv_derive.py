"""Adds the registers that can be DERIVED mechanically from an already merged inventory.json (first drafts for a human or the agent to refine).

Usage: python -I inv_derive.py <inventory.json> <candidates dir> [--work <work dir>] [--out <inventory.json>] [--force-test-basis]
  candidates dir : holds candidates-flow.json (tools/inv_candidates.py)
  --work         : the work folder with the pass files (default: the candidates dir); its pass*.json may carry `testInputs`
                   ([{covers: "BR-001", precondition: "", input: ""}], written by the analysis agents with the rule, pattern or candidate issue)
  --force-test-basis : also refresh the script-built fields of existing entries (precondition, observe, templated input). Ids are NEVER renumbered:
                       default (append-only): entries for the same covers set keep their id, expectedLegacy is re-copied from the covered record,
                       entries for new rules/patterns/issues are appended with the next free TB id, entries without a source are kept and listed
                       in derive-report.json (testBasisNotRegenerated). A second run changes nothing.

Derived (each only when the register is not already present, so agent-authored registers are never overwritten):
  * externalInterfaces  from integration objects (locality external | database | internal, auth and environment flag from the connected system)
  * interfaceFlows      from candidates-flow.json edges and entryPoints
  * couplings           from candidates-flow.json couplings (no risk rating in 3.0)
  * testBasis          STORED in 3.0 and the single place for tests (decision D32). One entry per business rule, state transition, execution pattern,
                        external interface, Defect Candidate, role x action row, and per process model that writes data, exports documents, calls
                        integrations or creates tasks (the former `observables`).
                          covers          the id of the record it tests
                          precondition    from testInputs, else the rule's observed values/location (basis derived)
                          input           from testInputs (basis interpreted), else a templated sentence (basis derived; listed in derive-report.json)
                          expectedLegacy  COPIED by script from the statement or description of the covered record
                          observe         generated from a fixed phrase table per rule type, pattern kind and defect category
                        No priority, no derivedFrom, no testHint.
  * summary             recomputed
Writes <work dir>/derive-report.json (what was derived, which inputs are templated). Nothing in this file is specific to an application: every text
comes from inventory fields or from the fixed observation phrases below.
"""
import sys, os, json, re, glob, collections
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inv_common as C

OBS_BR = {
    'authorization': 'UI: log in as a member and as a non-member of the group; compare visible buttons, pages and actions',
    'validation': 'UI: enter the input and read the validation message or the blocked action',
    'calculation': 'The stored value in the database, or the field showing the result in the UI',
    'decision': 'The task or outcome that follows (UI and process monitor)',
    'routing': 'Process monitor: which node or task follows; the task list of the expected assignee',
    'status-transition': 'The status field of the affected record (database) and the process or task state',
    'data-constraint': 'The database error or the rejected save',
    'integration-rule': 'The request and response seen by the stub, and the status that results',
}
OBS_EP = {'timer': 'Process monitor and the task list', 'schedule': 'Job run log, the created document and the uploaded object', 'time-dependence': 'Stored and displayed timestamps',
          'loop-ui': 'The rendered screen or the returned result', 'paging-batch': 'Counters and the returned rows against the real totals', 'reentry': 'Process list and reports after the archive period',
          'async-refresh': 'The screen after the triggering action', 'mni': 'Process monitor: instances created', 'cycle': 'Process monitor: path taken', 'retry': 'Integration log', 'idempotency': 'Database rows after a repeated run', 'subprocess-repeat': 'Process monitor',
          'alert': 'The alert received by the named recipients', 'notification': 'The notification received by the named recipients', 'archiving': 'Process list and archive after the archive period',
          'sla': 'Task deadline and the escalation that follows', 'export': 'The exported document and its content', 'audit': 'The audit record written for the action', 'platform': 'The platform setting and its effect'}
OBS_LD = {'null-handling': 'The resulting value or status for an empty or missing input', 'error-handling': 'The status and any message after the forced failure', 'dead-end': 'The record or task state that has no way out',
          'bypass': 'The state reached without the required step or role', 'race-condition': 'Database values after parallel actions', 'inconsistency': 'The two places that disagree',
          'validation-gap': 'The accepted invalid input', 'security': 'What a user outside the intended role can see or do', 'data-integrity': 'Database rows and constraints', 'other': 'UI and database'}


def read_test_inputs(work):
    """covers id -> {precondition, input} from every pass*.json in the work folder (later files win)"""
    out = {}
    for p in sorted(glob.glob(os.path.join(C.pass_dir(work), 'pass*.json'))):
        try:
            d = C.load(p)
        except (OSError, ValueError):
            continue
        for t in (d.get('testInputs') or []) if isinstance(d, dict) else []:
            if not isinstance(t, dict):
                continue
            for cid in (t['covers'] if isinstance(t.get('covers'), list) else [t.get('covers')]):
                if cid:
                    out[cid] = {'precondition': t.get('precondition') or '', 'input': t.get('input') or ''}
    return out


def locality_of(protocol, counterpart):
    low = ('%s %s' % (protocol, counterpart)).lower()
    if counterpart.startswith('Relational database') or 'jdbc' in low or 'sql' in low and 'http' not in low:
        return 'database'
    if counterpart.startswith('Appian'):
        return 'internal'
    return 'external'


def _covers_key(t):
    return tuple(sorted(t.get('covers') or []))


def merge_test_basis(inv, generated, report, force=False):
    """Append-only merge (change mode): an existing entry keeps its id for the same covers set; its expectedLegacy is re-copied from
    the covered record (script-owned); with force the other script-built fields are refreshed too, and an agent-written input is
    never overwritten. New covers sets get the next free number; nothing is renumbered or deleted. Returns True when anything changed."""
    existing = inv.get('testBasis')
    if not existing:
        for i, t in enumerate(generated, 1):
            t['id'] = 'TB-%03d' % i
        inv['testBasis'] = generated
        report['testBasisAdded'] = [t['id'] for t in generated]
        return True
    by_key = {}
    for t in existing:
        by_key.setdefault(_covers_key(t), t)
    nums = [int(m.group(1)) for t in existing for m in [re.match(r'TB-(\d+)$', str(t.get('id', '')))] if m]
    nxt = (max(nums) if nums else 0) + 1
    added, modified, seen = [], [], set()
    for g in generated:
        k = _covers_key(g)
        seen.add(k)
        cur = by_key.get(k)
        if cur is None:
            g['id'] = 'TB-%03d' % nxt
            nxt += 1
            existing.append(g)
            by_key[k] = g
            added.append(g['id'])
            continue
        before = json.dumps(cur, sort_keys=True)
        cur['expectedLegacy'] = g['expectedLegacy']
        if force:
            for f in ('precondition', 'observe'):
                if f == 'precondition' and cur.get('basis') == 'interpreted':
                    continue                                   # written by the model together with the rule
                cur[f] = g[f]
            if cur.get('basis') != 'interpreted':
                cur['input'] = g['input']
        if json.dumps(cur, sort_keys=True) != before:
            modified.append(cur['id'])
    report['testBasisAdded'] = added
    report['testBasisModified'] = modified
    report['testBasisNotRegenerated'] = [t['id'] for t in existing if _covers_key(t) not in seen]   # kept, never deleted
    return bool(added or modified)


def derive(inv, flow, test_inputs, force_test_basis=False):
    objs = inv['objects']
    by_id = {o['id']: o for o in objs}
    id_by_name = {}
    for o in objs:
        id_by_name.setdefault(o['name'], o['id'])
    done, report = [], {'derived': [], 'templatedInputs': [], 'inputsFromAgent': 0, 'externalInterfaceGaps': []}

    if 'externalInterfaces' not in inv:
        ei = []
        callers = collections.defaultdict(list)
        for d in inv.get('dependencies', []):
            if d.get('kind') == 'calls-integration':
                callers[d['to']].append(by_id[d['from']]['name'] if d['from'] in by_id else d['from'])
        for o in objs:
            if o['type'] != 'integration':
                continue
            det = o.get('details') or {}
            cs_name = det.get('connectedSystem') or ''
            cs = next((x for x in objs if x['type'] == 'connectedSystem' and x['name'] == cs_name), None)
            protocol = str(det.get('integrationType') or o.get('subtype') or 'UNKNOWN')
            counterpart = cs_name or o['name']
            ei.append({'id': 'EI-%03d' % (len(ei) + 1), 'locality': locality_of(protocol, counterpart), 'direction': 'outbound', 'counterpart': counterpart,
                       'protocol': protocol, 'auth': str(((cs or {}).get('details') or {}).get('authType') or 'UNKNOWN'),
                       'envSpecific': bool((cs or o).get('environmentSpecific')), 'objectIds': [o['id']] + ([cs['id']] if cs else []),
                       'trigger': ('called by ' + ', '.join(sorted(set(callers.get(o['id'], []))))) if callers.get(o['id']) else 'not called from the package',
                       'data': '', 'errorHandling': str(det.get('errorHandling') or 'UNKNOWN'), 'consumerKnown': False,
                       'method': str(det.get('httpMethod') or 'UNKNOWN'), 'path': str(det.get('path') or 'UNKNOWN'), 'timeout': str(det.get('timeout') or 'UNKNOWN')})
            report['externalInterfaceGaps'].append(ei[-1]['id'])
        inv['externalInterfaces'] = ei
        done.append('externalInterfaces')

    if 'interfaceFlows' not in inv:
        def oid_by_label(label):
            m = re.search(r'"([^"]+)"', label or '')
            return id_by_name.get(m.group(1), '') if m else id_by_name.get(label or '', '')
        entry = collections.defaultdict(list)
        for e in inv.get('entryPoints', []):
            entry[e['objectId']].append(e)
        flows = {}

        def fl(o, role):
            return flows.setdefault(o['id'], {'id': 'IF-%03d' % (len(flows) + 1), 'objectId': o['id'], 'role': role, 'upstream': [], 'downstream': [], 'inner': [], 'contract': {}})
        for o in objs:
            if o['type'] == 'interface':
                fl(o, 'screen')
            elif o['type'] == 'processModel':
                fl(o, 'process')
        start_forms = {o['id']: (o.get('details') or {}).get('startForm') for o in objs if o['type'] == 'processModel'}
        for e in flow['edges']:
            oid = e.get('objectId') or id_by_name.get(e['objectName'], '')
            o = by_id.get(oid)
            if not o or oid not in flows:
                continue
            f = flows[oid]
            if e['direction'] == 'upstream':
                if e['kind'] in ('sitePage', 'recordView'):
                    f['upstream'].append({'kind': e['kind'], 'objectId': oid_by_label(e['target']), 'location': e['target'] + ' (' + e['where'] + ')'})
                else:
                    pid = oid_by_label(e['target'])
                    is_start = o['name'] in json.dumps(start_forms.get(pid) or '')
                    f['upstream'].append({'kind': 'startForm' if is_start else 'taskForm', 'objectId': pid, 'location': e['target']})
            elif e['direction'] == 'inner':
                cid = id_by_name.get(e['target'], '')
                f['inner'].append({'kind': 'childInterface', 'name': e['target'], 'objectId': cid})
                if cid in flows:
                    flows[cid]['upstream'].append({'kind': 'interface', 'objectId': oid, 'location': 'calls it as a child component'})
            else:
                tgt_id = id_by_name.get(e['target'], '')
                f['downstream'].append({'kind': {'taskForm': 'taskForm'}.get(e['kind'], e['kind']), 'objectId': tgt_id, 'name': e['target'], 'trigger': e['where'], 'location': e['where']})
        # MCP sources have no flow candidates: take upstream from the dependency graph (who references this interface)
        for d in inv.get('dependencies', []):
            f = flows.get(d['to'])
            src = by_id.get(d['from'])
            if f is None or src is None:
                continue
            k = d.get('kind') or ''
            kind = ('interface' if src['type'] in ('interface', 'expressionRule') else 'startForm' if 'start' in k else 'taskForm' if src['type'] == 'processModel'
                    else 'recordView' if src['type'] == 'recordType' else 'link')
            f['upstream'].append({'kind': kind, 'objectId': d['from'], 'location': (d.get('locationRef') or k or 'reference')[:120]})
        for oid, f in flows.items():
            for ep in entry.get(oid, []):
                f['upstream'].append({'kind': ep['kind'], 'objectId': oid, 'location': ep['actor']})
            o = by_id[oid]
            if o['type'] == 'interface':
                kinds = {u['kind'] for u in f['upstream']}
                f['role'] = 'screen' if kinds & {'sitePage', 'recordView', 'startForm', 'taskForm'} else ('child-component' if kinds else 'screen')
                f['contract'] = {'ruleInputs': [{'name': (i['name'] if isinstance(i, dict) else str(i)), 'type': (i.get('type', '') if isinstance(i, dict) else ''), 'required': False} for i in (o.get('inputs') or [])],
                                 'returns': 'saveInto targets inside the interface (see downstream writes)'}
            for k in ('upstream', 'downstream', 'inner'):
                seen, out_ = set(), []
                for x in f[k]:
                    key = json.dumps(x, sort_keys=True)
                    if key not in seen:
                        seen.add(key)
                        out_.append(x)
                f[k] = out_
        inv['interfaceFlows'] = list(flows.values())
        done.append('interfaceFlows')

    if 'couplings' not in inv:
        cps = []
        for c in flow['couplings']:
            cps.append({'id': 'CP-%03d' % (len(cps) + 1), 'medium': 'table' if c['medium'] == 'entity' else c['medium'], 'name': c['name'], 'writers': c['writers'], 'readers': c['readers'],
                        'writerObjectIds': c.get('writerObjectIds', []), 'readerObjectIds': c.get('readerObjectIds', []), 'candidateId': c['candidateId']})
        inv['couplings'] = cps
        done.append('couplings')

    if True:                                              # testBasis: append-only merge (ids are stable, see merge below)
        tb = []

        def add(covers, pre, inp, exp, observe, src_inputs):
            """src_inputs: the testInputs entry for this covers id, or None (templated)"""
            has_in = bool(src_inputs and src_inputs.get('input'))
            if has_in:
                report['inputsFromAgent'] += 1
            else:
                report['templatedInputs'].append(covers[0])
            tb.append({'id': None, 'covers': covers,
                       'precondition': (src_inputs or {}).get('precondition') or pre,
                       'input': inp if not has_in else src_inputs['input'], 'expectedLegacy': exp, 'observe': observe,
                       'basis': 'interpreted' if has_in else 'derived'})
        for b in inv.get('businessRules', []):
            ti = test_inputs.get(b['id'])
            add([b['id']], b.get('values') or ('see location: ' + b['location']), 'Trigger the situation the rule describes (location: %s)' % b['location'], b['statement'],
                OBS_BR.get(b['type'], 'UI and database'), ti)
        for sm in inv.get('stateModels', []):
            for tr in sm['transitions']:
                tb.append({'id': None, 'covers': [tr['id']], 'precondition': 'Record is in state "%s"' % tr['from'],
                           'input': '%s. Guard: %s. Actor: %s' % (tr['trigger'], tr.get('guard') or 'none', tr.get('actor') or 'n/a'), 'expectedLegacy': 'State becomes "%s"' % tr['to'],
                           'observe': 'State storage: ' + ('; '.join(s['location'] for s in sm.get('storage', [])[:2]) or 'process monitor'), 'basis': 'derived'})
        for e in inv.get('executionPatterns', []):
            ti = test_inputs.get(e['id'])
            add([e['id']], 'see explanation', 'Run the situation: %s' % (e.get('driver') or e.get('where') or ''), e.get('explanation') or e.get('sideEffects') or e.get('driver') or '',
                OBS_EP.get(e['kind'], 'UI and database'), ti)
        for e in inv['externalInterfaces']:
            tb.append({'id': None, 'covers': [e['id']], 'precondition': 'A stub of "%s" is available' % e['counterpart'],
                       'input': 'Trigger: ' + e['trigger'] + '. Respond with success, failure, empty and timeout', 'expectedLegacy': 'Error handling in legacy: ' + e['errorHandling'],
                       'observe': 'The stub request log and the resulting status', 'basis': 'derived'})
        for l in inv.get('candidateIssues', []):
            if not str(l.get('id', '')).startswith('LD-'):
                continue                                      # Open Questions are not tested; they are answered
            ti = test_inputs.get(l['id'])
            add([l['id']], 'see description', 'Reproduce the behavior described (components: %s)' % ', '.join(c['objectId'] for c in l.get('components', [])[:4]),
                l['description'][:400], OBS_LD.get(l.get('category'), 'UI and database'), ti)
        for i, s in enumerate(inv.get('securityMatrix', []), 1):
            tb.append({'id': None, 'covers': ['SEC-%d' % i], 'precondition': 'A user in the persona "%s"' % s['persona'], 'input': 'Attempt: ' + s['action'],
                       'expectedLegacy': 'Allowed' if s['allowed'] else 'Denied', 'observe': 'UI access (page, button or action visible and usable)', 'basis': 'derived'})
        for o in objs:                                        # the former observables: what a process model writes, exports, calls or hands to a person
            if o['type'] != 'processModel':
                continue
            groups = collections.defaultdict(list)
            for n in (o.get('details') or {}).get('nodes', []):
                cls = n.get('cls', '')
                kind = {'Write to Data Store Entity': 'db-write', 'Delete from Data Store Entities': 'db-write', 'Export Data Store Entity to CSV': 'document', 'Call Integration': 'integration-call', 'User Input Task': 'task'}.get(cls)
                if kind:
                    groups[kind].append('%s (%s)' % (n['name'], cls))
            if groups:
                tb.append({'id': None, 'covers': [o['id']], 'precondition': 'The process model is started with representative inputs',
                           'input': 'Run the process to its end', 'expectedLegacy': '; '.join('%s: %s' % (k, ', '.join(v)) for k, v in sorted(groups.items())),
                           'observe': 'Process monitor, the written data, the created documents, the integration log and the task list', 'basis': 'derived'})
        changed = merge_test_basis(inv, tb, report, force_test_basis)
        if changed:
            done.append('testBasis')

    if done:
        inv.setdefault('sourceRun', {}).setdefault('limitations', []).extend([
            'Derived registers (%s) were produced mechanically by tools/inv_derive.py as first drafts; templated test inputs are listed in work/derive-report.json.' % ', '.join(done)])
    report['derived'] = done
    C.recompute_summary(inv)
    return done, report


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__)
        return 2
    inv = C.load(a[0])
    flow = C.load(os.path.join(a[1], 'candidates-flow.json'))
    work = a[a.index('--work') + 1] if '--work' in a else a[1]
    done, report = derive(inv, flow, read_test_inputs(work), '--force-test-basis' in a)
    out = a[a.index('--out') + 1] if '--out' in a else a[0]
    C.save(inv, out)
    if done:
        C.save(report, os.path.join(work, 'derive-report.json'))
    print('derived:', ', '.join(done) or 'nothing (all registers already present)', '->', out,
          '| testBasis inputs from agents %d, templated %d' % (report['inputsFromAgent'], len(report['templatedInputs'])) if 'testBasis' in done else '')
    return 0


if __name__ == '__main__':
    sys.exit(main())
