#!/usr/bin/env python3
"""Builds one dossier file per batch so an analysis subagent reads a single file instead of exploring the capture (no model, no judgement).

Usage: python -I inv_dossier.py <parsed.json> <detect.json> <skeleton-pass1.json> <capture dir> <out dossier.json> --kind processModel [--uuids u1,u2,...]
          [--max-tokens N]

Currently supported batch kind: processModel. A dossier holds, for every object of the batch, all mechanical facts needed to write
the pass files: ids, description, variables, lanes, a node table with the full expressions (each capped), flows with labels,
assignees, timers, start form, record actions that start the model, distinct dependents, referenced objects (OBJ id, kind,
constant values masked, first lines of referenced rules), the detector candidates (BRC / DFC ids with quotes) and the recorded
gaps. The dossier names the source files, so a quote can still be checked against the capture. Nothing is judged or dropped.

With --max-tokens N (default: 80000), the dossier auto-splits if the estimated token count exceeds N.
Split dossiers are written as <out dir>/dossier-<batch>_part<N>.json with a manifest file listing all parts.
"""
import sys, os, re, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inv_src import load_sail, squash  # noqa: E402

CAP = 700


def rj(cap, rel):
    p = os.path.join(cap, rel.replace('/', os.sep))
    try:
        return json.load(open(p, encoding='utf-8')) if os.path.getsize(p) else None
    except Exception:
        return None


