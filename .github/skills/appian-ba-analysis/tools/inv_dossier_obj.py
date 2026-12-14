#!/usr/bin/env python3
"""Dossier for batches of rules (interfaces and expression rules), record types and other single objects (no model, no judgement).

Usage: python -I inv_dossier_obj.py <parsed.json> <detect.json> <skeleton-pass1.json> <capture dir> <out dossier.json> --uuids u1,u2,...
       [--max-source 30000]

Per object: ids, description, inputs, the full SAIL text (rules; capped, with a flag when cut), record type parts (fields, relationships,
actions, views, user filters, security rules), references (OBJ id, kind, constant values masked), distinct dependents (who uses it),
detector candidates, and two lists that the checker enforces (inv_check_pass.py --dossier):
  reviewItems       what must be accounted for in the register itemCoverage: every detector candidate id (BRC-, DFC-) and, for record types,
                    every action, view, relationship, user filter and security rule
  patternCandidates what must be accounted for in the register patternCoverage: loops, batches, timers, refresh intervals, time reads,
                    process starts and writes found in the text
Nothing is judged or dropped. Quotes can be checked against the capture, which the dossier names.
"""
import sys, os, re, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inv_src import load_sail, squash, line_of  # noqa: E402

PAT = [('loop', r'(?i)\b(?:a!)?(forEach|apply|reduce|filter)\s*\('), ('batch-or-paging', r'(?i)\b(batchSize|pageSize|startIndex|fetchTotalCount)\b'),
       ('time-dependence', r'(?i)\b(now|today|a!subtractDateTime|a!addDateTime)\s*\(|pp!timezone'),
       ('refresh', r'(?i)\b(refreshInterval|refreshAfter|refreshAlways|refreshOnVarChange|refreshOnReferencedVarChange|loadDataAsync|asyncVariable)\b'),
       ('process-start', r'(?i)\b(?:a!)?startProcess\b'), ('write-or-delete', r'(?i)\b(?:a!)?(writeToDataStoreEntity|writeToMultipleDataStoreEntities|deleteFromDataStoreEntities|writeRecords|deleteRecords|writeTo)\b'),
       ('email', r'(?i)\bsendEmail\b'), ('integration-call', r'(?i)\b(callIntegration|a!httpQuery|integration!)')]


def rj(cap, rel):
    p = os.path.join(cap, rel.replace('/', os.sep))
    try:
        return json.load(open(p, encoding='utf-8')) if os.path.getsize(p) else None
    except Exception:
        return None


