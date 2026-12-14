#!/usr/bin/env python3
"""Per-object fact sheets ("briefs") so the model can read ~1 KB per object instead of the full source (no model, no judgement).

Usage: python -I inv_brief.py <parsed.json> <detect.json> <out briefs.json> [--capture <dir>] [--export <dir>]
          [--offset N] [--limit M]

A brief holds only mechanical facts: kind, inputs, what the object references (resolved names), system functions used,
side-effect functions, the detector candidates that sit on it (quotes), and for process models a compact node table.
Each brief names its source file, so the agent can open the full source for one object when the brief is not enough.
`candidates.rules` points at possible business rules; `candidates.defects` points at possible Defect Candidates (the key name is kept so existing
briefs and the dossier stay compatible). A pointer is not a finding: the agent confirms it as a candidate issue (type Defect Candidate, source
suspicious-behavior, with evidence) or dismisses it with a reason. Nothing here is graded: no confidence, risk or impact value is produced.
`triage` = low | medium | high logic weight (rule of thumb from size, conditions, writes, nodes); the agent decides how
much to read: low -> brief only, medium -> brief + quoted candidates, high -> brief, then the source.
Also writes a size summary (source characters vs brief characters) so the saving in reading volume is measured, not guessed.

With --offset and --limit, only a slice of objects is processed. This is used by the Coordinator to generate
briefs per batch, reducing memory and I/O for large applications.
"""
import sys, os, re, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inv_src import load_sail, squash  # noqa: E402

WRITE_FN = re.compile(r'(writeToDataStoreEntity|writeToMultipleDataStoreEntities|deleteFromDataStoreEntities|writeRecords|deleteRecords|startProcess|completeTask|sendEmail|syncRecords|updateConstant)')


def source_size(o, roots, sail):
    if sail:
        return len(sail)
    f = (o.get('file') or '').split(';')[0]
    for key in ('export', 'capture'):
        if roots.get(key) and f:
            p = os.path.join(roots[key], f.replace('/', os.sep))
            if os.path.exists(p):
                return os.path.getsize(p)
    return 0


def pm_table(pm):
    rows = []
    for nid, n in (pm.get('nodes') or {}).items():
        ex = [e.get('expr') for e in (n.get('exprs') or []) if e.get('expr')]
        rows.append({'id': nid, 'cls': n.get('cls'), 'name': n.get('name'),
                     'expr': [squash(x, 90) for x in ex[:3]],
                     'to': ['%s%s' % (f.get('to'), ('[' + f['label'] + ']') if f.get('label') else '') for f in (n.get('flows') or [])]})
    return rows


def main():
    a = sys.argv[1:]
    if len(a) < 3:
        print(__doc__); return 2
    roots = {}
    offset = 0
    limit = None
    i = 0
    while i < len(a):
        if a[i] == '--capture': roots['capture'] = a[i + 1]; i += 2; continue
        if a[i] == '--export': roots['export'] = a[i + 1]; i += 2; continue
        if a[i] == '--offset': offset = int(a[i + 1]); i += 2; continue
        if a[i] == '--limit': limit = int(a[i + 1]); i += 2; continue
        i += 1
    j = json.load(open(a[0], encoding='utf-8'))
    det = json.load(open(a[1], encoding='utf-8'))
    objs, pms = j['objects'], j['processModels']
    refs = collections.defaultdict(set)
    for e in j['edges']:
        refs[e['src']].add(e.get('tgtName') or e['tgt'])
    cand = collections.defaultdict(lambda: {'rules': [], 'defects': []})
    for c in det['businessRuleCandidates']:
        cand[c['objectUuid']]['rules'].append({'id': c['id'], 'family': c['family'], 'at': c['location'], 'quote': c['quote']})
    for c in det['defectCandidates']:
        cand[c['objectUuid']]['defects'].append({'id': c['id'], 'family': c['family'], 'at': c['location'], 'quote': c['quote']})
    briefs, tot_src, tot_brief = {}, 0, 0
    tri = collections.Counter()
    # Apply offset/limit to the sorted object list for chunked processing
    obj_items = list(objs.items())
    if limit is not None:
        obj_items = obj_items[offset:offset + limit]
    elif offset > 0:
        obj_items = obj_items[offset:]
    for u, o in obj_items:
        sail = load_sail(o, roots) if o['kind'] == 'rule' else ''
        fb = j['functionByObj'].get(u) or {}
        funcs = sorted(fb, key=lambda k: -fb[k])
        b = {'uuid': u, 'name': o['name'], 'kind': o['kind'], 'file': o.get('file'),
             'description': squash(o.get('description'), 160),
             'references': sorted(refs.get(u, []))[:40],
             'systemFunctions': {k: fb[k] for k in funcs[:12]},
             'writes': sorted(set(WRITE_FN.findall(sail))) if sail else [],
             'candidates': cand.get(u, {'rules': [], 'defects': []})}
        if o['kind'] == 'rule':
            b['inputs'] = [i.get('name') for i in (o.get('inputs') or []) if isinstance(i, dict)] or None
            b['sourceChars'] = len(sail)
        if u in pms:
            b['nodes'] = pm_table(pms[u]); b['variables'] = [v['name'] for v in pms[u].get('pvs', [])]
        ex = o.get('extra') or {}
        for k in ('recordActions', 'relatedActions', 'relationships', 'fields'):
            if isinstance(ex.get(k), list):
                b['count_' + k] = len(ex[k])
        if o['kind'] == 'constant':
            b['value'] = ex.get('valueMasked') and '***MASKED***' or (o.get('const_values') or [])[:3]
        # triage
        w = 0
        w += len(b['candidates']['rules']) + 3 * len(b['candidates']['defects'])
        w += 2 * len(b['writes']) + (len(b.get('nodes') or []) // 6)
        w += (b.get('sourceChars') or 0) // 2500
        b['triage'] = 'low' if (w <= 2 and o['kind'] in ('constant', 'document', 'folder', 'rulesFolder', 'processModelFolder', 'group', 'connectedSystem', 'application', 'communityKnowledgeCenter')) or w == 0 else ('high' if w >= 10 else 'medium')
        tri[b['triage']] += 1
        briefs[u] = b
        ss = source_size(o, roots, sail)
        tot_src += ss
        tot_brief += len(json.dumps(b, separators=(',', ':'), default=str))
    res = {'summary': {'objects': len(briefs), 'triage': dict(tri), 'sourceChars': tot_src, 'briefChars': tot_brief,
                       'briefShareOfSource': round(tot_brief / tot_src, 3) if tot_src else None,
                       'note': 'source = rule text or the object file; briefs omit the text and keep mechanical facts, quotes and a pointer to the file'},
           'briefs': briefs}
    # Add sourceTokens estimate to each brief (rough heuristic: chars / 4 for English, rounded up)
    for u, b in briefs.items():
        sc = b.get('sourceChars', 0) or (source_size(objs[u], roots, load_sail(objs[u], roots)) if u in objs else 0)
        b['sourceTokens'] = max(1, (sc + 3) // 4) if sc > 0 else 0
    json.dump(res, open(a[2], 'w', encoding='utf-8'), indent=1, default=str)
    print(json.dumps(res['summary']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
