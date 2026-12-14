#!/usr/bin/env python3
"""Sets the mechanical classification fields of pass1 objects before the merge (no model, no application names).

Usage: python -I inv_subkind.py <work dir with pass1*.json> <parsed.json> --capture <MCP capture dir> [--export <export dir>]

* expression rules: `subtype` = queryOnly (queries a record type or entity and has no branching), decision-like (if / match / choose present)
  or calculation (otherwise). Deduced from the source text, so `basis.subtype` is set to `interpreted` (3.0: no `subKind` field, no '(inferred)' suffix).
* rule folders and process model folders: `subtype` = rule folder | process model folder (from the object type).
* robotic tasks: `subtype` = n/a.
* documents: `subtype` = 'image' (`basis.subtype` = interpreted) when the name says logo, icon, image or similar; otherwise left empty (the subtype
  script writes UNKNOWN and a candidate issue must name them).
Only fields that are empty are written; the files are updated in place and a summary is printed.
"""
import sys, os, re, json, glob, collections
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inv_src import load_sail, strip_comments, strip_strings  # noqa: E402

QUERY = re.compile(r'(?i)\ba!queryRecordType\w*|\ba!queryEntity|\bqueryrecord\w*|\bquery\w*\s*\(')
BRANCH = re.compile(r'(?<![A-Za-z0-9_!])(?:a!)?(if|match|choose)\s*\(')
IMG = re.compile(r'(?i)\b(logo|icon|image|undraw|photo|picture|banner|png|jpg|jpeg|svg)\b')


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__); return 2
    roots = {}
    for i, x in enumerate(a):
        if x == '--capture': roots['capture'] = a[i + 1]
        if x == '--export': roots['export'] = a[i + 1]
    j = json.load(open(a[1], encoding='utf-8'))
    byuuid = j['objects']
    c = collections.Counter()
    for f in sorted(glob.glob(os.path.join(a[0], 'pass1*.json'))):
        d = json.load(open(f, encoding='utf-8'))
        for o in d.get('objects', []):
            t = o.get('type')
            po = byuuid.get(o['uuid'], {})
            if t == 'expressionRule' and not o.get('subtype'):
                txt = strip_strings(strip_comments(load_sail(po, roots))) if po else ''
                o['subtype'] = 'queryOnly' if (QUERY.search(txt) and not BRANCH.search(txt)) else ('decision-like' if BRANCH.search(txt) else 'calculation')
                o.setdefault('basis', {})['subtype'] = 'interpreted'
                c['expressionRule ' + o['subtype']] += 1
            elif t == 'rulesFolder' and not o.get('subtype'):
                o['subtype'] = 'rule folder'; c['rule folder'] += 1
            elif t == 'processModelFolder' and not o.get('subtype'):
                o['subtype'] = 'process model folder'; c['process model folder'] += 1
            elif t == 'robotTask' and not o.get('subtype'):
                o['subtype'] = 'n/a'; c['robotTask n/a'] += 1
            elif t == 'document' and not o.get('subtype') and IMG.search(o.get('name', '')):
                o['subtype'] = 'image'; o.setdefault('basis', {})['subtype'] = 'interpreted'; c['document image'] += 1
        import inv_common as C
        C.save(d, f)
    print(dict(c))
    return 0


if __name__ == '__main__':
    sys.exit(main())