def main():
    a = sys.argv[1:]
    if len(a) < 5 or '--uuids' not in a:
        print(__doc__); return 2
    parsed, detect, skel, cap, out = a[:5]
    maxsrc = int(a[a.index('--max-source') + 1]) if '--max-source' in a else 30000
    uuids = a[a.index('--uuids') + 1].split(',')
    j = json.load(open(parsed, encoding='utf-8'))
    det = json.load(open(detect, encoding='utf-8'))
    obj_id = {o['uuid']: o['id'] for o in json.load(open(skel, encoding='utf-8'))['objects']}
    objs = j['objects']
    roots = {'capture': cap}
    refs_by_src = collections.defaultdict(list)
    for e in j['edges']:
        refs_by_src[e['src']].append(e)
    dossier = {'about': 'dossier of one batch of objects; ids are the OBJ ids of the skeleton', 'kind': 'objects', 'objects': [], 'idMap': {}}
    used = set()
    for u in uuids:
        o = objs[u]
        ex = o.get('extra') or {}
        d = {'id': obj_id.get(u), 'uuid': u, 'name': o['name'], 'kind': o['kind'], 'mcpType': ex.get('mcpType'), 'description': o.get('description'),
             'folder': o.get('parent'), 'source': {'file': o.get('file'), 'appianVersion': o.get('appianVersion') or ex.get('appianVersion'), 'versionId': o.get('versionId') or ex.get('versionId')},
             'inputs': o.get('inputs')}
        if o['kind'] in ('outboundIntegration', 'connectedSystem', 'constant', 'folder', 'rulesFolder', 'processModelFolder', 'application'):
            d['extra'] = {k: v for k, v in ex.items() if k not in ('origin', 'appianVersion', 'mcpCall', 'mcpType', 'versionId')}
            if o['kind'] == 'constant':
                d['value'] = '***MASKED***' if ex.get('valueMasked') else (o.get('const_values') or [])[:60]
        text = load_sail(o, roots) if o['kind'] == 'rule' else ''
        if text:
            d['sourceChars'] = len(text)
            d['source_text'] = text[:maxsrc]
            d['sourceTruncated'] = len(text) > maxsrc
        items = [{'id': c['id'], 'kind': 'detector-' + c['family'], 'text': c['quote'][:140]} for c in det['businessRuleCandidates'] + det['defectCandidates'] if c['objectUuid'] == u]
        pats = []
        for kind, rx in PAT:
            ms = list(re.finditer(rx, text)) if text else []
            if ms:
                pats.append({'id': 'PCD-%s-%d' % (d['id'], len(pats) + 1), 'kind': kind, 'node': None,
                             'why': '%s: %d occurrence(s), first at line %d: %s' % (kind, len(ms), line_of(text, ms[0].start()), squash(text[ms[0].start():ms[0].start() + 90], 90))})
        if o['kind'] == 'recordType':
            r = rj(cap, 'raw/recordType/%s.json' % u) or {}
            rec = {'sourceType': r.get('sourceType'), 'dataSource': ex.get('dataSource'), 'titleExpression': r.get('titleExpression'),
                   'fields': [{'name': f.get('name'), 'type': f.get('type'), 'column': f.get('column'), 'id': f.get('isRecordId'), 'unique': f.get('isUnique'), 'custom': f.get('custom')}
                              for f in (ex.get('fields') or r.get('fields') or [])],
                   'relationships': [{'name': x.get('name'), 'type': x.get('type'), 'target': x.get('targetName'), 'update': x.get('updateBehavior')} for x in (ex.get('relationships') or r.get('relationships') or [])],
                   'actions': ex.get('recordActions'), 'relatedActions': ex.get('relatedActions'), 'securityRules': r.get('securityRules'),
                   'views': rj(cap, 'raw/recordTypeViews/%s.json' % u), 'userFilters': rj(cap, 'raw/recordTypeUserFilters/%s.json' % u),
                   'events': ex.get('events'), 'detailView': ex.get('detailView')}
            d['record'] = rec
            n = 0
            for kind, lst in (('relationship', rec['relationships']), ('action', (rec['actions'] or []) + (rec['relatedActions'] or [])), ('view', rec['views'] or []),
                              ('user-filter', rec['userFilters'] or []), ('security-rule', rec['securityRules'] or [])):
                for x in lst:
                    n += 1
                    items.append({'id': 'RI-%s-%d' % (d['id'], n), 'kind': kind, 'text': squash(json.dumps(x, ensure_ascii=False), 140)})
        d['reviewItems'] = items
        d['patternCandidates'] = pats
        dep = rj(cap, 'raw/dependents/%s.json' % u) or {}
        seen = {}
        for r in dep.get('dependents') or []:
            k = (r.get('uuid'), r.get('type'))
            seen.setdefault(k, {'uuid': r.get('uuid'), 'type': r.get('type'), 'name': r.get('name'), 'breadcrumbs': []})
            if len(seen[k]['breadcrumbs']) < 2:
                seen[k]['breadcrumbs'].append(r.get('breadcrumb'))
        d['dependents'] = list(seen.values())[:60]
        d['dependentsTotal'] = len(seen)
        refs = {}
        for e in refs_by_src.get(u, []):
            t = e['tgt']
            if t in refs:
                continue
            to = objs.get(t, {})
            r = {'uuid': t, 'id': obj_id.get(t), 'name': e.get('tgtName') or to.get('name'), 'kind': to.get('kind'), 'context': squash(e.get('context'), 70)}
            if to.get('kind') == 'constant':
                r['value'] = '***MASKED***' if (to.get('extra') or {}).get('valueMasked') else (to.get('const_values') or [])[:60]
            refs[t] = r
            used.add(t)
        d['references'] = list(refs.values())
        d['gaps'] = [g for g in j.get('mcpGaps', []) if g.get('object') == o['name']][:8]
        used.add(u)
        dossier['objects'].append(d)
    for u in used:
        dossier['idMap'][u] = {'id': obj_id.get(u), 'name': (objs.get(u) or {}).get('name'), 'kind': (objs.get(u) or {}).get('kind')}
    json.dump(dossier, open(out, 'w', encoding='utf-8'), indent=0, ensure_ascii=False)
    print('objects %d, bytes %d, review items %d, pattern candidates %d' % (len(dossier['objects']), os.path.getsize(out),
          sum(len(x['reviewItems']) for x in dossier['objects']), sum(len(x['patternCandidates']) for x in dossier['objects'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
