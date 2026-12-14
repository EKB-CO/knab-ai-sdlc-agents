#!/usr/bin/env python3
"""Shared helpers for the V3 BA tools (imported, not run).

Standard library only. Used by ba_state, ki_import, ki_groups, ki_similarity, ki_to_xlsx,
portfolio_build, portfolio_to_xlsx, upgrade_inventory_v3_0.

Contents
  now_iso, new_run_id           time and run ids (RUN-<YYYYMMDD>-<HHMMSS>-<agent>)
  read_json, write_json_atomic, write_text_atomic, append_jsonl     JSON IO; every write is atomic
  sha256_file, sha256_bytes, sha256_json                            hashing (JSON is canonical)
  ID_PATTERNS, is_id, id_number, next_code                          id schemes of docs/V3-CONTRACT.md section 3
  acquire_lock, release_lock, touch_lock, read_lock, locked         run.lock with heartbeat and 30 minute stale limit
  die                                                               print to stderr and exit

Run `python -I tools/ba_common.py --selftest` for a quick self-test.
"""
import contextlib
import datetime
import hashlib
import json
import os
import re
import socket
import sys
import tempfile
import time

STALE_LOCK_MINUTES = 30

ID_PATTERNS = {
    'OBJ': r'OBJ-[0-9]{4}',
    'BR': r'BR-[0-9]{3,}', 'TB': r'TB-[0-9]{3,}', 'EP': r'EP-[0-9]{3,}', 'EI': r'EI-[0-9]{3,}',
    'IF': r'IF-[0-9]{3,}', 'CP': r'CP-[0-9]{3,}',
    'SM': r'SM-[0-9]{2,}', 'TR': r'TR-[0-9]{2,}-[0-9]{2,}',
    'CAP': r'CAP-[0-9]{2,}', 'UJ': r'UJ-[0-9]{2,}', 'PER': r'PER-([0-9]{2,}|USER|SYSTEM)',
    'QTMP': r'Q-[A-Z]?[0-9]{2,3}', 'LDTMP': r'LD-[A-Z]?[0-9]{2,3}', 'RTMP': r'R-[A-Z]?[0-9]{2,3}',
    'KI': r'KI-[0-9]{3,}', 'GR': r'GR-(SIM|BLK|CAU|LNK)-[0-9]{3,}', 'RK': r'RK-[0-9]{3,}',
    'ES': r'ES-[0-9]{3,}', 'SA': r'SA-[0-9]{3,}', 'AE': r'AE-[0-9]{3,}',
    'FND': r'FND-[0-9]{4}', 'APP': r'[A-Z][A-Z0-9]{1,7}',
}


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def new_run_id(agent):
    t = datetime.datetime.now(datetime.timezone.utc)
    return 'RUN-%s-%s' % (t.strftime('%Y%m%d-%H%M%S'), re.sub(r'[^A-Za-z0-9_-]', '', agent) or 'agent')


def parse_iso(s):
    try:
        return datetime.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
    except Exception:
        return None


def die(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


# ---------------------------------------------------------------- JSON IO (atomic)

def read_json(path, default=None):
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return default
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def _atomic_write(path, data, mode):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=os.path.basename(path) + '.', suffix='.tmp', dir=d)
    try:
        with os.fdopen(fd, mode, **({'encoding': 'utf-8', 'newline': '\n'} if 'b' not in mode else {})) as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        _replace_with_retry(tmp, path)
    except Exception:
        with contextlib.suppress(OSError):
            os.remove(tmp)
        raise


def _replace_with_retry(tmp, path, tries=8):
    """os.replace with a short retry: on Windows a virus scanner or a reader can hold the target for a moment (PermissionError)."""
    for i in range(tries):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if i == tries - 1:
                raise
            time.sleep(0.05 * (i + 1))


def write_text_atomic(path, text):
    _atomic_write(path, text, 'w')


def write_json_atomic(path, obj, indent=2, sort_keys=False):
    write_text_atomic(path, json.dumps(obj, ensure_ascii=False, indent=indent, sort_keys=sort_keys) + '\n')


def append_jsonl(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'a', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(obj, ensure_ascii=False, sort_keys=False) + '\n')
        f.flush()


# ---------------------------------------------------------------- hashing

