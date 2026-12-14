#!/usr/bin/env python3
"""Run state, lock, log, reconcile and progress for the BA agents (contract: agents/shared/run-state-and-logging.md,
docs/V3-CONTRACT.md section 2.7). Standard library only.

A state directory D holds: state.json (ledger, the only source for resume), run-log.jsonl (append-only events),
progress.md (generated), run.lock (single writer, 30 minute stale limit).

Commands
  init      --dir D --agent A [--app APP] [--mode full|change] [--takeover] [--input NAME=PATH ...]
            Take the lock, create state.json or resume the existing one (new run id, plan kept), print the resume summary.
  plan      --dir D --units units.json [--replace]
            units.json: a list of ids or of {"id","kind","uses":[input names],"inputHash"}. Existing units are kept
            (resume continues the stored plan); --replace rewrites the plan.
  unit      --dir D --id U --status S [--output P] [--input-hash H] [--error-class C --error M]
            Status: pending|in_progress|done|failed|blocked|skipped|stale. 'done' with --output hashes the output and refuses a
            missing file. 'failed' applies the retry limits per error class (network 3, rate-limit 3, validation 1, other 1,
            denied 0, context 0) and turns the unit into 'blocked' when the limit is reached.
  reconcile --dir D     done units whose output is missing or changed become pending; in_progress become pending; units whose
                        input fingerprint changed become stale; leftover *.tmp files are removed. Prints the resume summary.
  log       --dir D --unit U --event E [--message M] [--counts JSON]
  decision  --dir D --what W --why Y
  progress  --dir D     regenerate progress.md from state.json
  unlock    --dir D [--force]
  hash FILE             sha256 of a file

Exit: 0 ok, 1 refused or failed, 2 usage.
"""
import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ba_common as bc  # noqa: E402

STATUSES = ('pending', 'in_progress', 'done', 'failed', 'blocked', 'skipped', 'stale')
EVENTS = ('start', 'done', 'fail', 'retry', 'decision', 'warn', 'resume', 'takeover')
RETRY_LIMIT = {'network': 3, 'rate-limit': 3, 'validation': 1, 'other': 1, 'denied': 0, 'context': 0}


def paths(d):
    return {'state': os.path.join(d, 'state.json'), 'log': os.path.join(d, 'run-log.jsonl'),
            'progress': os.path.join(d, 'progress.md'), 'lock': os.path.join(d, 'run.lock')}


def load(d):
    s = bc.read_json(paths(d)['state'])
    if s is None:
        bc.die('no state.json in %s (run init first)' % d, 1)
    return s


def save(d, s):
    bc.write_json_atomic(paths(d)['state'], s)
    bc.touch_lock(paths(d)['lock'], s.get('runId'))


def log(d, s, unit, event, message='', counts=None, **extra):
    rec = {'ts': bc.now_iso(), 'runId': s.get('runId'), 'agent': s.get('agent'), 'unit': unit, 'event': event}
    if message:
        rec['message'] = message
    if counts:
        rec['counts'] = counts
    rec.update({k: v for k, v in extra.items() if v not in (None, '')})
    bc.append_jsonl(paths(d)['log'], rec)


def summary(s):
    units = s.get('units', {})
    by = {k: [] for k in STATUSES}
    for uid in s.get('plan', {}).get('units', list(units)):
        by[units.get(uid, {}).get('status', 'pending')].append(uid)
    nxt = next((u for st in ('in_progress', 'failed', 'stale', 'pending') for u in by[st]), None)
    return {'runId': s.get('runId'), 'agent': s.get('agent'), 'app': s.get('app'),
            'counts': {k: len(v) for k, v in by.items()}, 'blocked': by['blocked'], 'stale': by['stale'], 'next': nxt}


