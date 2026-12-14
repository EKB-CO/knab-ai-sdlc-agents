"""Merges the mechanical parser output (parsed.json) and the agent-authored pass files into inventory.json (schema 3.0).

Usage:
  python -I inv_merge.py --work <work dir> --out <inventory.json> [--parsed <parsed.json>] [--manifest <sourceManifest.json>] [--strict]
  python -I inv_merge.py --skeleton <parsed.json> --out <pass1-skeleton.json>

Merge mode
  * reads <work dir>/assembled/pass*.json when that folder holds pass files (written by inv_assemble.py), else <work dir>/pass*.json, in file-name order
    (pass0, pass1, pass2, pass3, pass3b, ..., pass9); the batch files of the subagents next to the assembled folder are never merged twice
  * every pass file is a JSON object whose top-level keys are inventory registers (docs/V3-CONTRACT.md section 2.1 and tools/README.md);
    list values are concatenated across files, dict values are shallow-merged (later file wins), scalars are overwritten
  * with --parsed, mechanical facts the agent left out are filled from parsed.json: object name/description/folder/inputs/security/details,
    source {origin, appianVersion, versionId}, dependencies (reference graph, with locationRef and occurrences), systemFunctionUsage
  * always derived here (never typed by the agent): status (active | unreferenced), precedents/dependents from dependencies, businessRuleIds,
    capabilities[].objectIds, orphans (only if no pass provides them), summary
  * removed in 3.0 and ignored with a PROBLEM line when a pass file still carries them: assessment, openQuestions, legacyDefects, risks, operations,
    observables, integrations, qualityGate, and per object assessment, scopeDecision, confidence, containsPII, notes, outputs, subKind, parts, metrics,
    source.file/location/mcpCall (the paths live in work/sourceManifest.json, which receives the OBJ ids here)
  * `testInputs` (pass-file key) is not copied into the inventory: inv_derive.py reads it from the pass files to build the stored testBasis
  * <work dir>/target-hints.json (optional overlay, hints about a target technology) is copied next to inventory.json
  * schemaVersion is set to 3.0
  * prints problems (duplicate ids, unknown ids, unannotated objects). Exit 1 with --strict when there are any.

Skeleton mode writes a pass1 file with one record per parsed object: ids assigned (OBJ-0001..), mechanical fields filled, the fields the
agent must write (type, subtype basis, purpose, businessCapability) left empty. IDs are assigned in (type, name) order with the default
type derived from the Appian object kind; the agent sets the final type and may keep the ids.
"""
import sys, os, re, json, glob, collections
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inv_common as C
from inv_mech import Mech

KEY_ORDER = ['sourceRun', 'baseline', 'objects', 'dependencies', 'unresolvedReferences', 'systemFunctionUsage', 'entryPoints', 'orphans', 'personas',
             'capabilities', 'journeys', 'businessRules', 'stateModels', 'notStateful', 'candidateIssues', 'candidateRisks', 'dataModel', 'dbObjects',
             'plugins', 'securityMatrix', 'groupUsage', 'configuration', 'executionPatterns', 'dismissedCandidates', 'externalInterfaces',
             'interfaceFlows', 'couplings', 'testBasis', 'summary', 'schemaVersion']
NOT_INVENTORY_KEYS = {'seedRows', '_note', 'testInputs', 'capmap', 'nodeCoverage', 'itemCoverage', 'patternCoverage'}
REMOVED_TOP = {'assessment', 'mapping', 'openQuestions', 'legacyDefects', 'risks', 'operations', 'observables', 'integrations', 'qualityGate'}
REMOVED_OBJ = ('assessment', 'target', 'scopeDecision', 'confidence', 'containsPII', 'outputs', 'parts', 'metrics')
OBJECT_REQUIRED = ['id', 'uuid', 'name', 'type', 'purpose', 'businessCapability', 'source']
CONTAINER_TYPES = {'application', 'folder'}     # nobody "references" a container: never reported as unreferenced