def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def sha256_json(obj):
    """Hash of the canonical JSON form (sorted keys, no whitespace)."""
    return sha256_bytes(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8'))


# ---------------------------------------------------------------- ids

def is_id(kind, s):
    return isinstance(s, str) and re.fullmatch(ID_PATTERNS[kind], s) is not None


def id_number(code):
    """Trailing integer of a code ('KI-012' -> 12, 'GR-SIM-003' -> 3); 0 if none."""
    m = re.search(r'([0-9]+)$', str(code))
    return int(m.group(1)) if m else 0


def next_code(counters, key, prefix=None, width=3):
    """Allocate the next code from counters[key]; counters is mutated. 'KI' -> 'KI-001', 'GR-SIM' -> 'GR-SIM-001'."""
    counters[key] = int(counters.get(key, 0)) + 1
    return '%s-%0*d' % (prefix or key, width, counters[key])


# ---------------------------------------------------------------- lock

def read_lock(path):
    """Lock content, None if there is no lock. A lock that exists but cannot be read right now (being replaced, scanned) counts as
    fresh and held: never take a lock over because of a transient read failure."""
    for i in range(6):
        if not os.path.exists(path):
            return None
        try:
            return read_json(path)
        except (OSError, ValueError):
            time.sleep(0.05 * (i + 1))
    return {'runId': '?unreadable', 'host': '?', 'pid': 0, 'ts': now_iso()}


def lock_age_minutes(info):
    t = parse_iso((info or {}).get('ts'))
    if not t:
        return 1e9
    return (datetime.datetime.now(datetime.timezone.utc) - t).total_seconds() / 60.0


def acquire_lock(path, run_id, stale_minutes=STALE_LOCK_MINUTES, takeover=False):
    """Create the lock exclusively. Returns (info, tookOver).
    A lock younger than stale_minutes held by another run raises RuntimeError (unless takeover=True forces it).
    A stale lock is taken over (tookOver=True) so the caller can log a 'takeover' event. The same run id re-acquires silently."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    info = {'runId': run_id, 'host': socket.gethostname(), 'pid': os.getpid(), 'ts': now_iso()}
    took = False
    for _ in range(3):
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            cur = read_lock(path)
            if cur and cur.get('runId') == run_id:
                touch_lock(path, run_id)
                return read_lock(path), False
            age = lock_age_minutes(cur)
            if age < stale_minutes and not takeover:
                raise RuntimeError('lock %s is held by %s (host %s, %.1f min old); another session may be running'
                                   % (path, (cur or {}).get('runId'), (cur or {}).get('host'), age))
            with contextlib.suppress(OSError):
                os.remove(path)
            took = True
            continue
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(json.dumps(info, ensure_ascii=False))
            f.flush()
            os.fsync(f.fileno())
        return info, took
    raise RuntimeError('could not acquire lock %s' % path)


def touch_lock(path, run_id):
    """Heartbeat: refresh the timestamp if this run holds the lock."""
    cur = read_lock(path)
    if cur and cur.get('runId') == run_id:
        cur['ts'] = now_iso()
        try:
            write_json_atomic(path, cur, indent=None)
        except OSError:
            return False        # the heartbeat is best effort; a later command refreshes it
        return True
    return False


def release_lock(path, run_id=None, force=False):
    cur = read_lock(path)
    if cur is None and not os.path.exists(path):
        return False
    if force or run_id is None or (cur or {}).get('runId') == run_id:
        with contextlib.suppress(OSError):
            os.remove(path)
        return True
    return False


@contextlib.contextmanager
def locked(path, run_id, stale_minutes=STALE_LOCK_MINUTES, takeover=False):
    info, took = acquire_lock(path, run_id, stale_minutes, takeover)
    try:
        yield info, took
    finally:
        release_lock(path, run_id)


RUN_ID_RE = re.compile(r'^RUN-[0-9]{8}-[0-9]{6}-[A-Za-z0-9_-]+$')


def resolve_run_id(cli_value, agent):
    """(run_id, inherited). A script started inside a run takes that run's id: --run-id first, then the environment variable BA_RUN_ID
    (the runId that `ba_state.py init` prints). Otherwise the script is its own run and gets a fresh id."""
    v = (cli_value or os.environ.get('BA_RUN_ID') or '').strip()
    if v:
        if not RUN_ID_RE.match(v):
            die('bad run id %r (expected RUN-YYYYMMDD-HHMMSS-<agent>, as printed by ba_state.py init)' % v, 2)
        return v, True
    return new_run_id(agent), False


@contextlib.contextmanager
def shared_lock(path, run_id, stale_minutes=STALE_LOCK_MINUTES, takeover=False):
    """Take the lock for this run id. If the same run id already holds it (an enclosing `ba_state.py init`), re-enter it and leave it held
    on exit: the owner of the run releases it. A lock held by another run id is refused (RuntimeError) as before.
    Yields (info, tookOver, reentered)."""
    cur = read_lock(path)
    reentered = bool(cur and cur.get('runId') == run_id)
    info, took = acquire_lock(path, run_id, stale_minutes, takeover)
    try:
        yield info, took, reentered
    finally:
        if not reentered:
            release_lock(path, run_id)


# ---------------------------------------------------------------- self test

def _selftest():
    d = tempfile.mkdtemp(prefix='ba_common_')
    p = os.path.join(d, 'x.json')
    write_json_atomic(p, {'a': [1, 2]})
    assert read_json(p) == {'a': [1, 2]}
    assert sha256_json({'b': 1, 'a': 2}) == sha256_json({'a': 2, 'b': 1})
    c = {}
    assert next_code(c, 'GR-SIM') == 'GR-SIM-001' and next_code(c, 'GR-SIM') == 'GR-SIM-002'
    assert is_id('KI', 'KI-012') and not is_id('KI', 'KI-1') and is_id('GR', 'GR-BLK-001')
    lp = os.path.join(d, 'run.lock')
    acquire_lock(lp, 'RUN-1')
    try:
        acquire_lock(lp, 'RUN-2')
        raise SystemExit('lock not exclusive')
    except RuntimeError:
        pass
    _, took = acquire_lock(lp, 'RUN-2', stale_minutes=0)
    assert took
    assert release_lock(lp, 'RUN-2') and not os.path.exists(lp)
    print('ba_common selftest ok')


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        _selftest()
    else:
        print(__doc__)
