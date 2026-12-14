#!/usr/bin/env python3
"""Assembles the pass files written by analysis subagents into one work folder that inv_merge.py can read (no model, no judgement).

Usage: python -I inv_assemble.py <out work dir> <parsed.json> <skeleton-pass1.json> <batch pass.json> [<batch pass.json> ...]
       [--capmap capmap.json] [--capabilities capabilities.json]
       Extra pass files (cross.json, pass7.json, pass8.json, pass8b.json) are passed as further positional files. --capmap and --capabilities
       accept either the plain value or a file with a `capmap` / `capabilities` key, so `--capmap cross.json --capabilities cross.json` works.
       Only LIST registers are assembled: dict sections (sourceRun, baseline) and registers it does not group (dependencies, orphans,
       systemFunctionUsage) are dropped, so pass0.json and the Pass 2 graph file are copied into <out work dir> afterwards, not passed here.

What it does
  * TEMPORARY ids (candidate issues Q-/LD-, candidate risks R-) are kept exactly as the subagents wrote them (Q-A01, LD-B03, R-A01); two
    different records with the same temporary id are an ERROR (exit 1). The registry import allocates the KI- and RK- codes.
  * PERMANENT ids (BR, EP, EI, SM; stories cite them) written in batch-local form (BR-C01, EP-E03, EI-P01, SM-A01) are renumbered to the schema form
    (BR-001, EP-001, EI-001, SM-01) and every mention of an old id anywhere in the passes (statements, ids lists, testInputs covers) is rewritten.
    The mapping is STABLE: an existing <out work dir>/id-map.json is read first; ids already mapped keep their number whatever the batch order,
    new ids get the next free number, an id already in schema form is kept. id-map.json is never reset (change mode and re-assembly are append-only).
  * with --capmap {oldCapabilityId: newCapabilityId} and --capabilities (the consolidated list) the batch capabilities are replaced;
    without them capabilities are kept as they are (duplicates possible) and a warning is printed
  * writes pass files by register group (pass1 objects, pass2 entry points, pass3 capabilities, personas, journeys and rules, pass3b state models,
    pass3c Defect Candidates, pass3d patterns, pass3e external interfaces, pass5 plugins, pass7 configuration, pass8 candidate risks, pass9 Open Questions);
    `testInputs` entries go to the pass file of the record they cover (BR to pass3, SM/TR to pass3b, LD to pass3c, EP to pass3d, the rest to pass8b)
  * objects that no batch analysed are added from the skeleton and listed (never silently dropped)
  * checker artefacts (nodeCoverage, itemCoverage, patternCoverage, _note) are dropped from the assembled files; they stay in the batch files
  * writes id-map.json (old id -> new id) and assemble-report.json
"""
import sys, os, re, json, collections
sys.dont_write_bytecode = True

ID_RE = re.compile(r'\b(BR|LD|EP|Q|R|EI|CAP|SM|CP|IF)-([A-Z])(\d{2,3})\b')
GROUPS = {'pass1.json': ['objects'], 'pass2.json': ['entryPoints', 'unresolvedReferences'], 'pass3.json': ['capabilities', 'personas', 'journeys', 'businessRules', 'testInputs'],
          'pass3b.json': ['stateModels', 'notStateful', 'testInputs'], 'pass3c.json': ['candidateIssues', 'dismissedCandidates', 'testInputs'], 'pass3d.json': ['executionPatterns', 'testInputs'],
          'pass3e.json': ['externalInterfaces'], 'pass5.json': ['plugins'], 'pass7.json': ['configuration'], 'pass8.json': ['candidateRisks'],
          'pass8b.json': ['testInputs'], 'pass9.json': ['candidateIssues']}
TEST_INPUT_FILE = {'BR': 'pass3.json', 'SM': 'pass3b.json', 'TR': 'pass3b.json', 'LD': 'pass3c.json', 'EP': 'pass3d.json'}
DROP = {'nodeCoverage', 'itemCoverage', 'patternCoverage', '_note'}
NEW_FMT = {'BR': 'BR-%03d', 'EP': 'EP-%03d', 'EI': 'EI-%03d', 'SM': 'SM-%02d'}
FINAL_RE = {'BR': re.compile(r'^BR-\d{3,}$'), 'EP': re.compile(r'^EP-\d{3,}$'), 'EI': re.compile(r'^EI-\d{3,}$'), 'SM': re.compile(r'^SM-\d{2,}$')}
PERMANENT = {'businessRules': 'BR', 'executionPatterns': 'EP', 'externalInterfaces': 'EI', 'stateModels': 'SM'}
TEMPORARY = ['candidateIssues', 'candidateRisks']        # ids kept as written; collisions are errors