def render_progress(s):
    sm = summary(s)
    lines = ['# Progress (generated from state.json, do not edit)', '',
             'Run `%s`, agent `%s`%s, mode `%s`.' % (s.get('runId'), s.get('agent'),
                                                    (', application `%s`' % s['app']) if s.get('app') else '', s.get('mode', 'full')),
             '', '| Status | Units |', '|---|---|']
    for k in STATUSES:
        lines.append('| %s | %d |' % (k, sm['counts'][k]))
    lines += ['', 'Next unit: `%s`' % sm['next'] if sm['next'] else 'Next unit: none (all done, skipped or blocked)', '',
              '## Units', '', '| Unit | Kind | Status | Attempt | Output | Error |', '|---|---|---|---|---|---|']
    for uid in s.get('plan', {}).get('units', []):
        u = s['units'].get(uid, {})
        lines.append('| %s | %s | %s | %s | %s | %s |' % (uid, u.get('kind', ''), u.get('status', 'pending'), u.get('attempt', 0),
                                                         u.get('outputPath', ''), (u.get('error') or '').replace('|', '/')[:80]))
    if s.get('decisions'):
        lines += ['', '## Decisions', '']
        lines += ['- %s: %s (%s)' % (x.get('ts'), x.get('what'), x.get('why')) for x in s['decisions']]
    if s.get('limitations'):
        lines += ['', '## Limitations', ''] + ['- %s' % x for x in s['limitations']]
    return '\n'.join(lines) + '\n'


def fingerprint_inputs(s):
    """Recompute every input hash; return names that changed or vanished."""
    changed = []
    for name, rec in s.get('inputs', {}).items():
        p = rec.get('path')
        h = bc.sha256_file(p) if p and os.path.isfile(p) else None
        if h != rec.get('hash'):
            changed.append(name)
            rec['previousHash'] = rec.get('hash')
            rec['hash'] = h
    return changed


# ------------------------------------------------------------------ commands

def cmd_init(a):
    d = a.dir
    os.makedirs(d, exist_ok=True)
    p = paths(d)
    s = bc.read_json(p['state'])
    run_id = bc.new_run_id(a.agent)
    cur = bc.read_lock(p['lock'])
    if cur and not a.takeover and bc.lock_age_minutes(cur) < bc.STALE_LOCK_MINUTES:
        # a new init is a new process: a fresh lock means another session may be running (or a crash less than 30 minutes ago)
        bc.die('REFUSED: lock %s is held by %s (host %s, %.1f min old); another session may be running. '
               'Use --takeover after the user confirms, or wait for the stale limit.'
               % (p['lock'], cur.get('runId'), cur.get('host'), bc.lock_age_minutes(cur)), 1)
    try:
        info, took = bc.acquire_lock(p['lock'], run_id, takeover=a.takeover)
    except RuntimeError as e:
        bc.die('REFUSED: %s' % e, 1)
    resumed = s is not None
    if s is None:
        s = {'runId': run_id, 'agent': a.agent, 'app': a.app or '', 'mode': a.mode, 'plan': {'units': [], 'writtenAt': ''},
             'inputs': {}, 'units': {}, 'decisions': [], 'limitations': [], 'runs': [run_id]}
    else:
        s.setdefault('runs', []).append(run_id)
        s['runId'] = run_id
        s['agent'] = a.agent or s.get('agent')
        if a.app:
            s['app'] = a.app
        s['mode'] = a.mode or s.get('mode', 'full')
    for item in a.input or []:
        if '=' not in item:
            bc.die('--input expects NAME=PATH', 2)
        name, path = item.split('=', 1)
        s['inputs'][name] = {'path': path, 'hash': bc.sha256_file(path) if os.path.isfile(path) else None}
    save(d, s)
    if took:
        log(d, s, '', 'takeover', 'stale lock taken over')
    log(d, s, '', 'resume' if resumed else 'start', 'run %s' % run_id)
    bc.write_text_atomic(p['progress'], render_progress(s))
    out = summary(s)
    out.update({'resumed': resumed, 'tookOverStaleLock': took})
    print(json.dumps(out, ensure_ascii=False))
    return 0


def cmd_plan(a):
    s = load(a.dir)
    units = bc.read_json(a.units)
    if not isinstance(units, list):
        bc.die('units file must be a JSON list', 2)
    ids = []
    added = 0
    if a.replace:
        s['units'] = {}
    for u in units:
        u = {'id': u} if isinstance(u, str) else dict(u)
        uid = u['id']
        ids.append(uid)
        if uid not in s['units']:
            s['units'][uid] = {'kind': u.get('kind', uid.split(':')[0]), 'status': 'pending', 'inputHash': u.get('inputHash', ''),
                               'outputPath': '', 'outputHash': '', 'attempt': 0, 'startedAt': '', 'endedAt': '', 'error': ''}
            if u.get('uses'):
                s['units'][uid]['uses'] = list(u['uses'])
            added += 1
    cur = s['plan']['units']
    if a.replace or not cur:
        s['plan']['units'] = ids
    else:
        s['plan']['units'] = cur + [i for i in ids if i not in cur]
    s['plan']['writtenAt'] = bc.now_iso()
    save(a.dir, s)
    log(a.dir, s, '', 'start', 'plan written', counts={'units': len(s['plan']['units']), 'added': added})
    bc.write_text_atomic(paths(a.dir)['progress'], render_progress(s))
    print(json.dumps({'units': len(s['plan']['units']), 'added': added}))
    return 0