def pass_files(work):
    """pass*.json in file-name order; the skeleton written by --skeleton (any name containing 'skeleton') is never merged"""
    return sorted((p for p in glob.glob(os.path.join(C.pass_dir(work), 'pass*.json')) if 'skeleton' not in os.path.basename(p).lower()), key=lambda p: os.path.basename(p))


def combine(files, problems):
    inv, seen_from = collections.OrderedDict(), {}
    for p in files:
        d = C.load(p)
        if not isinstance(d, dict):
            problems.append('%s: top level is not an object' % os.path.basename(p))
            continue
        for k, v in d.items():
            if isinstance(v, list):
                inv.setdefault(k, [])
                if not isinstance(inv[k], list):
                    problems.append('%s: key %s is a list here but not in %s' % (os.path.basename(p), k, seen_from[k]))
                    continue
                inv[k].extend(v)
            elif isinstance(v, dict) and isinstance(inv.get(k), dict):
                inv[k].update(v)
            else:
                inv[k] = v
            seen_from.setdefault(k, os.path.basename(p))
    return inv


def object_source(po):
    """source block of an object from parsed.json: origin, appianVersion, versionId (paths and MCP calls live in the manifest)"""
    px = po.get('extra') or {}
    origin = px.get('origin') or 'export'
    src = {'origin': origin}
    ver = po.get('appianVersion') or px.get('appianVersion')
    if ver:
        src['appianVersion'] = ver
    vid = po.get('versionId') or px.get('versionId')
    if vid:
        src['versionId'] = vid
    return src


def skeleton(parsed_path, out):
    M = Mech(C.load(parsed_path))
    order = M.order()
    id_of = {u: 'OBJ-%04d' % (i + 1) for i, u in enumerate(order)}
    id2name = {id_of[u]: M.O[u]['name'] for u in order}
    edges = M.edges(id_of).list
    objs = []
    for u in order:
        o = M.O[u]
        objs.append(dict(id=id_of[u], uuid=u, name=o['name'], type=M.default_type(u), folder=M.folder_path(u), description=(o.get('description') or '').strip(),
                         purpose='', businessCapability='', inputs=M.inputs(u), details=M.details(u, edges, id2name, id_of),
                         security=M.security_of(u), environmentSpecific=False, businessRuleIds=[], source=object_source(o)))
    C.save({'objects': objs}, out)
    print('skeleton: %d objects written to %s (fill type, purpose, businessCapability; status is derived by inv_merge.py)' % (len(objs), out))
    return 0


def fix_dependency(e):
    """2.x style edge (location text) -> 3.0 (locationRef + occurrences)"""
    if 'locationRef' not in e:
        loc = e.pop('location', '')
        e['locationRef'] = C.loc_ref(loc)
        e['occurrences'] = 1 + C.extra_occurrences(loc)
    else:
        e.pop('location', None)
        e.setdefault('occurrences', 1)
    return e


