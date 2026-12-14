#!/usr/bin/env python3
"""Reduce step for script-fetched raw Appian responses (generic, no application names).

Usage: python -I inv_mcp_reduce.py <raw dir from mcp_fetch.py> <capture dir>

Reads <raw dir>/fetch-log.json and each fetched file; writes the capture folder
that inv_mcp_normalize.py reads (raw/<kind>/<id>.json, expr/<name>.sail,
manifest.json). The raw dir is never modified: it stays the evidence.

Only provably lossless reductions are applied:
  * SAIL body (`expression`) moves to expr/<name>.sail; the JSON keeps expressionFilePath.
  * localized maps: slots whose text is empty are dropped; every non-empty slot is kept.
    The empty locales are reported once (reduce-report.json), not per object.
  * a map whose filled slots all hold the same text becomes {"$same": text, "$locales": [...]} (reversible:
    the locale list is kept; inv_mcp_normalize.py reads both forms).
  * getObjectDependents rows: exact duplicates removed, rows sorted by (type, name, uuid).
  * compact JSON serialization (no insignificant whitespace).
Anything else is left untouched. reduce-report.json records bytes before/after per kind.
"""
import sys, os, re, json, collections
sys.dont_write_bytecode = True

KIND_TOOL = {'interface': 'getInterface', 'expressionRule': 'getExpressionRule', 'constant': 'getConstant',
             'integration': 'getIntegration', 'processModel': 'getProcessModel', 'recordType': 'getRecordType',
             'dependents': 'getObjectDependents', 'processModelNodes': 'listProcessModelNodes', 'recordTypeActions': 'listRecordTypeActions',
             'recordTypeViews': 'listRecordTypeViews', 'recordTypeUserFilters': 'listRecordTypeUserFilters',
             'recordEventsConfig': 'getRecordEventsConfig', 'folder': 'getFolder', 'folderContents': 'listFolderContents',
             'security': 'getObjectSecurity', 'versions': 'listObjectVersions', 'application': 'getApplication',
             'connectedSystem': 'getConnectedSystem', 'group': 'getGroup', 'groupMembers': 'listGroupMembers'}
ARG_KEY = {'application': 'appUuid', 'processModelNodes': 'processModelUuid'}
LOCALE = re.compile(r'^[a-z]{2,3}(_[A-Z]{2})?$')
SAFE = re.compile(r'[^A-Za-z0-9._-]+')


def is_locale_map(o):
    return isinstance(o, dict) and len(o) >= 5 and all(LOCALE.match(k) for k in o) and all(isinstance(v, str) for v in o.values())


def reduce_locales(o, stats):
    if is_locale_map(o):
        kept = {k: v for k, v in o.items() if v.strip()}
        if len(kept) >= 2 and len(set(kept.values())) == 1:
            # same text in every filled locale (platform defaults): store once, keep the locale list (reversible)
            stats['same_maps'] += 1
            return {'$same': next(iter(kept.values())), '$locales': sorted(kept)}
        for k, v in o.items():
            (stats['filled'] if v.strip() else stats['empty']).add(k)
        stats['maps'] += 1
        return kept or {'en_US': ''}
    if isinstance(o, dict):
        return {k: reduce_locales(v, stats) for k, v in o.items()}
    if isinstance(o, list):
        return [reduce_locales(x, stats) for x in o]
    return o


def dedupe_dependents(j, stats):
    rows = j.get('dependents')
    if not isinstance(rows, list):
        return j
    seen, out = set(), []
    for r in rows:
        k = json.dumps(r, sort_keys=True)
        if k not in seen:
            seen.add(k); out.append(r)
    stats['dep_rows_in'] += len(rows); stats['dep_rows_out'] += len(out)
    out.sort(key=lambda r: (str(r.get('type')), str(r.get('name')), str(r.get('uuid'))))
    j['dependents'] = out
    return j