def main():
    a = sys.argv[1:]
    if len(a) < 4:
        print(__doc__); return 2
    out, parsed, skel = a[0], a[1], a[2]
    flags = {}
    files = []
    i = 3
    while i < len(a):
        if a[i] in ('--capmap', '--capabilities'):
            flags[a[i]] = a[i + 1]; i += 2
        else:
            files.append(a[i]); i += 1
    os.makedirs(out, exist_ok=True)
    regs = collections.defaultdict(list)
    idmap = {}
    idmap_path = os.path.join(out, 'id-map.json')
    if os.path.exists(idmap_path):                           # stable mapping: never reset, never reassigned
        idmap = json.load(open(idmap_path, encoding='utf-8'))
    counters = collections.Counter()
    for new in idmap.values():
        m = re.match(r'^([A-Z]+)-(\d+)$', str(new))
        if m and m.group(1) in NEW_FMT:
            counters[m.group(1)] = max(counters[m.group(1)], int(m.group(2)))
    batches = []
    temp_seen = {}
    collisions = []
    for f in files:
        d = json.load(open(f, encoding='utf-8'))
        batches.append((f, d))
        for reg, pre in PERMANENT.items():
            for it in d.get(reg) or []:
                if isinstance(it, dict) and it.get('id') and it['id'] not in idmap:
                    if FINAL_RE[pre].match(str(it['id'])):
                        m = re.match(r'^[A-Z]+-(\d+)$', it['id'])
                        counters[pre] = max(counters[pre], int(m.group(1)))     # already in schema form: keep
                    else:
                        counters[pre] += 1
                        idmap[it['id']] = NEW_FMT[pre] % counters[pre]
        for reg in TEMPORARY:
            for it in d.get(reg) or []:
                if isinstance(it, dict) and it.get('id'):
                    key = (reg, it['id'])
                    if key in temp_seen and temp_seen[key] != f:
                        collisions.append('%s %s in %s and %s' % (reg, it['id'], os.path.basename(temp_seen[key]), os.path.basename(f)))
                    elif key in temp_seen:
                        collisions.append('%s %s twice in %s' % (reg, it['id'], os.path.basename(f)))
                    temp_seen[key] = f
    if collisions:
        print('ERROR: temporary ids must be unique inside the application; the subagents were given overlapping id ranges:')
        for c in collisions:
            print('  ' + c)
        return 1
    capmap = json.load(open(flags['--capmap'], encoding='utf-8')) if '--capmap' in flags else {}
    if isinstance(capmap, dict) and isinstance(capmap.get('capmap'), dict):      # a cross.json with a capmap key
        capmap = capmap['capmap']
    idmap.update(capmap)

    keys = sorted(idmap, key=len, reverse=True)
    rx = re.compile(r'(?<![A-Za-z0-9-])(?:' + '|'.join(re.escape(k) for k in keys) + r')(?![A-Za-z0-9])') if keys else None

    def remap(text):
        return rx.sub(lambda m: idmap.get(m.group(0), m.group(0)), text) if rx else text
    for f, d in batches:
        for reg, items in d.items():
            if reg in DROP or not isinstance(items, list):
                continue
            for it in items:
                regs[reg].append(json.loads(remap(json.dumps(it, ensure_ascii=False))))
    if '--capabilities' in flags:
        caps = json.load(open(flags['--capabilities'], encoding='utf-8'))
        if isinstance(caps, dict) and isinstance(caps.get('capabilities'), list):   # a cross.json with a capabilities key
            caps = caps['capabilities']
        regs['capabilities'] = caps
    else:
        print('WARNING: capabilities not consolidated (%d entries from batches)' % len(regs['capabilities']))
    # objects: add skeleton records for objects no batch analysed
    sk = json.load(open(skel, encoding='utf-8'))['objects']
    have = {o['uuid'] for o in regs['objects']}
    missing = [o for o in sk if o['uuid'] not in have]
    regs['objects'].extend(missing)
    # status guard: an object marked unreferenced that has incoming references in the parsed graph is not unreferenced
    pj = json.load(open(parsed, encoding='utf-8'))
    app_uuids = {u for u, o in pj['objects'].items() if o.get('kind') == 'application'}
    inbound = collections.Counter()
    for e in pj['edges'] + pj.get('edgesOutOfSlice', []):
        if e.get('src') not in app_uuids and e.get('kind') != 'other-application' and e.get('src') != e.get('tgt'):
            inbound[e['tgt']] += 1
    fixed = []
    for o in regs['objects']:
        if o.get('status') == 'unreferenced' and inbound.get(o['uuid']):
            o['status'] = 'active'
            fixed.append(o['id'])          # 3.0: status is derived by inv_merge.py anyway; the correction is only reported
    split = {k: [] for k in GROUPS}
    for fname, keys in GROUPS.items():
        for k in keys:
            if k == 'testInputs':
                continue
            items = regs.get(k) or []
            if k == 'candidateIssues':      # Defect Candidates (LD-) with pass 3c, Open Questions (Q-) with pass 9
                items = [x for x in items if (str(x.get('id', '')).startswith('LD-')) == (fname == 'pass3c.json')]
            split[fname].append((k, items))
    ti_by_file = collections.defaultdict(list)
    for t in regs.get('testInputs', []):
        cv = t.get('covers')
        first = (cv[0] if isinstance(cv, list) and cv else cv) or ''
        ti_by_file[TEST_INPUT_FILE.get(str(first).split('-')[0], 'pass8b.json')].append(t)
    for fname in GROUPS:
        body = {k: v for k, v in split[fname] if v}
        if ti_by_file.get(fname):
            body['testInputs'] = ti_by_file[fname]
        def write(path, obj):
            tmp = path + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(obj, f, indent=1, ensure_ascii=False)
                f.flush()
            os.replace(tmp, path)
        if body:
            write(os.path.join(out, fname), body)
        elif os.path.exists(os.path.join(out, fname)):
            os.remove(os.path.join(out, fname))             # a stale pass file of an earlier assembly must not survive
    write(idmap_path, idmap)
    rep = {'batches': len(files), 'counts': {k: len(v) for k, v in regs.items()}, 'objectsFromSkeleton': [{'id': o['id'], 'name': o['name']} for o in missing],
           'idsRenumbered': len(idmap), 'temporaryIdsKept': len(temp_seen), 'statusCorrected': fixed}
    write(os.path.join(out, 'assemble-report.json'), rep)
    print(json.dumps(rep['counts']), 'from skeleton:', len(missing))
    return 0


if __name__ == '__main__':
    sys.exit(main())
