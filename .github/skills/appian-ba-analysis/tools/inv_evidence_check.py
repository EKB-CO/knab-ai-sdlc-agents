"""Evidence check: does what the inventory says about the source really occur in the source?  (The validator checks structure; this checks truth.)

Usage: python -I inv_evidence_check.py <inventory.json> <sourceManifest.json | work dir | export dir> [--manifest <sourceManifest.json>] [--json <out.json>] [--list N]
  The files of an object are found through work/sourceManifest.json (schema 3.0: the inventory no longer stores source.file). The second argument is the
  manifest itself, or a folder that holds it (the work folder), or the extracted export folder when --manifest names the manifest. Manifest paths are
  relative to roots.export (export XML) or roots.mcp (MCP raw responses and SAIL bodies); roots are relative to the manifest folder.

Checks (every finding has a severity):
  ERROR    explicit evidence quote not found in the cited source        businessRules[].evidence, executionPatterns[].evidence, objects[].evidence (when
                                                                        basis.purpose is interpreted): the whole text must occur verbatim; candidateIssues[]
                                                                        and candidateRisks[].evidence: every "double quoted" fragment must occur
           cited object id / source reference that does not resolve      objectId(s), enforcedBy, usedBy, components, ... that are not objects of the inventory
  WARNING  derived assertion not found in the cited objects' source files:
             literal   "double quoted" text in businessRules[].values/location, candidate issue descriptions, state problems and transitions (guard, location)
             token     code-like identifiers (camelCase, snake_case, dotted, a!function) in those fields and in problems[].evidence
             node      process node numbers cited in a location that do not exist in the cited process model
           object source file not found through the manifest
           evidence longer than 200 characters
  INFO     business rules without an `evidence` field (nothing explicit to verify)
Matching: the source text is XML-unescaped and whitespace-normalized; the quote is whitespace-normalized; a quote that only matches with ALL whitespace
removed is reported as "loose" and counted as passed but listed. Nothing is tuned to make an assertion pass: an assertion that is not found is reported.
Exit code 0 = no ERROR findings, 1 = at least one ERROR.
"""
import sys, os, re, json, html, collections
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inv_common as C

STOP = {'true', 'false', 'null', 'not', 'and', 'or', 'in', 'if', 'else'}
ID_KEYS = {'objectId', 'objectIds', 'enforcedBy', 'usedBy', 'writerObjectIds', 'readerObjectIds', 'components'}
QUOTE = re.compile(r'"([^"\n]{2,120})"|“([^”\n]{2,120})”')
TOKEN = re.compile(r'(?<![\w.!])([A-Za-z_][A-Za-z0-9_]*(?:[.!][A-Za-z_][A-Za-z0-9_]*)+|[a-z]+[A-Z][A-Za-z0-9]*|[A-Za-z]+_[A-Za-z0-9_]+)(?![\w])')


def norm(s):
    return re.sub(r'\s+', ' ', s or '').strip()