def cmd_unit(a):
    s = load(a.dir)
    if a.status not in STATUSES:
        bc.die('status must be one of %s' % ', '.join(STATUSES), 2)
    u = s['units'].get(a.id)
    if u is None:
        bc.die('unknown unit %s (plan it first)' % a.id, 1)
    now = bc.now_iso()
    status = a.status
    if status == 'in_progress':
        u['attempt'] = int(u.get('attempt', 0)) + 1
        u['startedAt'], u['endedAt'], u['error'] = now, '', ''
    elif status == 'done':
        if a.output:
            if not os.path.isfile(a.output):
                bc.die('REFUSED: unit %s cannot be done, output %s does not exist' % (a.id, a.output), 1)
            u['outputPath'] = a.output
            u['outputHash'] = bc.sha256_file(a.output)
        u['endedAt'], u['error'] = now, ''
    elif status == 'failed':
        cls = a.error_class or 'other'
        if cls not in RETRY_LIMIT:
            bc.die('error class must be one of %s' % ', '.join(RETRY_LIMIT), 2)
        u['error'] = '%s: %s' % (cls, a.error or '')
        u['endedAt'] = now
        if int(u.get('attempt', 1)) > RETRY_LIMIT[cls]:
            status = 'blocked'
            log(a.dir, s, a.id, 'warn', 'retry limit reached for %s, unit blocked' % cls)
        else:
            log(a.dir, s, a.id, 'retry', u['error'], errorClass=cls, attempt=u.get('attempt'))
    elif status in ('blocked', 'skipped', 'stale', 'pending'):
        u['endedAt'] = now if status != 'pending' else ''
        if a.error:
            u['error'] = a.error
    if a.input_hash:
        u['inputHash'] = a.input_hash
    u['status'] = status
    s['units'][a.id] = u
    save(a.dir, s)
    ev = {'in_progress': 'start', 'done': 'done', 'failed': 'fail', 'blocked': 'fail', 'stale': 'warn', 'skipped': 'warn', 'pending': 'warn'}[status]
    log(a.dir, s, a.id, ev, a.error or status, attempt=u.get('attempt'), outputPath=u.get('outputPath') if status == 'done' else '',
        inputHash=u.get('inputHash'), errorClass=a.error_class if a.status == 'failed' else '')
    bc.write_text_atomic(paths(a.dir)['progress'], render_progress(s))
    print(json.dumps({'unit': a.id, 'status': status, 'attempt': u.get('attempt', 0)}))
    return 0


def cmd_reconcile(a):
    s = load(a.dir)
    changes = []
    for uid, u in s['units'].items():
        st = u.get('status')
        if st == 'in_progress':
            u['status'] = 'pending'
            changes.append((uid, 'in_progress -> pending'))
        elif st == 'done' and u.get('outputPath'):
            op = u['outputPath']
            if not os.path.isfile(op):
                u['status'] = 'pending'
                changes.append((uid, 'done -> pending (output missing)'))
            elif u.get('outputHash') and bc.sha256_file(op) != u['outputHash']:
                u['status'] = 'pending'
                changes.append((uid, 'done -> pending (output hash differs)'))
    changed_inputs = fingerprint_inputs(s)
    for uid, u in s['units'].items():
        if u.get('status') == 'done' and set(u.get('uses', [])) & set(changed_inputs):
            u['status'] = 'stale'
            changes.append((uid, 'done -> stale (input changed: %s)' % ', '.join(sorted(set(u['uses']) & set(changed_inputs)))))
    removed = []
    dirs = {a.dir} | {os.path.dirname(os.path.abspath(u['outputPath'])) for u in s['units'].values() if u.get('outputPath')}
    for d in dirs:
        for t in glob.glob(os.path.join(d, '*.tmp')):
            try:
                os.remove(t)
                removed.append(t)
            except OSError:
                pass
    save(a.dir, s)
    for uid, what in changes:
        log(a.dir, s, uid, 'resume', what)
    log(a.dir, s, '', 'resume', 'reconcile', counts={'changed': len(changes), 'tmpRemoved': len(removed)})
    bc.write_text_atomic(paths(a.dir)['progress'], render_progress(s))
    out = summary(s)
    out['reconciled'] = [{'unit': u, 'change': w} for u, w in changes]
    out['tmpRemoved'] = len(removed)
    out['inputsChanged'] = changed_inputs
    print(json.dumps(out, ensure_ascii=False))
    return 0