def merge(work, out, parsed_path, manifest_path, strict):
    problems = []
    files = pass_files(work)
    if not files:
        print('no pass*.json in', work)
        return 2
    inv = combine(files, problems)
    for reg in ('businessRules', 'stateModels', 'candidateIssues'):       # required registers: an analysis that found none writes none
        inv.setdefault(reg, [])
    objs = inv.get('objects', [])
    M = Mech(C.load(parsed_path)) if parsed_path else None
    sr = inv.setdefault('sourceRun', {})
    if not sr.get('appCode'):
        problems.append('sourceRun.appCode missing (pass0.json): it is the <APP> of ids and file names')

    for k in sorted(REMOVED_TOP & set(inv)):
        inv.pop(k)
        problems.append('register %s was removed in schema 3.0 and is ignored (see docs/V3-CONTRACT.md section 2.1)' % k)

    # ---- ids and duplicates
    by_id, by_uuid = {}, {}
    for o in objs:
        if o.get('id') in by_id:
            problems.append('duplicate object id ' + str(o.get('id')))
        by_id[o.get('id')] = o
        if o.get('uuid'):
            by_uuid[o['uuid']] = o

    # ---- mechanical fill from parsed.json
    if M:
        id_of = {u: by_uuid[u]['id'] for u in M.O if u in by_uuid}
        id2name = {o['id']: o['name'] for o in objs}
        missing = [M.O[u]['name'] for u in M.O if u not in by_uuid]
        if missing:
            problems.append('%d parsed objects have no record in the passes, e.g. %s' % (len(missing), ', '.join(missing[:5])))
        if 'dependencies' not in inv and not missing:
            edges = M.edges(id_of).list
            inv['dependencies'] = edges
        else:
            edges = inv.get('dependencies', [])
        if 'systemFunctionUsage' not in inv:
            inv['systemFunctionUsage'] = M.function_usage()
        for u, o in by_uuid.items():
            if u not in M.O:
                continue
            po = M.O[u]
            o.setdefault('name', po['name'])
            o.setdefault('description', (po.get('description') or '').strip())
            o.setdefault('folder', M.folder_path(u))
            o.setdefault('inputs', M.inputs(u))
            o.setdefault('security', M.security_of(u))
            auto = M.details(u, edges, id2name, id_of) if not missing else {}
            o['details'] = dict(auto, **(o.get('details') or {}))
            src = o.setdefault('source', {})
            for k, v in object_source(po).items():
                src.setdefault(k, v)

    # ---- removed object fields
    legacy = sr.setdefault('legacyNotes', [])
    dropped = collections.Counter()
    for o in objs:
        for k in REMOVED_OBJ:
            if k in o:
                o.pop(k)
                dropped[k] += 1
        if 'subKind' in o:
            sk = o.pop('subKind')
            if not o.get('subtype') and sk:
                o['subtype'] = sk
                o.setdefault('basis', {})['subtype'] = 'derived'
            dropped['subKind'] += 1
        note = o.pop('notes', '')
        if note:
            dropped['notes'] += 1
            if str(note).startswith('legacy:'):
                legacy.append('legacy: %s: %s' % (o.get('id'), str(note)[len('legacy:'):].strip()))
        s = o.get('source') or {}
        for k in ('file', 'location', 'mcpCall'):
            s.pop(k, None)
    if dropped:
        problems.append('removed 3.0 object fields dropped: ' + ', '.join('%s x%d' % kv for kv in sorted(dropped.items())))

    # ---- completeness
    for o in objs:
        miss = [f for f in OBJECT_REQUIRED if not o.get(f)]
        if miss:
            problems.append('%s %s: missing %s' % (o.get('id'), o.get('name'), ', '.join(miss)))
    for k in list(inv):
        if k in NOT_INVENTORY_KEYS:
            inv.pop(k)

    # ---- dependencies in 3.0 form
    for e in inv.get('dependencies', []):
        fix_dependency(e)

    # ---- derived: dependencies -> precedents/dependents
    for o in objs:
        o['precedents'], o['dependents'] = [], []
    inbound = set()
    for e in inv.get('dependencies', []):
        if e['from'] not in by_id or e['to'] not in by_id:
            problems.append('dependency with unknown object: %s -> %s' % (e['from'], e['to']))
            continue
        by_id[e['from']]['precedents'].append(dict(id=e['to'], name=by_id[e['to']]['name'], kind=e['kind']))
        by_id[e['to']]['dependents'].append(dict(id=e['from'], name=by_id[e['from']]['name'], kind=e['kind']))
        if e['from'] != e['to']:
            inbound.add(e['to'])
    for o in objs:
        for k in ('precedents', 'dependents'):
            seen, keep = set(), []
            for x in o[k]:
                if (x['id'], x['kind']) not in seen:
                    seen.add((x['id'], x['kind']))
                    keep.append(x)
            o[k] = keep

    # ---- derived: status (active | unreferenced): no other object points at it and it is no entry point
    entry = {e.get('objectId') for e in inv.get('entryPoints', [])}
    for o in objs:
        o['status'] = 'unreferenced' if (o['id'] not in inbound and o['id'] not in entry and o.get('type') not in CONTAINER_TYPES) else 'active'

    # ---- derived: business rule ids
    for b in inv.get('businessRules', []):
        for i in b.get('objectIds', []):
            if i in by_id:
                ids = by_id[i].setdefault('businessRuleIds', [])
                if b['id'] not in ids:
                    ids.append(b['id'])
            else:
                problems.append('business rule %s cites unknown object %s' % (b['id'], i))
    for o in objs:
        o['businessRuleIds'] = sorted(set(o.get('businessRuleIds', [])))

    # ---- derived: capability membership
    for c in inv.get('capabilities', []):
        if 'objectIds' not in c:
            c['objectIds'] = [o['id'] for o in objs if (o.get('capabilityId') or str(o.get('businessCapability', '')).split(' ')[0]) == c['id']]
    for o in objs:
        o.pop('capabilityId', None)

    # ---- orphans (only when no pass supplied them): not reachable from an entry point through dependency edges
    if 'orphans' not in inv and inv.get('entryPoints'):
        adj = collections.defaultdict(set)
        for e in inv.get('dependencies', []):
            adj[e['from']].add(e['to'])
        reach, stack = {e['objectId'] for e in inv['entryPoints']}, [e['objectId'] for e in inv['entryPoints']]
        while stack:
            for nx in adj[stack.pop()]:
                if nx not in reach:
                    reach.add(nx)
                    stack.append(nx)
        inv['orphans'] = [dict(id=o['id'], name=o['name'], type=o['type'], note='not reachable from any entry point via dependency edges')
                          for o in objs if o['type'] not in ('folder', 'group', 'other') and o['id'] not in reach]

    inv['schemaVersion'] = C.SCHEMA_VERSION
    C.recompute_summary(inv)
    ordered = collections.OrderedDict((k, inv[k]) for k in KEY_ORDER if k in inv)
    for k in inv:
        if k not in ordered:
            ordered[k] = inv[k]
            problems.append('unknown top-level key kept as is: ' + k)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    C.save(ordered, out)

    # ---- manifest: the OBJ ids are known now
    mp = manifest_path or os.path.join(work, 'sourceManifest.json')
    if os.path.exists(mp):
        man = C.load(mp)
        n_set = 0
        for u, mo in man.get('objects', {}).items():
            if u in by_uuid:
                mo['id'] = by_uuid[u]['id']
                n_set += 1
        if sr.get('appCode'):
            man['application'] = man['appCode'] = sr['appCode']
        C.save(man, mp)
        print('sourceManifest: %d object ids filled (%s)' % (n_set, mp))
    else:
        problems.append('no sourceManifest.json at %s (inv_parse.py / inv_mcp_normalize.py write it); evidence checks need it' % mp)

    hints = os.path.join(work, 'target-hints.json')
    if os.path.exists(hints):
        ov = C.load(hints)
        for oid in ov.get('objects', {}):
            if oid not in by_id:
                problems.append('target-hints.json: unknown object ' + oid)
        C.save(ov, os.path.join(os.path.dirname(os.path.abspath(out)), 'target-hints.json'))
    print('merged %d pass files -> %s | objects %d, dependencies %d, businessRules %d' % (len(files), out, len(objs), len(inv.get('dependencies', [])), len(inv.get('businessRules', []))))
    for p in problems:
        print('  PROBLEM:', p)
    return 1 if (problems and strict) else 0


def main():
    a = sys.argv[1:]
    if not a or '--out' not in a:
        print(__doc__)
        return 2
    out = a[a.index('--out') + 1]
    if '--skeleton' in a:
        return skeleton(a[a.index('--skeleton') + 1], out)
    if '--work' not in a:
        print(__doc__)
        return 2
    return merge(a[a.index('--work') + 1], out, a[a.index('--parsed') + 1] if '--parsed' in a else None,
                 a[a.index('--manifest') + 1] if '--manifest' in a else None, '--strict' in a)


if __name__ == '__main__':
    sys.exit(main())