class Sources:
    """files of an object through sourceManifest.json (keyed by uuid)"""

    def __init__(self, manifest_path, export_root=None):
        self.man = C.load(manifest_path) if manifest_path and os.path.isfile(manifest_path) else {'objects': {}, 'roots': {}}
        base = os.path.dirname(os.path.abspath(manifest_path)) if manifest_path else '.'
        roots = self.man.get('roots') or {}
        self.root = {}
        for k in ('export', 'mcp'):
            r = roots.get(k)
            self.root[k] = (r if os.path.isabs(r) else os.path.normpath(os.path.join(base, r))) if r else None
        if export_root:
            self.root['export'] = export_root
        self.base = base
        self.cache = {}

    def files_of(self, uuid):
        return [f for f in (self.man.get('objects', {}).get(uuid) or {}).get('files', [])]

    def find(self, f):
        kind_root = 'export' if f.get('kind') == 'export-xml' else 'mcp'
        for r in (self.root.get(kind_root), self.base, self.root.get('export'), self.root.get('mcp')):
            if r and os.path.isfile(os.path.join(r, f['path'])):
                return os.path.join(r, f['path'])
        return None

    def text(self, f):
        """(normalized text, spaceless text) or None"""
        key = f['path']
        if key in self.cache:
            return self.cache[key]
        p = self.find(f)
        res = None
        if p:
            try:
                raw = open(p, encoding='utf-8', errors='replace').read()
                for _ in range(2):
                    raw = html.unescape(raw)
                n = norm(raw)
                res = (n, re.sub(r'\s+', '', n))
            except OSError:
                res = None
        self.cache[key] = res
        return res


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__)
        return 2
    inv = C.load(a[0])
    mp = a[a.index('--manifest') + 1] if '--manifest' in a else None
    export_root = None
    if not mp:
        if os.path.isfile(a[1]):
            mp = a[1]
        else:
            for cand in (os.path.join(a[1], 'sourceManifest.json'), os.path.join(a[1], 'work', 'sourceManifest.json'), os.path.join(a[1], '..', 'work', 'sourceManifest.json')):
                if os.path.isfile(cand):
                    mp = cand
                    break
    elif os.path.isdir(a[1]):
        export_root = a[1]
    S = Sources(mp, export_root)
    if not mp:
        print('no sourceManifest.json found for %s: nothing can be resolved to a source file' % a[1])
    out_json = a[a.index('--json') + 1] if '--json' in a else None
    n_list = int(a[a.index('--list') + 1]) if '--list' in a else 25
    objs = inv['objects']
    by_id = {o['id']: o for o in objs}
    rows = []

    def add(register, rid, field, kind, severity, status, text, objects, detail=''):
        rows.append(dict(register=register, id=rid, field=field, kind=kind, severity=severity, status=status, text=text[:200], objectIds=objects, detail=detail))

    nofile = {}

    def texts_for(oids):
        out = []
        for i in oids:
            o = by_id.get(i)
            if not o:
                continue
            got = False
            files = S.files_of(o.get('uuid'))
            for f in files:
                t = S.text(f)
                if t:
                    out.append(t)
                    got = True
            if not got and i not in nofile:
                nofile[i] = (o['name'], ', '.join(f['path'] for f in files) or 'no manifest entry')
        return out

    def find_in(quote, texts):
        q = norm(quote)
        if not q:
            return 'empty'
        for n, _ in texts:
            if q in n:
                return 'verified'
        qs = re.sub(r'\s+', '', q)
        for _, sp in texts:
            if qs in sp:
                return 'loose'
        return 'not-found'

    def check_quote(register, rid, field, text, oids, severity):
        texts = texts_for(oids)
        frags = [f for f in re.split(r'\s*(?:…|\.\.\.)\s*', text) if len(norm(f)) >= 4] or [text]
        if not texts:
            add(register, rid, field, 'quote', severity, 'no-source', text, oids, 'none of the cited objects has a readable source file')
            return
        st = [find_in(f, texts) for f in frags]
        status = 'not-found' if 'not-found' in st else ('loose' if 'loose' in st else 'verified')
        add(register, rid, field, 'quote', severity, status, text, oids, '' if status != 'not-found' else 'fragment not found: ' + next(f for f, s in zip(frags, st) if s == 'not-found')[:80])
        if len(text) > 200:
            add(register, rid, field, 'length', 'WARNING', 'too-long', text, oids, '%d characters (limit 200)' % len(text))

    def check_derived(register, rid, field, text, oids):
        if not text:
            return
        texts = texts_for(oids)
        if not texts:
            return
        for m in QUOTE.finditer(text):
            lit = m.group(1) or m.group(2)
            if len(norm(lit)) < 3:
                continue
            st = find_in(lit, texts)
            add(register, rid, field, 'literal', 'WARNING', 'verified' if st in ('verified', 'loose') else 'not-found', lit, oids)
        for m in TOKEN.finditer(QUOTE.sub(' ', text)):
            tok = m.group(1)
            if tok.lower() in STOP or len(tok) < 4:
                continue
            st = find_in(tok, texts)
            add(register, rid, field, 'token', 'WARNING', 'verified' if st in ('verified', 'loose') else 'not-found', tok, oids)

    def check_nodes(register, rid, field, text, oids):
        pms = [by_id[i] for i in oids if i in by_id and by_id[i]['type'] == 'processModel']
        if not pms or not text:
            return
        have = {str(n.get('id')) for p in pms for n in (p.get('details') or {}).get('nodes', [])}
        cited = set(re.findall(r'\bnodes?\s+(?:"[^"]*"\s*\()?(\d+)', text)) | set(re.findall(r'"[^"]*"\s*\((\d+)\)', text))
        for n in sorted(cited, key=int):
            add(register, rid, field, 'node', 'WARNING', 'verified' if n in have else 'not-found', 'node ' + n, oids, '' if n in have else 'process model has no node with that id')

    def check_location(register, rid, field, text, oids):
        if not text or not oids:
            return
        names = [by_id[i]['name'] for i in oids if i in by_id]
        ok = any(n in text for n in names)
        add(register, rid, field, 'location', 'WARNING', 'verified' if ok else 'not-found', text, oids, '' if ok else 'location names none of the cited objects: ' + ', '.join(names[:3]))

    # ---- 1. references that must resolve
    def walk(o, path, reg):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ID_KEYS:
                    for i in (v if isinstance(v, list) else [v]):
                        if isinstance(i, str) and i.startswith('OBJ-'):
                            add(reg, path, k, 'reference', 'ERROR', 'verified' if i in by_id else 'unresolved', i, [i], '' if i in by_id else 'no such object in the inventory')
                else:
                    walk(v, path, reg)
        elif isinstance(o, list):
            for v in o:
                walk(v, path, reg)
    for reg in ('businessRules', 'candidateIssues', 'candidateRisks', 'stateModels', 'journeys', 'configuration', 'securityMatrix',
                'entryPoints', 'externalInterfaces', 'couplings', 'executionPatterns', 'interfaceFlows', 'plugins'):
        for k, e in enumerate(inv.get(reg, [])):
            walk(e, e.get('id') or '%s[%d]' % (reg, k), reg)
    for e in inv.get('dependencies', []):
        for i in (e['from'], e['to']):
            if i not in by_id:
                add('dependencies', '%s->%s' % (e['from'], e['to']), 'from/to', 'reference', 'ERROR', 'unresolved', i, [i], 'no such object')

    # ---- 2. business rules
    for b in inv.get('businessRules', []):
        oids = b.get('objectIds', [])
        ev = b.get('evidence')
        if ev in (None, '', []):
            add('businessRules', b['id'], 'evidence', 'quote', 'INFO', 'missing', '', oids, 'no evidence field')
        else:
            for item in (ev if isinstance(ev, list) else [ev]):
                q = item.get('quote') if isinstance(item, dict) else item
                ids = [item['objectId']] if isinstance(item, dict) and item.get('objectId') else oids
                if q:
                    check_quote('businessRules', b['id'], 'evidence', q, ids, 'ERROR')
        check_derived('businessRules', b['id'], 'values', b.get('values', ''), oids)
        check_location('businessRules', b['id'], 'location', b.get('location', ''), oids)
        check_derived('businessRules', b['id'], 'location', b.get('location', ''), oids)
        check_nodes('businessRules', b['id'], 'location', b.get('location', ''), oids)

    # ---- 3. state models
    defects = {l['id']: dict(l, objectIds=[c.get('objectId') for c in l.get('components', []) if isinstance(c, dict)]) for l in inv.get('candidateIssues', [])}
    for sm in inv.get('stateModels', []):
        for tr in sm.get('transitions', []):
            oids = tr.get('objectIds', [])
            g = tr.get('guard', '')
            if g and g.lower() not in ('none', 'n/a', '-'):
                check_derived('stateModels', tr['id'], 'guard', g, oids)
            check_derived('stateModels', tr['id'], 'location', tr.get('location', ''), oids)
            check_nodes('stateModels', tr['id'], 'location', tr.get('location', ''), oids)
        for p in sm.get('problems', []):
            oids = defects.get(p.get('issueId'), {}).get('objectIds', [])
            ev = p.get('evidence', '')
            if ev:
                check_derived('stateModels', sm['id'] + ':' + p.get('issueId', ''), 'problems.evidence', ev, oids)
                check_nodes('stateModels', sm['id'] + ':' + p.get('issueId', ''), 'problems.evidence', ev, oids)

    # ---- 4. candidate issues and candidate risks: composite evidence (object, location, short quote) - every quoted fragment is verified
    def composite(register, rid, text, oids):
        quotes = [(m.group(1) or m.group(2)) for m in QUOTE.finditer(text or '')]
        for q in quotes:
            if len(norm(q)) >= 3:
                check_quote(register, rid, 'evidence', q, oids, 'ERROR')
        if len(text or '') > 200:
            add(register, rid, 'evidence', 'length', 'WARNING', 'too-long', text, oids, '%d characters (limit 200)' % len(text))
        if not quotes:
            check_derived(register, rid, 'evidence', text, oids)
    for l in inv.get('candidateIssues', []):
        oids = [c.get('objectId') for c in l.get('components', []) if isinstance(c, dict)]
        composite('candidateIssues', l['id'], l.get('evidence', ''), oids)
        check_derived('candidateIssues', l['id'], 'description', l.get('description', ''), oids)
    for l in inv.get('candidateRisks', []):
        oids = [c.get('objectId') for c in l.get('components', []) if isinstance(c, dict)]
        composite('candidateRisks', l['id'], l.get('evidence', ''), oids)

    # ---- 4b. execution patterns and interpreted object purposes: the evidence is one verbatim quote
    for e in inv.get('executionPatterns', []):
        if e.get('evidence'):
            check_quote('executionPatterns', e['id'], 'evidence', e['evidence'], e.get('objectIds', []), 'ERROR')
    for o in objs:
        if (o.get('basis') or {}).get('purpose') == 'interpreted' and o.get('evidence'):
            check_quote('objects', o['id'], 'evidence', o['evidence'], [o['id']], 'ERROR')

    # ---- 5. source files of cited objects
    for i, (name, f) in sorted(nofile.items()):
        add('objects', i, 'sourceManifest', 'source-file', 'WARNING', 'no-source', name, [i], 'no readable source file through the manifest: %s' % f)

    # ---- report
    def rate(sel):
        done = [r for r in sel if r['status'] in ('verified', 'loose', 'not-found', 'unresolved', 'no-source', 'too-long')]
        ok = [r for r in done if r['status'] in ('verified', 'loose')]
        return len(ok), len(done)
    print('Evidence check: %s  (manifest %s)' % (a[0], mp))
    print('%-34s %8s %8s %8s' % ('assertion type (severity on failure)', 'checked', 'passed', 'rate'))
    summary = {}
    for kind, sev in (('quote', 'ERROR'), ('reference', 'ERROR'), ('literal', 'WARNING'), ('token', 'WARNING'), ('location', 'WARNING'), ('node', 'WARNING'), ('length', 'WARNING'), ('source-file', 'WARNING')):
        ok, n = rate([r for r in rows if r['kind'] == kind])
        summary[kind] = {'checked': n, 'passed': ok}
        print('%-34s %8d %8d %8s' % ('%s (%s)' % (kind, sev), n, ok, ('%.1f%%' % (100.0 * ok / n)) if n else 'n/a'))
    ok, n = rate([r for r in rows if r['kind'] in ('literal', 'token', 'location', 'node')])
    print('%-34s %8d %8d %8s' % ('all derived assertions', n, ok, ('%.1f%%' % (100.0 * ok / n)) if n else 'n/a'))
    miss = [r for r in rows if r['status'] == 'missing']
    print('business rules without explicit evidence: %d of %d' % (len(miss), len(inv.get('businessRules', []))))
    loose = [r for r in rows if r['status'] == 'loose']
    if loose:
        print('matched only with whitespace removed (loose): %d' % len(loose))
    errors = [r for r in rows if r['severity'] == 'ERROR' and r['status'] not in ('verified', 'loose')]
    warns = [r for r in rows if r['severity'] == 'WARNING' and r['status'] not in ('verified', 'loose')]
    print('\nERROR findings: %d    WARNING findings: %d    INFO: %d' % (len(errors), len(warns), len(miss)))
    for sev, lst in (('ERROR', errors), ('WARNING', warns)):
        by_reg = collections.Counter((r['register'], r['kind']) for r in lst)
        for (reg, kind), c in sorted(by_reg.items()):
            print('  %s %s/%s: %d' % (sev, reg, kind, c))
        for r in lst[:n_list]:
            print('    [%s] %s %s.%s %s "%s" %s' % (sev, r['id'], r['register'], r['field'], r['status'], r['text'][:70], ('- ' + r['detail']) if r['detail'] else ''))
        if len(lst) > n_list:
            print('    ... %d more (see --json)' % (len(lst) - n_list))
    if out_json:
        C.save({'inventory': a[0], 'summary': summary, 'errors': len(errors), 'warnings': len(warns), 'info': len(miss), 'findings': rows}, out_json)
        print('details written to', out_json)
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