def main():
    if len(sys.argv) != 3:
        print(__doc__); return 2
    src, cap = sys.argv[1], sys.argv[2]
    log = json.load(open(os.path.join(src, 'fetch-log.json'), encoding='utf-8'))
    mpath = os.path.join(cap, 'manifest.json')
    man = json.load(open(mpath, encoding='utf-8')) if os.path.exists(mpath) else {'calls': []}
    by_file = {c['file']: c for c in man['calls']}
    seq = max([c.get('seq', 0) for c in man['calls']] or [0])
    stats = {'filled': set(), 'empty': set(), 'maps': 0, 'dep_rows_in': 0, 'dep_rows_out': 0, 'same_maps': 0}
    per_kind = collections.defaultdict(lambda: [0, 0])
    used_expr = set()
    for x in log:
        name = x['name']; kind = name.split('/')[0]
        sp = os.path.join(src, name + '.json')
        data = open(sp, 'rb').read()
        rel = 'raw/%s.json' % name
        entry = by_file.get(rel)
        if entry is None:
            seq += 1
            entry = {'tool': KIND_TOOL.get(kind, 'UNKNOWN'), 'args': {ARG_KEY.get(kind, 'uuid'): name.split('/', 1)[1]}, 'file': rel,
                     'expr': None, 'ok': bool(x['ok']), 'error': None if x['ok'] else 'HTTP %s' % x['status'], 'note': 'script fetch', 'seq': seq}
            man['calls'].append(entry); by_file[rel] = entry
        if not x['ok']:
            entry['ok'] = False; entry['error'] = 'HTTP %s' % x.get('status')
            op = os.path.join(cap, rel.replace('/', os.sep)); os.makedirs(os.path.dirname(op), exist_ok=True)
            open(op, 'wb').write(data)  # the error text stays as evidence
            continue
        j = json.loads(data)
        if isinstance(j, dict) and isinstance(j.get('expression'), str):
            nm = SAFE.sub('_', str(j.get('name') or name.split('/', 1)[1]))
            ep = 'expr/%s.sail' % nm
            while ep in used_expr:
                ep = ep[:-5] + '_' + name.split('/', 1)[1][-6:] + '.sail'
            used_expr.add(ep)
            os.makedirs(os.path.join(cap, 'expr'), exist_ok=True)
            with open(os.path.join(cap, ep), 'w', encoding='utf-8', newline='') as f:
                f.write(j.pop('expression'))
            j['expressionFilePath'] = ep
            entry['expr'] = ep; entry.setdefault('args', {})['expressionFilePath'] = ep
            entry['exprBytes'] = os.path.getsize(os.path.join(cap, ep))
        j = reduce_locales(j, stats)
        if kind == 'dependents':
            j = dedupe_dependents(j, stats)
        out = json.dumps(j, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
        op = os.path.join(cap, rel.replace('/', os.sep))
        os.makedirs(os.path.dirname(op), exist_ok=True)
        open(op, 'wb').write(out)
        entry['ok'] = True; entry['error'] = None; entry['bytes'] = len(out)
        per_kind[kind][0] += len(data); per_kind[kind][1] += len(out) + entry.get('exprBytes', 0)
    man['calls'].sort(key=lambda c: c.get('seq', 0))
    json.dump(man, open(mpath, 'w', encoding='utf-8'), indent=1)
    rep = {'perKind(bytes rawFetched -> reduced+exprFiles)': {k: v for k, v in per_kind.items()},
           'localeMaps': stats['maps'], 'mapsSameTextInAllFilledLocales': stats['same_maps'], 'localesWithText': sorted(stats['filled']),
           'localesAlwaysEmpty': sorted(stats['empty'] - stats['filled']),
           'dependentsRows': [stats['dep_rows_in'], stats['dep_rows_out']]}
    json.dump(rep, open(os.path.join(cap, 'reduce-report.json'), 'w', encoding='utf-8'), indent=1)
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