def main():
    a = sys.argv[1:]
    if len(a) < 5 or '--kind' not in a:
        print(__doc__); return 2
    parsed, detect, skel, cap, out = a[:5]
    kind = a[a.index('--kind') + 1]
    max_tokens = int(a[a.index('--max-tokens') + 1]) if '--max-tokens' in a else 80000
    if kind != 'processModel':
        print('only --kind processModel is implemented'); return 2
    j = json.load(open(parsed, encoding='utf-8'))
    det = json.load(open(detect, encoding='utf-8'))
    sk = json.load(open(skel, encoding='utf-8'))['objects']
    obj_id = {o['uuid']: o['id'] for o in sk}
    objs = j['objects']
    uuids = a[a.index('--uuids') + 1].split(',') if '--uuids' in a else list(j['processModels'])
    roots = {'capture': cap}
    starters = collections.defaultdict(list)
    for u, o in objs.items():
        for k in ('recordActions', 'relatedActions'):
            for ra in (o.get('extra') or {}).get(k) or []:
                if ra.get('processModelUuid'):
                    starters[ra['processModelUuid']].append(dict({'recordType': o['name'], 'recordTypeId': obj_id.get(u), 'list': k},
                                                                 **{kk: vv for kk, vv in ra.items() if kk not in ('uuid', 'icon', 'dialogWidth', 'dialogHeight', 'processModelUuid') and vv not in (None, '', {})}))
    refs_by_src = collections.defaultdict(list)
    for e in j['edges']:
        refs_by_src[e['src']].append(e)
    dossier = {'about': 'dossier of one batch; objects keyed by uuid; ids are the OBJ ids of the skeleton', 'kind': kind, 'models': [], 'idMap': {}}
    used_ids = set()
    for u in uuids:
        pm = j['processModels'][u]
        o = objs.get(u, {})
        m = {'id': obj_id.get(u), 'uuid': u, 'name': pm['name'], 'description': pm.get('desc'), 'folder': pm.get('folder'),
             'source': {'file': o.get('file'), 'appianVersion': o.get('appianVersion') or (o.get('extra') or {}).get('appianVersion'), 'versionId': o.get('versionId') or (o.get('extra') or {}).get('versionId')},
             'variables': pm.get('pvs'), 'lanes': pm.get('lanes'),
             'startForm': (rj(cap, 'raw/processModel/%s.json' % u) or {}).get('startForm'),
             'startedBy': starters.get(u, []), 'nodes': []}
        for nid, n in pm['nodes'].items():
            m['nodes'].append({'id': nid, 'cls': n.get('cls'), 'name': n.get('name'), 'lane': n.get('lane'),
                               'exprs': [{'param': e.get('param'), 'expr': squash(e.get('expr'), CAP) or None, 'value': e.get('value') or None, 'ref': e.get('ref') or None}
                                         for e in (n.get('exprs') or []) if (e.get('expr') or e.get('value') or e.get('ref'))],
                               'outputs': n.get('outputs'), 'flows': n.get('flows'), 'assignees': n.get('assignees'), 'form': n.get('form'),
                               'timers': n.get('timers'), 'decision': n.get('decision'), 'assignment': n.get('assignment')})
        m['reviewNodes'] = [x['id'] for x in m['nodes'] if x['exprs'] or x['assignees'] or x['form'] or x['timers'] or x['decision'] or x['assignment']
                            or (x['outputs'] or []) or x['cls'] in ('XOR', 'OR', 'AND', 'Complex')]
        dep = rj(cap, 'raw/dependents/%s.json' % u) or {}
        seen = {}
        for r in dep.get('dependents') or []:
            seen.setdefault((r.get('uuid'), r.get('type')), {'uuid': r.get('uuid'), 'type': r.get('type'), 'name': r.get('name'), 'breadcrumbs': []})
            if len(seen[(r.get('uuid'), r.get('type'))]['breadcrumbs']) < 3:
                seen[(r.get('uuid'), r.get('type'))]['breadcrumbs'].append(r.get('breadcrumb'))
        m['dependents'] = list(seen.values())
        refs = {}
        for e in refs_by_src.get(u, []):
            t = e['tgt']
            if t in refs:
                refs[t]['contexts'].append(squash(e.get('context'), 80)); continue
            to = objs.get(t, {})
            r = {'uuid': t, 'id': obj_id.get(t), 'name': e.get('tgtName') or to.get('name'), 'kind': to.get('kind'), 'contexts': [squash(e.get('context'), 80)]}
            if to.get('kind') == 'constant':
                r['value'] = '***MASKED***' if (to.get('extra') or {}).get('valueMasked') else (to.get('const_values') or [])[:60]
            if to.get('kind') == 'rule':
                r['sailStart'] = squash(load_sail(to, roots), 500)
            refs[t] = r
            if r['id']:
                used_ids.add(t)
        m['references'] = list(refs.values())
        # execution-pattern candidates (mechanical): every one must be accounted for in the pass file (register patternCoverage)
        pc = []

        def addp(kind, node, why):
            pc.append({'id': 'PCD-%s-%d' % (m['id'], len(pc) + 1), 'kind': kind, 'node': node, 'why': why})
        flows_in = collections.Counter()
        graph = {}
        for x in m['nodes']:
            tos = [str(f.get('to')) for f in (x['flows'] or [])]
            graph[x['id']] = tos
            for t in tos:
                flows_in[t] += 1
        for x in m['nodes']:
            if x['cls'] == 'AND' and len(graph[x['id']]) >= 2:
                addp('parallel-branches', x['id'], 'AND node "%s" splits into %d parallel paths' % (x['name'], len(graph[x['id']])))
            if x['cls'] in ('AND', 'Complex', 'OR') and flows_in[x['id']] >= 2:
                addp('join', x['id'], '%s node "%s" joins %d incoming paths (does it fire once or per path?)' % (x['cls'], x['name'], flows_in[x['id']]))
            if x['timers']:
                addp('timer', x['id'], 'node "%s" carries a timer' % x['name'])
            if 'Multiple' in (x['cls'] or '') or any(str(e.get('param') or '').lower().startswith(('mni', 'multipleinstance')) for e in x['exprs']):
                addp('multiple-instance-or-batch', x['id'], 'node "%s" (%s): possible repetition per item' % (x['name'], x['cls']))
        color = {}

        def dfs(n, path):
            color[n] = 1
            for t in graph.get(n, []):
                if color.get(t) == 1:
                    addp('cycle', n, 'flow from node %s back to node %s' % (n, t))
                elif t in graph and color.get(t) is None:
                    dfs(t, path + [t])
            color[n] = 2
        for n0 in graph:
            if color.get(n0) is None:
                dfs(n0, [n0])
        for r in refs.values():
            to = objs.get(r['uuid'], {})
            if to.get('kind') == 'rule':
                txt = load_sail(to, roots)
                if re.search(r'(?i)\b(?:a!)?(forEach|apply|reduce|filter)\s*\(|batchSize|pageSize', txt):
                    addp('loop-or-batch-in-rule', None, 'referenced rule "%s" iterates or pages' % r['name'])
                if re.search(r'(?i)\b(now|today|a!subtractDateTime|a!addDateTime|timezone)\s*\(|pp!timezone', txt):
                    addp('time-dependence-in-rule', None, 'referenced rule "%s" reads the current time' % r['name'])
        m['patternCandidates'] = pc
        m['detectorCandidates'] = {'rules': [c for c in det['businessRuleCandidates'] if c['objectUuid'] == u],
                                   'defects': [c for c in det['defectCandidates'] if c['objectUuid'] == u]}
        m['gaps'] = [g for g in j.get('mcpGaps', []) if g.get('object') == pm['name']][:12]
        used_ids.add(u)
        dossier['models'].append(m)
    for u in used_ids:
        o = objs.get(u, {})
        dossier['idMap'][u] = {'id': obj_id.get(u), 'name': o.get('name'), 'kind': o.get('kind')}
    # Auto-split: estimate tokens (chars/4) and split if over the threshold
    serialized = json.dumps(dossier, indent=0, ensure_ascii=False, default=str)
    est_tokens = len(serialized) // 4
    if est_tokens <= max_tokens or len(dossier['models']) <= 1:
        json.dump(dossier, open(out, 'w', encoding='utf-8'), indent=0, ensure_ascii=False)
        print('models %d, bytes %d, estTokens %d' % (len(dossier['models']), len(serialized), est_tokens))
    else:
        # Split: half the models into each part
        half = len(dossier['models']) // 2
        parts = [dossier['models'][:half], dossier['models'][half:]]
        out_dir = os.path.dirname(out) or '.'
        out_base = os.path.splitext(os.path.basename(out))[0]
        manifest = {'batch': out_base, 'parts': [], 'estTotalTokens': est_tokens, 'maxTokens': max_tokens}
        for pi, part in enumerate(parts):
            part_dossier = dict(dossier, models=part)
            part_path = os.path.join(out_dir, f'{out_base}_part{pi + 1}.json')
            serialized_part = json.dumps(part_dossier, indent=0, ensure_ascii=False, default=str)
            json.dump(part_dossier, open(part_path, 'w', encoding='utf-8'), indent=0, ensure_ascii=False)
            est_part = len(serialized_part) // 4
            manifest['parts'].append({'file': os.path.basename(part_path), 'models': len(part),
                                       'estTokens': est_part, 'bytes': len(serialized_part)})
            print(f'  part {pi + 1}: models {len(part)}, estTokens {est_part}')
        manifest_path = os.path.join(out_dir, f'{out_base}_manifest.json')
        json.dump(manifest, open(manifest_path, 'w', encoding='utf-8'), indent=1)
        print('models %d, bytes %d, estTokens %d -> SPLIT into %d parts (manifest: %s)' %
              (len(dossier['models']), len(serialized), est_tokens, len(parts), manifest_path))
    return 0


if __name__ == '__main__':
    sys.exit(main())