def cmd_log(a):
    s = load(a.dir)
    if a.event not in EVENTS:
        bc.die('event must be one of %s' % ', '.join(EVENTS), 2)
    counts = json.loads(a.counts) if a.counts else None
    log(a.dir, s, a.unit, a.event, a.message or '', counts=counts)
    bc.touch_lock(paths(a.dir)['lock'], s.get('runId'))
    return 0


def cmd_decision(a):
    s = load(a.dir)
    s.setdefault('decisions', []).append({'ts': bc.now_iso(), 'what': a.what, 'why': a.why})
    save(a.dir, s)
    log(a.dir, s, '', 'decision', '%s (%s)' % (a.what, a.why))
    bc.write_text_atomic(paths(a.dir)['progress'], render_progress(s))
    return 0


def cmd_progress(a):
    s = load(a.dir)
    bc.write_text_atomic(paths(a.dir)['progress'], render_progress(s))
    print(paths(a.dir)['progress'])
    return 0


def cmd_unlock(a):
    p = paths(a.dir)['lock']
    if bc.release_lock(p, None if a.force else (bc.read_json(paths(a.dir)['state'], {}) or {}).get('runId'), force=a.force):
        print('unlocked')
        return 0
    print('lock not removed (held by another run or absent; use --force)')
    return 1


def main(argv=None):
    ap = argparse.ArgumentParser(prog='ba_state.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd')
    p = sub.add_parser('init'); p.add_argument('--dir', required=True); p.add_argument('--agent', required=True)
    p.add_argument('--app'); p.add_argument('--mode', default='full', choices=['full', 'change'])
    p.add_argument('--takeover', action='store_true'); p.add_argument('--input', action='append')
    p.set_defaults(fn=cmd_init)
    p = sub.add_parser('plan'); p.add_argument('--dir', required=True); p.add_argument('--units', required=True)
    p.add_argument('--replace', action='store_true'); p.set_defaults(fn=cmd_plan)
    p = sub.add_parser('unit'); p.add_argument('--dir', required=True); p.add_argument('--id', required=True)
    p.add_argument('--status', required=True); p.add_argument('--output'); p.add_argument('--input-hash')
    p.add_argument('--error-class'); p.add_argument('--error'); p.set_defaults(fn=cmd_unit)
    p = sub.add_parser('reconcile'); p.add_argument('--dir', required=True); p.set_defaults(fn=cmd_reconcile)
    p = sub.add_parser('log'); p.add_argument('--dir', required=True); p.add_argument('--unit', default='')
    p.add_argument('--event', required=True); p.add_argument('--message'); p.add_argument('--counts'); p.set_defaults(fn=cmd_log)
    p = sub.add_parser('decision'); p.add_argument('--dir', required=True); p.add_argument('--what', required=True)
    p.add_argument('--why', required=True); p.set_defaults(fn=cmd_decision)
    p = sub.add_parser('progress'); p.add_argument('--dir', required=True); p.set_defaults(fn=cmd_progress)
    p = sub.add_parser('unlock'); p.add_argument('--dir', required=True); p.add_argument('--force', action='store_true')
    p.set_defaults(fn=cmd_unlock)
    p = sub.add_parser('hash'); p.add_argument('file'); p.set_defaults(fn=lambda a: print(bc.sha256_file(a.file)) or 0)
    a = ap.parse_args(argv)
    if not getattr(a, 'fn', None):
        ap.print_help()
        return 2
    return a.fn(a)


if __name__ == '__main__':
    sys.exit(main())
