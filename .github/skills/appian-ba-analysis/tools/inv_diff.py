"""Structural diff of two inventory.json files (regression proof).

Usage: python -I inv_diff.py <reference.json> <candidate.json> [--ignore PATTERN ...] [--json out.json] [--examples N]

Prints (1) the length of every top-level register in both files, (2) every difference grouped by path with indices replaced by [] and a
count, with up to N examples (default 2). Lists are compared element by element when both have the same length, otherwise the length
difference is reported; elements of registers whose items have an `id` are matched by id first.
--ignore takes regular expressions matched against the normalized path (e.g. "^\\.qualityGate").
Exit code 0 = no differences after ignoring, 1 = differences.
"""
import sys, os, re, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inv_common as C


def norm(path):
    return re.sub(r'\[[^\]]*\]', '[]', path)


def diff(a, b, path, out):
    if type(a) != type(b):
        out.append((path, 'type %s vs %s' % (type(a).__name__, type(b).__name__), a, b))
    elif isinstance(a, dict):
        for k in a:
            if k not in b:
                out.append((path + '.' + k, 'only in reference', a[k], None))
            else:
                diff(a[k], b[k], path + '.' + k, out)
        for k in b:
            if k not in a:
                out.append((path + '.' + k, 'only in candidate', None, b[k]))
    elif isinstance(a, list):
        if a and b and all(isinstance(x, dict) and 'id' in x for x in a + b):
            ma, mb = {x['id']: x for x in a}, {x['id']: x for x in b}
            for k in ma:
                if k not in mb:
                    out.append(('%s[%s]' % (path, k), 'item only in reference', k, None))
                else:
                    diff(ma[k], mb[k], '%s[%s]' % (path, k), out)
            for k in mb:
                if k not in ma:
                    out.append(('%s[%s]' % (path, k), 'item only in candidate', None, k))
        elif len(a) != len(b):
            out.append((path, 'length %d vs %d' % (len(a), len(b)), None, None))
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                diff(x, y, '%s[%d]' % (path, i), out)
    elif a != b:
        out.append((path, 'value differs', a, b))


def short(v):
    s = json.dumps(v, ensure_ascii=False)
    return s if len(s) <= 110 else s[:107] + '...'


def main():
    args = sys.argv[1:]
    if len(args) < 2:
        print(__doc__)
        return 2
    ref, cand = C.load(args[0]), C.load(args[1])
    ign, i = [], 2
    n_ex = int(args[args.index('--examples') + 1]) if '--examples' in args else 2
    while i < len(args):
        if args[i] == '--ignore':
            ign.append(re.compile(args[i + 1]))
            i += 2
        elif args[i] in ('--json', '--examples'):
            i += 2
        else:
            i += 1
    print('%-24s %10s %10s' % ('register', 'reference', 'candidate'))
    for k in list(ref) + [k for k in cand if k not in ref]:
        la = len(ref[k]) if isinstance(ref.get(k), (list, dict)) else '-'
        lb = len(cand[k]) if isinstance(cand.get(k), (list, dict)) else '-'
        print('%-24s %10s %10s %s' % (k, la, lb, '' if la == lb else '  <-- differs'))
    out = []
    diff(ref, cand, '', out)
    groups = collections.OrderedDict()
    for path, what, x, y in out:
        g = norm(path)
        if any(r.search(g) for r in ign):
            continue
        groups.setdefault((g, what), []).append((path, x, y))
    print('\n%d difference group(s) after --ignore:' % len(groups))
    result = []
    for (g, what), items in groups.items():
        print('  %s: %s  x%d' % (g or '(root)', what, len(items)))
        for path, x, y in items[:n_ex]:
            print('      %s   ref=%s   cand=%s' % (path, short(x), short(y)))
        result.append({'path': g, 'kind': what, 'count': len(items), 'examples': [p for p, _, _ in items[:n_ex]]})
    if '--json' in args:
        C.save({'groups': result}, args[args.index('--json') + 1])
    return 0 if not groups else 1


if __name__ == '__main__':
    sys.exit(main())
