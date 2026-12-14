"""Quality gate for inventory.json (Pass 9, schema 3.0). The agent must not grade itself: this script does.

Usage:
  python -I inv_validate.py <inventory.json> [--schema <inventory.schema.json>] [--basis <field-basis.json>] [--work <work dir>] [--guides <guides dir>]
                            [--hints <target-hints.json>] [--write-gate] [--json <out.json>]
  --schema  default: ../agents/appian-inventory/schema/inventory.schema.json relative to this file
  --basis   default: field-basis.json next to the schema (every field path must be known; record-level `basis` rules)
  --work    default: <inventory dir>/../work if it exists, else <inventory dir>/work   (candidates-patterns.json, run.json, sourceManifest.json)
  --guides  default: ../agents/appian-inventory relative to this file; every *.md under passes/, catalogs/ and schema/ must be logged in run.json
  --hints   default: target-hints.json next to the inventory, if present (optional overlay, checked for dangling ids only)
  --write-gate  writes <work dir>/quality-gate.json (contract section 2.8); the inventory file is never modified (3.0: no qualityGate register)

Checks: JSON schema (subset implemented here, no third-party package), fields removed in 3.0 are absent, every field path is in field-basis.json,
record-level basis, evidence on interpreted records, counts vs baseline, referential integrity, derived registers equal their inverses, candidate
issues (type, source, owner, category, components, evidence), coverage by the stored test basis, personas fallback, no registry codes (KI-, GR-, RK-)
in an inventory, secrets scan.
A 2.x file stops with "run upgrade_inventory_v3_0.py". A file upgraded from 2.2 (`sourceRun.upgradedFrom`) gets WARNINGS (the check passes, the
evidence says WARNING) instead of errors for missing evidence, missing basis and status that disagrees with the graph.
Exit code 0 = all checks passed, 1 = at least one failed, 2 = usage.
"""
import sys, os, re, json, glob, collections, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA = os.path.join(HERE, '..', 'agents', 'appian-inventory', 'schema', 'inventory.schema.json')
GUIDES = os.path.join(HERE, '..', 'agents', 'appian-inventory')

CATALOG_TYPES = ['application', 'interface', 'expressionRule', 'decision', 'constant', 'processModel', 'recordType', 'cdt',
                 'dataStore', 'dbTable', 'integration', 'connectedSystem', 'webApi', 'site', 'portal', 'report', 'tempoReport',
                 'translationSet', 'group', 'groupType', 'document', 'folder', 'feed', 'eventConsumer', 'aiSkill', 'aiAgent',
                 'businessProcess', 'dashboard', 'controlPanel', 'robotTask', 'robotPool', 'plugin', 'user', 'testCase', 'unknown']
OUT_OF_PACKAGE_TYPES = {'dbTable', 'plugin', 'other', 'unknown'}
TARGET_KEYS = {'hint', 'component', 'postgresType', 'targetHint', 'replacementHint'}
ID_PREFIX = re.compile(r'^(OBJ|BR|SM|TR|LD|EP|CP|EI|IF|Q|R|TB|UJ|CAP|PER)-[0-9A-Za-z-]+$')
OWNERS = {'BusinessOwner', 'BA', 'Architect', 'AppianSME', 'Ops', 'Security'}
SOURCES = {'access-denied': (['Security', 'AppianSME'], True), 'missing-property': (['AppianSME'], None), 'unclear-source': (['AppianSME'], False),
           'source-conflict': (['AppianSME'], False), 'input-not-provided': (['BA'], None), 'external-counterpart-unknown': (['Architect'], True),
           'intent-unknown': (['BusinessOwner'], False), 'scope-undecided': (['BusinessOwner', 'Architect'], False), 'suspicious-behavior': (['BusinessOwner'], False)}
CATEGORIES = {'null-handling', 'error-handling', 'dead-end', 'bypass', 'race-condition', 'inconsistency', 'validation-gap', 'security', 'data-integrity', 'other'}
REGISTRY_CODE = re.compile(r'\b(?:KI-\d{3,}|GR-(?:SIM|BLK|CAU|LNK)-\d{3,}|RK-\d{3,})\b')
SECRET_PATTERNS = [
    ('AWS access key id', re.compile(r'\b(AKIA|ASIA)[0-9A-Z]{16}\b')),
    ('private key block', re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----')),
    ('JWT', re.compile(r'\beyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}')),
    ('credential assignment', re.compile(r'(?i)\b(password|passwd|pwd|secret(?:access)?key|api[_-]?key|access[_-]?token|client[_-]?secret)\b\s*[:=]\s*(?!\*\*\*MASKED|<|\(|null|none|empty|blank|"?\s*$)[^\s,;]{6,}')),
]
SECRET_NAME = re.compile(r'(API_?KEY|SECRET|PASSWORD|PASSWD|TOKEN|PRIVATE_?KEY|CREDENTIAL)', re.I)     # same list as inv_mech.py and inv_mcp_normalize.py
NAME_KEYS = ('name', 'field', 'key', 'parameter')
VALUE_KEYS = ('value', 'values', 'defaultValue', 'default')
MASKED_OR_PLACEHOLDER = ('***MASKED***', '(', '<', 'entity ', 'UNKNOWN', 'n/a', 'none', 'null', 'empty')
# fields removed in 3.0 (decisions D29 to D43): checked by name, outside objects[].details (process node details legitimately hold keys like `outputs`)
REMOVED_ANYWHERE = {'assessment': 'D29', 'scopeDecision': 'D29', 'confidence': 'D30', 'containsPII': 'D40', 'pii': 'D40', 'testHint': 'D32', 'risk': 'D34',
                    'riskReason': 'D34', 'mitigation': 'D34', 'subKind': '3.0', 'derivedFrom': 'D32', 'lookedIn': 'D35', 'impact': 'D29', 'disposition': 'D29',
                    'complexity': 'D29', 'drivers': 'D29', 'priority': 'D29', 'expressionChars': 'D29'}
REMOVED_OBJECT = {'parts': 'merged into counts', 'metrics': 'merged into counts', 'notes': 'legacyNotes', 'outputs': 'D29'}
REMOVED_SOURCE = {'file': 'D43 (sourceManifest.json)', 'mcpCall': 'D43 (sourceManifest.json)', 'location': 'D43'}
REMOVED_TOP = ['openQuestions', 'legacyDefects', 'risks', 'operations', 'observables', 'integrations', 'qualityGate']


# ---------------------------------------------------------------- minimal JSON-schema subset
def jtype(v):
    if isinstance(v, bool): return 'boolean'
    if isinstance(v, int): return 'integer'
    if isinstance(v, float): return 'number'
    if isinstance(v, str): return 'string'
    if isinstance(v, list): return 'array'
    if isinstance(v, dict): return 'object'
    return 'null'


def validate(inst, sch, path, errs, limit=60):
    if len(errs) >= limit: return
    t = sch.get('type')
    if t:
        ok = jtype(inst) == t or (t == 'number' and jtype(inst) == 'integer')
        if not ok:
            errs.append('%s: expected %s, got %s' % (path, t, jtype(inst))); return
    if 'enum' in sch and inst not in sch['enum']:
        errs.append('%s: value %r not in enum' % (path, inst if not isinstance(inst, str) else inst[:40]))
    if isinstance(inst, str):
        if 'minLength' in sch and len(inst) < sch['minLength']: errs.append('%s: empty string' % path)
        if 'pattern' in sch and not re.search(sch['pattern'], inst): errs.append('%s: %r does not match %s' % (path, inst[:40], sch['pattern']))
    if isinstance(inst, dict):
        for r in sch.get('required', []):
            if r not in inst: errs.append('%s: missing required "%s"' % (path, r))
        for k, sub in sch.get('properties', {}).items():
            if k in inst: validate(inst[k], sub, path + '.' + k, errs, limit)
    if isinstance(inst, list) and 'items' in sch:
        for i, it in enumerate(inst):
            validate(it, sch['items'], '%s[%d]' % (path, i), errs, limit)


# ---------------------------------------------------------------- helpers
def walk_strings(o, path=''):
    if isinstance(o, str): yield path, o
    elif isinstance(o, dict):
        for k, v in o.items(): yield from walk_strings(v, path + '.' + k)
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from walk_strings(v, '%s[%d]' % (path, i))


def secret_pairs(o, path=''):
    """structured check: a record whose name/field/key looks like a secret (password, token, API key ...) must not carry a clear value
    (a masked value, a placeholder, a reference or a non-text value is fine). Yields 'path (name)' for each clear secret."""
    if isinstance(o, dict):
        nm = next((o[k] for k in NAME_KEYS if isinstance(o.get(k), str) and SECRET_NAME.search(o[k])), None)
        if nm:
            for scope in (o, o.get('details') if isinstance(o.get('details'), dict) else {}):
                for vk in VALUE_KEYS:
                    v = scope.get(vk)
                    for item in (v if isinstance(v, list) else [v]):
                        if isinstance(item, str) and item.strip() and not item.strip().lower().startswith(tuple(x.lower() for x in MASKED_OR_PLACEHOLDER)):
                            yield '%s.%s (%s)' % (path, vk, nm)
        for k, v in o.items():
            yield from secret_pairs(v, path + '.' + k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from secret_pairs(v, '%s[%d]' % (path, i))


def find_target_keys(o, path):
    """paths of target-technology keys (the core must not contain them)"""
    out = []
    if isinstance(o, dict):
        for k, v in o.items():
            p = path + '.' + k
            if k in TARGET_KEYS or (k == 'target' and path.endswith('objects[]')):
                out.append(re.sub(r'\[\d+\]', '[]', p).lstrip('.'))
            out += find_target_keys(v, p)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            out += find_target_keys(v, '%s[%d]' % (path, i))
    return out


def key_paths(o, prefix='', skip_details=True):
    """every dict-key path with list indexes written as []; the subtree below objects[].details is not descended into"""
    if isinstance(o, dict):
        for k, v in o.items():
            p = (prefix + '.' + k) if prefix else k
            yield p
            if skip_details and p == 'objects[].details':
                continue
            yield from key_paths(v, p, skip_details)
    elif isinstance(o, list):
        for v in o:
            yield from key_paths(v, prefix + '[]', skip_details)


# Forbidden terms in business-language fields: the list of docs/verification-agent-criteria.md check 4.3 (stack.md). Candidate issues and
# risks are exempt (like "Open questions" in a story, they may name legacy products for traceability). Plain English words that are also
# names (Go, Express, Spring, Vue) are matched only in their technical form, so the scan stays deterministic without false hits.
FORBIDDEN_STRONG = [r'Appian', r'Salesforce', r'AWS', r'Azure', r'Google Cloud', r'SAP', r'Oracle', r'SharePoint', r'OpenAI',
                    r'Spring (?:Boot|Framework|MVC)', r'React', r'Angular', r'Vue(?:\.js)?', r'Django', r'Express(?:\.js|JS)', r'NestJS', r'Hibernate', r'JPA',
                    r'Java(?:Script)?', r'TypeScript', r'Python', r'C#', r'Go(?:lang)?(?= (?:code|service|library|module|program))', r'Rust']
FORBIDDEN_LOW = [r'REST endpoint', r'HTTP call', r'SQL query', r'CSS class', r'API gateway', r'load balancer', r'microservice', r'Kafka', r'RabbitMQ',
                 r'Redis', r'MongoDB', r'PostgreSQL', r'MySQL']
_FB_STRONG = re.compile(r'(?<![A-Za-z0-9])(?:%s)(?![A-Za-z0-9])' % '|'.join(FORBIDDEN_STRONG))
_FB_LOW = re.compile(r'(?<![A-Za-z0-9])(?:%s)(?![A-Za-z0-9])' % '|'.join(FORBIDDEN_LOW), re.I)


def forbidden_term_hits(inv):
    """(strong hits, low hits) as 'path: term' strings; strong = product, framework and language names (High/Medium), low = implementation terms"""
    fields = [('objects', 'purpose'), ('objects', 'description'), ('businessRules', 'statement'), ('capabilities', 'description')]
    hi, lo = [], []
    for reg, fld in fields:
        for r in inv.get(reg, []) or []:
            s = r.get(fld) if isinstance(r, dict) else None
            if not isinstance(s, str) or not s:
                continue
            rid = r.get('id', '?')
            for m in _FB_STRONG.finditer(s):
                hi.append('%s %s.%s: %s' % (rid, reg, fld, m.group(0)))
            for m in _FB_LOW.finditer(s):
                lo.append('%s %s.%s: %s' % (rid, reg, fld, m.group(0)))
    return hi, lo


def removed_fields(inv):
    """(path, field, why) for every field removed in 3.0 that is still present"""
    found = []

    def rec(o, path):
        if isinstance(o, dict):
            for k, v in o.items():
                p = path + '.' + k if path else k
                if k in REMOVED_ANYWHERE and not p.startswith('sourceRun'):
                    found.append((p, k, REMOVED_ANYWHERE[k]))
                if path == 'objects[]' and k in REMOVED_OBJECT:
                    found.append((p, k, REMOVED_OBJECT[k]))
                if path == 'objects[].source' and k in REMOVED_SOURCE:
                    found.append((p, k, REMOVED_SOURCE[k]))
                if p == 'objects[].details':
                    continue
                rec(v, p)
        elif isinstance(o, list):
            for v in o:
                rec(v, path + '[]')
    rec(inv, '')
    for k in REMOVED_TOP:
        if k in inv:
            found.append((k, k, 'replaced in 3.0'))
    return found


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__); return 2
    inv_path = args[0]
    inv_dir = os.path.dirname(os.path.abspath(inv_path))
    if '--work' in args:
        work = args[args.index('--work') + 1]
    else:
        work = os.path.join(inv_dir, '..', 'work') if os.path.isdir(os.path.join(inv_dir, '..', 'work')) else os.path.join(inv_dir, 'work')
    schema_path = args[args.index('--schema') + 1] if '--schema' in args else SCHEMA
    basis_path = args[args.index('--basis') + 1] if '--basis' in args else os.path.join(os.path.dirname(os.path.abspath(schema_path)), 'field-basis.json')
    guides_dir = args[args.index('--guides') + 1] if '--guides' in args else GUIDES
    hints_path = args[args.index('--hints') + 1] if '--hints' in args else os.path.join(inv_dir, 'target-hints.json')
    out_json = args[args.index('--json') + 1] if '--json' in args else None
    inv = json.load(open(inv_path, encoding='utf-8'))
    gate, items = [], collections.defaultdict(list)

    def check(name, passed, evidence, item=None):
        gate.append({'check': name, 'passed': bool(passed), 'evidence': evidence})
        if item:
            items[item].append(gate[-1])

    if not str(inv.get('schemaVersion', '')).startswith('3'):
        print('Inventory: %s   schemaVersion %s is not 3.x: run tools/upgrade_inventory_v3_0.py (2.2 files) first.' % (inv_path, inv.get('schemaVersion', '1.x')))
        check('Inventory is schema 3.0', False, 'schemaVersion %s: run upgrade_inventory_v3_0.py' % inv.get('schemaVersion', '1.x'))
        write_outputs(gate, items, args, work, out_json)
        return 1
    upgraded = bool((inv.get('sourceRun') or {}).get('upgradedFrom'))
    WARN = 'WARNING (upgraded from %s): ' % (inv.get('sourceRun') or {}).get('upgradedFrom')

    def soft(problems, ok_text, name, item=None):
        """problems are errors, or only warnings for an upgraded file"""
        if upgraded and problems:
            check(name, True, WARN + '%d finding(s), first: %s' % (len(problems), '; '.join(problems[:4])), item)
        else:
            check(name, not problems, ok_text if not problems else '%d problem(s), first: %s' % (len(problems), '; '.join(problems[:5])), item)

    # 1. schema
    schema = json.load(open(schema_path, encoding='utf-8'))
    errs = []
    validate(inv, schema, '$', errs)
    check('Inventory validates against the schema file (required fields, enums, ID formats)', not errs,
          ('OK (%s, file schemaVersion %s)' % (os.path.basename(schema_path), inv.get('schemaVersion'))) if not errs else '%d problem(s), first: %s' % (len(errs), '; '.join(errs[:6])), 8)
    for k in ('executionPatterns', 'interfaceFlows', 'couplings', 'externalInterfaces', 'candidateRisks'):
        inv.setdefault(k, [])

    # 1b. removed fields
    rem = removed_fields(inv)
    check('No field removed in 3.0 is present (assessment, scope, confidence, PII, testHint, risk, source paths, old registers)', not rem,
          'none present' if not rem else '%d present, first: %s' % (len(rem), '; '.join('%s (%s)' % (p, why) for p, _, why in rem[:6])), 8)

    # 1c. field basis
    bm = {}
    if os.path.exists(basis_path):
        bm = json.load(open(basis_path, encoding='utf-8'))
        known = set(bm.get('fields', {}))
        tops = {p.split('.')[0].split('[')[0] for p in known}
        ancestors = set()                                   # a key path that only has declared descendants (objects[].source) is known too
        for k in known:
            segs, cur = k.split('.'), ''
            for i, seg in enumerate(segs[:-1]):
                cur = seg if i == 0 else cur + '.' + seg
                ancestors.add(cur)
                if cur.endswith('[]'):
                    ancestors.add(cur[:-2])
            if segs[-1].endswith('[]') or True:
                ancestors.add(k[:-2] if k.endswith('[]') else k)

        def is_known(p):
            if '.' not in p and '[' not in p:
                return p in tops
            if p in ancestors:
                return True
            parts, cur = p.split('.'), ''
            for i, seg in enumerate(parts):
                cur = seg if i == 0 else cur + '.' + seg
                if cur in known or (cur + '[]') in known or (cur.endswith('[]') and cur[:-2] in known):
                    return True
            return False
        unknown = sorted({p for p in key_paths(inv) if not is_known(p)})
        soft(['%d undeclared, e.g. %s' % (len(unknown), ', '.join(unknown[:6]))] if unknown else [], 'all %d declared' % len(set(key_paths(inv))),
             'Every field path is declared in field-basis.json (observed, derived, interpreted or mixed)', 8)
        miss = []
        for reg in bm.get('recordLevelBasisRequiredIn', []):
            for r in inv.get(reg, []):
                if isinstance(r, dict) and r.get('basis') not in ('observed', 'derived', 'interpreted'):
                    miss.append('%s %s' % (reg, r.get('id') or r.get('persona') or '?'))
        soft(miss, 'every record of %s carries basis' % ', '.join(bm.get('recordLevelBasisRequiredIn', [])), 'Every record of the registers that need a record-level basis carries one', 8)
    else:
        check('field-basis.json found', False, 'not found: %s' % basis_path)

    objs = inv.get('objects', [])
    by_id = {o['id']: o for o in objs if 'id' in o}

    # 2. counts vs baseline
    base = (inv.get('baseline') or {}).get('countsByType', {})
    actual = collections.Counter(o.get('type') for o in objs)
    diffs = []
    for t, n in base.items():
        if t in OUT_OF_PACKAGE_TYPES: continue
        if actual.get(t, 0) != n: diffs.append('%s baseline %d vs inventory %d' % (t, n, actual.get(t, 0)))
    for t, n in actual.items():
        if t not in base and t not in OUT_OF_PACKAGE_TYPES: diffs.append('%s inventory %d not in baseline' % (t, n))
    explained = bool((inv.get('baseline') or {}).get('reconciliation'))
    check('Inventory count per type = baseline count (Pass 0), or every difference is explained', not diffs,
          'no differences' if not diffs else '; '.join(diffs[:6]) + (' (reconciliation notes present, but each difference must be named)' if explained else ''), 8)
    zero_missing = [t for t in CATALOG_TYPES if t not in base]
    soft(zero_missing, 'all %d catalog types counted' % len(CATALOG_TYPES), 'Every catalog type has a count in the baseline, zeros included', 8)
    check('No object of deprecated type "queryRule" (use expressionRule; the subtype says queryOnly)', 'queryRule' not in actual,
          'none' if 'queryRule' not in actual else '%d queryRule objects' % actual['queryRule'])

    # 3. object completeness
    miss = []
    for o in objs:
        for f in ('purpose', 'businessCapability', 'status', 'source'):
            if not o.get(f): miss.append('%s.%s' % (o.get('id'), f))
    check('Every object has purpose, capability, status and source (origin)', not miss,
          'all %d objects complete' % len(objs) if not miss else '%d gaps, first: %s' % (len(miss), ', '.join(miss[:6])))
    noorig = [o['id'] for o in objs if not (o.get('source') or {}).get('origin')]
    badorig = [o['id'] for o in objs if (o.get('source') or {}).get('origin') not in (None, 'mcp', 'export', 'out-of-package')]
    check('source.origin is set (mcp | export | out-of-package); a missing origin is only a WARNING', not badorig,
          ('WARNING: %d of %d objects have no source.origin, e.g. %s' % (len(noorig), len(objs), ', '.join(noorig[:4]))) if noorig and not badorig else
          ('invalid origin on: %s' % ', '.join(badorig[:5]) if badorig else 'all %d objects have source.origin' % len(objs)))
    leak = sorted(set(find_target_keys(inv, '')))
    check('Core is free of target-technology fields (hint, component, postgresType, targetHint, replacementHint, objects[].target); they belong in target-hints.json', not leak,
          'none' if not leak else 'found: ' + ', '.join(leak[:8]))
    if os.path.exists(hints_path):
        try:
            ov = json.load(open(hints_path, encoding='utf-8'))
            dang = [i for i in ov.get('objects', {}) if i not in by_id]
            dang += ['stateModels.' + i for i in ov.get('stateModels', {}) if i not in {s.get('id') for s in inv.get('stateModels', [])}]
            dang += ['dataModel.' + c for c in ov.get('dataModel', {}) if c not in {d.get('cdt') for d in inv.get('dataModel', [])}]
            dang += ['configuration.' + c for c in ov.get('configuration', {}) if c not in {x.get('key') for x in inv.get('configuration', [])}]
            dang += ['plugins.' + c for c in ov.get('plugins', {}) if c not in {x.get('id') for x in inv.get('plugins', [])}]
            check('Optional target-hints.json overlay refers only to existing objects, CDTs, state models, configuration keys and plugins', not dang,
                  'ok (%s: %d object hints)' % (os.path.basename(hints_path), len(ov.get('objects', {}))) if not dang else '%d dangling: %s' % (len(dang), ', '.join(dang[:5])))
        except ValueError as ex:
            check('Optional target-hints.json overlay is valid JSON', False, str(ex))

    # 3b. subtype and counts
    cand_objs = {c.get('objectId') for q in inv.get('candidateIssues', []) for c in q.get('components', []) if isinstance(c, dict)}
    fan_in_s, fan_out_s = collections.defaultdict(set), collections.defaultdict(set)
    for d in inv.get('dependencies', []):
        fan_out_s[d.get('from')].add((d.get('to'), d.get('kind')))
        fan_in_s[d.get('to')].add((d.get('from'), d.get('kind')))
    fan_in = {k: len(v) for k, v in fan_in_s.items()}
    fan_out = {k: len(v) for k, v in fan_out_s.items()}
    nosub = [o['id'] for o in objs if not str(o.get('subtype') or '').strip()]
    unk = [o['id'] for o in objs if o.get('subtype') == 'UNKNOWN' and o['id'] not in cand_objs]
    bad = []
    for o in objs:
        p, d = o.get('counts'), (o.get('details') or {})
        if not isinstance(p, dict) or any(isinstance(v, bool) or not isinstance(v, int) for v in p.values()):
            bad.append('%s.counts not a dict of integers' % o['id']); continue
        if o['type'] == 'processModel' and p.get('nodes') != len(d.get('nodes') or []): bad.append('%s nodes %s vs details %d' % (o['id'], p.get('nodes'), len(d.get('nodes') or [])))
        if o['type'] == 'site' and p.get('pages') != len(d.get('pages') or []): bad.append('%s pages %s vs details %d' % (o['id'], p.get('pages'), len(d.get('pages') or [])))
        if o['type'] == 'recordType' and p.get('fields') != len(d.get('fields') or []): bad.append('%s fields %s vs details %d' % (o['id'], p.get('fields'), len(d.get('fields') or [])))
        if p.get('ruleInputs') is not None and p['ruleInputs'] != len(o.get('inputs') or []): bad.append('%s ruleInputs %s vs inputs %d' % (o['id'], p['ruleInputs'], len(o.get('inputs') or [])))
        if p.get('fanIn') is not None and p['fanIn'] != fan_in.get(o['id'], 0): bad.append('%s fanIn %s vs %d distinct dependents' % (o['id'], p['fanIn'], fan_in.get(o['id'], 0)))
        if p.get('fanOut') is not None and p['fanOut'] != fan_out.get(o['id'], 0): bad.append('%s fanOut %s vs %d distinct precedents' % (o['id'], p['fanOut'], fan_out.get(o['id'], 0)))
    probs = (['%d without subtype, e.g. %s' % (len(nosub), ', '.join(nosub[:4]))] if nosub else []) + \
            (['%d UNKNOWN subtype without a candidate issue naming the object, e.g. %s' % (len(unk), ', '.join(unk[:4]))] if unk else []) + \
            (['%d counts mismatches, first: %s' % (len(bad), '; '.join(bad[:3]))] if bad else [])
    check('Every object has a subtype (UNKNOWN only with a candidate issue) and counts that match its details and the dependency graph', not probs,
          'all %d objects have subtype and consistent counts' % len(objs) if not probs else ' | '.join(probs))

    # 4. referential integrity
    known = set(by_id)
    for reg, key in (('businessRules', 'id'), ('stateModels', 'id'), ('executionPatterns', 'id'), ('couplings', 'id'),
                     ('externalInterfaces', 'id'), ('interfaceFlows', 'id'), ('candidateIssues', 'id'), ('candidateRisks', 'id'), ('testBasis', 'id'),
                     ('journeys', 'id'), ('capabilities', 'id'), ('personas', 'id')):
        for r in inv.get(reg, []):
            if key in r: known.add(r[key])
    for sm in inv.get('stateModels', []):
        for tr in sm.get('transitions', []): known.add(tr.get('id'))
    bad = []

    def chk(ids, where):
        for i in ids if isinstance(ids, list) else [ids]:
            if isinstance(i, str) and ID_PREFIX.match(i) and i not in known: bad.append('%s -> %s' % (where, i))
    for d in inv.get('dependencies', []): chk([d.get('from'), d.get('to')], 'dependency')
    for o in objs: chk(o.get('businessRuleIds', []), o['id'] + '.businessRuleIds')
    for r in inv.get('businessRules', []): chk(r.get('objectIds', []) + [r.get('capabilityId', '')], r['id'])
    for sm in inv.get('stateModels', []):
        for tr in sm.get('transitions', []): chk(tr.get('objectIds', []) + tr.get('ruleIds', []), tr.get('id', sm['id']))
        for p in sm.get('problems', []): chk(p.get('issueId', ''), sm['id'] + '.problem')
    for l in inv.get('candidateIssues', []): chk([c.get('objectId', '') for c in l.get('components', []) if isinstance(c, dict)], l['id'])
    for l in inv.get('candidateRisks', []):
        chk([c.get('objectId', '') for c in l.get('components', []) if isinstance(c, dict)] + l.get('relatedIssues', []), l['id'])
    for j in inv.get('journeys', []):
        for s in j.get('steps', []): chk(s.get('objectIds', []), j['id'])
    for e in inv.get('executionPatterns', []): chk(e.get('objectIds', []), e['id'])
    for e in inv.get('couplings', []): chk(e.get('writers', []) + e.get('readers', []), e['id'])
    for e in inv.get('externalInterfaces', []): chk(e.get('objectIds', []), e['id'])
    for e in inv.get('interfaceFlows', []):
        chk(e.get('objectId'), e['id'])
        for u in e.get('upstream', []) + e.get('downstream', []) + e.get('inner', []):
            if isinstance(u, dict): chk(u.get('objectId', ''), e['id'])
    for e in inv.get('testBasis', []): chk(e.get('covers', []), e['id'])
    check('Every referenced ID (objects, rules, transitions, candidate issues, patterns, capabilities...) exists', not bad,
          'all IDs resolve' if not bad else '%d dangling, first: %s' % (len(bad), '; '.join(bad[:6])), 1)
    unres = [u for u in inv.get('unresolvedReferences', []) if u.get('foundIn') not in by_id]
    check('Every unresolved reference points at an existing object', not unres, 'ok' if not unres else '%d with unknown foundIn' % len(unres), 1)

    # 4b. derived registers equal their inverses; status
    inv_prec = collections.defaultdict(set)
    inv_dep = collections.defaultdict(set)
    inbound = set()
    for d in inv.get('dependencies', []):
        inv_prec[d['from']].add((d['to'], d['kind']))
        inv_dep[d['to']].add((d['from'], d['kind']))
        if d['from'] != d['to']: inbound.add(d['to'])
    prob, prob_soft = [], []
    for o in objs:
        if {(x['id'], x['kind']) for x in o.get('precedents', [])} != inv_prec.get(o['id'], set()): prob.append('%s precedents' % o['id'])
        if {(x['id'], x['kind']) for x in o.get('dependents', [])} != inv_dep.get(o['id'], set()): prob.append('%s dependents' % o['id'])
    br_of = collections.defaultdict(set)
    for b in inv.get('businessRules', []):
        for i in b.get('objectIds', []): br_of[i].add(b['id'])
    for o in objs:
        if set(o.get('businessRuleIds', [])) != br_of.get(o['id'], set()): prob_soft.append('%s businessRuleIds' % o['id'])
    for c in inv.get('capabilities', []):
        want = {o['id'] for o in objs if str(o.get('businessCapability', '')).split(' ')[0] == c['id']}
        if 'objectIds' in c and set(c['objectIds']) != want: prob_soft.append('%s objectIds' % c['id'])
    check('precedents and dependents are the exact inverse of the dependencies', not prob, 'ok' if not prob else '%d differ, first: %s' % (len(prob), ', '.join(prob[:5])))
    soft(prob_soft, 'ok', 'businessRuleIds and capabilities[].objectIds are the exact inverses of the rule and capability references')
    entry = {e.get('objectId') for e in inv.get('entryPoints', [])}
    st = [o['id'] for o in objs if (o.get('status') == 'unreferenced') != (o['id'] not in inbound and o['id'] not in entry and o.get('type') not in ('application', 'folder'))]
    soft(st, 'status agrees with the graph for all %d objects' % len(objs), 'status is unreferenced exactly when no dependency edge points to the object and it is no entry point (application and folders exempt)')

    # 5. journeys / entry points
    in_journey = set()
    for j in inv.get('journeys', []):
        for s in j.get('steps', []): in_journey.update(s.get('objectIds', []))
    not_j = [e.get('objectId') for e in inv.get('entryPoints', []) if e.get('objectId') not in in_journey]
    pm_tasks = []
    for o in objs:
        if o.get('type') == 'processModel':
            nodes = (o.get('details') or {}).get('nodes', [])
            if any((n.get('taskForm') or 'User Input' in str(n.get('cls', ''))) for n in nodes) and o['id'] not in in_journey: pm_tasks.append(o['id'])
    check('Every entry point appears in a journey; every process model with user tasks appears in a journey', not not_j and not pm_tasks,
          'ok' if not (not_j or pm_tasks) else 'entry points not in journeys: %s; process models with tasks not in journeys: %s' % (not_j[:5], pm_tasks[:5]))

    # 6. candidate issues, state machines, personas
    cands = {l['id']: l for l in inv.get('candidateIssues', [])}
    nodef = [sm['id'] + ':' + p.get('type', '?') for sm in inv.get('stateModels', []) for p in sm.get('problems', []) if p.get('issueId') not in cands]
    badkeys = sorted({k for l in cands.values() for k in l if re.search(r'(?i)^(fix|recommend|propos|remediat|solution)', k)})
    check('Every state-machine problem has a candidate issue; no candidate issue carries a fix or recommendation field', not (nodef or badkeys),
          'ok (%d candidate issues, %d state machines)' % (len(cands), len(inv.get('stateModels', []))) if not (nodef or badkeys) else
          'problems without candidate issue: %s; fix-like keys: %s' % (nodef[:4], badkeys[:4]), 6)
    cbad = []
    for l in cands.values():
        typ_by_id = 'Defect Candidate' if str(l['id']).startswith('LD-') else 'Open Question'
        if l.get('type') != typ_by_id: cbad.append('%s type %r does not match its id prefix' % (l['id'], l.get('type')))
        src = l.get('source')
        if src not in SOURCES: cbad.append('%s source %r unknown' % (l['id'], src)); continue
        if (src == 'suspicious-behavior') != (l.get('type') == 'Defect Candidate'): cbad.append('%s: only suspicious-behavior is a Defect Candidate' % l['id'])
        if l.get('type') == 'Defect Candidate' and l.get('category') not in CATEGORIES: cbad.append('%s Defect Candidate without a valid category' % l['id'])
        if l.get('type') == 'Open Question' and l.get('category'): cbad.append('%s Open Question must not carry a category' % l['id'])
        owners = [x.strip() for x in str(l.get('owner', '')).split(',') if x.strip()]
        if not owners or any(x not in OWNERS for x in owners): cbad.append('%s owner %r not valid' % (l['id'], l.get('owner')))
        if not isinstance(l.get('blocker'), bool): cbad.append('%s blocker is not true/false' % l['id'])
        if l.get('type') == 'Defect Candidate' and l.get('blocker'): cbad.append('%s a Defect Candidate is never a blocker' % l['id'])
    check('Candidate issues: type matches the id prefix and the source, valid owner and blocker, category only on Defect Candidates', not cbad,
          'ok (%d)' % len(cands) if not cbad else '%d problem(s), first: %s' % (len(cbad), '; '.join(cbad[:5])), 6)
    ncomp = [l['id'] for l in list(cands.values()) + inv.get('candidateRisks', []) if not [c for c in l.get('components', []) if isinstance(c, dict) and c.get('objectId') in by_id]]
    noev = [l['id'] for l in list(cands.values()) + inv.get('candidateRisks', []) if not str(l.get('evidence') or '').strip()]
    soft((['without component: %s' % ncomp[:4]] if ncomp else []) + (['without evidence: %s' % noev[:4]] if noev else []), 'ok',
         'Every candidate issue and candidate risk lists at least one existing component and has evidence', 2)
    pers = inv.get('personas', [])
    generic = [p for p in pers if p.get('generic')]
    real = [p for p in pers if not p.get('generic')]
    pprob = [p['id'] + ' generic persona without remark' for p in generic if not str(p.get('remark') or '').strip()]
    if any(p['id'] == 'PER-USER' for p in generic) and real: pprob.append('PER-USER is the fallback only: real personas exist')
    if any(p['id'] == 'PER-USER' for p in generic) and not any(l.get('source') in ('access-denied', 'missing-property') and 'persona' in str(l.get('description', '')).lower() for l in cands.values()):
        pprob.append('PER-USER fallback without a candidate issue about missing persona data')
    check('Generic personas (USER, SYSTEM) carry the remark; USER only as the fallback, with its candidate issue', not pprob, 'ok' if not pprob else '; '.join(pprob[:4]))

    # 6b. evidence on interpreted records
    ev = []
    for b in inv.get('businessRules', []):
        if not str(b.get('evidence') or '').strip(): ev.append('rule %s' % b['id'])
    for e in inv.get('executionPatterns', []):
        if not str(e.get('evidence') or '').strip(): ev.append('pattern %s' % e['id'])
        if not str(e.get('explanation') or '').strip(): ev.append('pattern %s explanation' % e['id'])
    for sm in inv.get('stateModels', []):
        for p in sm.get('problems', []):
            if not str(p.get('evidence') or '').strip(): ev.append('state problem %s' % sm['id'])
    for o in objs:
        if (o.get('basis') or {}).get('purpose') == 'interpreted' and not str(o.get('evidence') or '').strip(): ev.append('object %s purpose' % o['id'])
    for l in inv.get('businessRules', []) + inv.get('executionPatterns', []) + list(cands.values()) + inv.get('candidateRisks', []):
        if len(str(l.get('evidence') or '')) > 200: ev.append('%s evidence longer than 200 chars' % l.get('id'))
    soft(ev, 'every interpreted record carries evidence', 'Every interpreted record (business rule, pattern, state problem, interpreted purpose) carries an evidence quote of at most 200 characters', 3)

    # 7. groups / plugins / config / security
    gnames = {o['name'] for o in objs if o.get('type') == 'group'}
    used = {g.get('group') for g in inv.get('groupUsage', [])}
    check('Every group is used somewhere (groupUsage), or flagged', not (gnames - used), 'ok' if not (gnames - used) else 'groups without usage entry: %s' % sorted(gnames - used)[:5])
    envc = [o['id'] for o in objs if o.get('type') == 'constant' and o.get('environmentSpecific')]
    cfg_ids = {c.get('objectId') for c in inv.get('configuration', [])}
    check('Every environment-specific constant is in the configuration register', not (set(envc) - cfg_ids),
          'ok (%d)' % len(envc) if not (set(envc) - cfg_ids) else 'missing: %s' % sorted(set(envc) - cfg_ids)[:5])
    plug = [o['id'] for o in objs if o.get('type') == 'plugin']
    check('Every plugin object is described in the plugins register', len(inv.get('plugins', [])) >= len(plug), '%d plugin objects, %d register entries' % (len(plug), len(inv.get('plugins', []))))

    # 8. coverage
    flows = {f.get('objectId'): f for f in inv.get('interfaceFlows', [])}
    orphan_ids = {o.get('id') for o in inv.get('orphans', [])}
    ifaces = [o['id'] for o in objs if o.get('type') == 'interface']
    noflow = [i for i in ifaces if (i not in flows or not flows[i].get('upstream')) and i not in orphan_ids]
    check('Every interface has a flow entry with at least one upstream, or is flagged as orphan', not noflow,
          'ok (%d interfaces)' % len(ifaces) if not noflow else '%d of %d interfaces without upstream/flow entry, e.g. %s' % (len(noflow), len(ifaces), ', '.join(noflow[:5])))
    badcp = [c['id'] for c in inv.get('couplings', []) if not (c.get('writers') or c.get('readers'))]
    check('Every coupling has at least a writer or a reader', not badcp, '%d couplings' % len(inv.get('couplings', [])) if not badcp else 'empty: %s' % badcp[:5])
    cand_path = os.path.join(work, 'candidates-patterns.json')
    if os.path.exists(cand_path):
        cc = json.load(open(cand_path, encoding='utf-8'))
        cid = {c['candidateId'] for c in (cc.get('candidates', []) if isinstance(cc, dict) else cc)}
        handled = {e.get('candidateId') for e in inv.get('executionPatterns', [])} | {c for e in inv.get('executionPatterns', []) for c in e.get('candidateIds', [])} | {d.get('candidateId') for d in inv.get('dismissedCandidates', [])}
        open_c = sorted(cid - handled)
        check('Every script-found pattern candidate is confirmed, merged or dismissed with a reason', not open_c,
              '%d candidates, all handled' % len(cid) if not open_c else '%d of %d candidates unhandled, e.g. %s' % (len(open_c), len(cid), ', '.join(open_c[:6])))
    else:
        check('Every script-found pattern candidate is confirmed, merged or dismissed with a reason', False, 'work/candidates-patterns.json not found: run tools/inv_candidates.py first')
    covered = set()
    for t in inv.get('testBasis', []): covered.update(t.get('covers', []))
    need = [r['id'] for r in inv.get('businessRules', [])]
    need += [tr['id'] for sm in inv.get('stateModels', []) for tr in sm.get('transitions', [])]
    need += [e['id'] for e in inv.get('executionPatterns', [])]
    need += [e['id'] for e in inv.get('externalInterfaces', [])]
    need += [l['id'] for l in cands.values() if l.get('type') == 'Defect Candidate']
    need += ['SEC-%d' % (i + 1) for i in range(len(inv.get('securityMatrix', [])))]
    unc = [n for n in need if n not in covered]
    soft(['%d of %d items without a test basis entry (%d entries exist), e.g. %s' % (len(unc), len(need), len(inv.get('testBasis', [])), ', '.join(unc[:6]))] if unc else [],
         'all %d items covered by %d test basis entries' % (len(need), len(inv.get('testBasis', []))),
         'Test basis covers every business rule, transition, execution pattern, external interface, Defect Candidate and role x action row')
    nojs = [t['id'] for t in inv.get('testBasis', []) if not (t.get('expectedLegacy') and t.get('observe'))]
    soft((['no test basis entries'] if not inv.get('testBasis') else []) + (['incomplete: %s' % nojs[:5]] if nojs else []), 'ok',
         'Every test basis entry states the expected legacy result and how to observe it')
    text_of = {b['id']: b['statement'] for b in inv.get('businessRules', [])}
    text_of.update({e['id']: e.get('explanation') for e in inv.get('executionPatterns', []) if e.get('explanation')})
    mism = []
    for t in inv.get('testBasis', []):
        if len(t.get('covers', [])) == 1 and t['covers'][0] in text_of and t.get('expectedLegacy') != text_of[t['covers'][0]]:
            mism.append(t['id'])
    soft(mism, 'expectedLegacy equals the text of the record it covers', 'expectedLegacy is copied from the statement or explanation it covers (no drift)')

    # 8b. integration call facts (method, path, timeout, errorHandling): observed text or UNKNOWN; UNKNOWN needs a candidate issue naming the integration
    ei_bad, ei_unk = [], []
    for e in inv.get('externalInterfaces', []):
        for f in ('method', 'path', 'timeout', 'errorHandling'):
            v = e.get(f)
            if f in e and (not isinstance(v, str) or not v.strip()):
                ei_bad.append('%s.%s' % (e['id'], f))
            elif v == 'UNKNOWN' and e.get('locality') == 'external' and e.get('objectIds') and not any(o in cand_objs for o in e['objectIds']):
                ei_unk.append('%s.%s' % (e['id'], f))
    check('externalInterfaces call facts (method, path, timeout, errorHandling) are observed text or UNKNOWN', not ei_bad, 'ok' if not ei_bad else '%d empty or non-text value(s): %s' % (len(ei_bad), ', '.join(ei_bad[:5])))
    soft(ei_unk, 'every UNKNOWN call fact of an external interface has a candidate issue naming its integration', 'Every UNKNOWN call fact of an external interface has a candidate issue naming the integration object')

    # 9. unknowns, registry codes and secrets
    unk = [o['id'] for o in objs if 'UNKNOWN' in json.dumps({k: v for k, v in o.items() if k not in ('details', 'subtype')}, ensure_ascii=False) and o['id'] not in cand_objs]
    check('Every object containing UNKNOWN has a candidate issue naming it', not unk, 'ok' if not unk else '%d objects with UNKNOWN but no candidate issue: %s' % (len(unk), ', '.join(unk[:5])), 5)
    codes = [p for p, s in walk_strings(inv) if REGISTRY_CODE.search(s)]
    check('No KI-, GR- or RK- registry code appears in the inventory (the registry allocates them; the inventory carries temporary ids)', not codes,
          'none' if not codes else '%d found, first: %s' % (len(codes), ', '.join(codes[:4])), 6)
    hits = []
    for p, s in walk_strings(inv):
        for name, rx in SECRET_PATTERNS:
            if rx.search(s): hits.append('%s (%s)' % (p, name))
    hits += ['%s (name looks like a secret, value is not masked)' % x for x in secret_pairs(inv)]
    check('No secrets in the inventory (key shapes, credential assignments, JWTs, private keys, secret-named constants with a clear value)', not hits,
          'no secret-like values found' if not hits else '%d hit(s), first: %s' % (len(hits), '; '.join(hits[:4])))

    # 9b. forbidden technology terms in business fields (self-check item 4; list = criteria 4.3 / stack.md)
    fb_high, fb_low = forbidden_term_hits(inv)
    low_note = (' (%d low-severity implementation term(s) not counted, first: %s)' % (len(fb_low), '; '.join(fb_low[:3]))) if fb_low else ''
    soft(fb_high, 'none in objects[].purpose/description, businessRules[].statement, capabilities[].description' + low_note,
         'No forbidden product, framework or language name in business-language fields', 4)

    # 10. manifest and run manifest
    mp = os.path.join(work, 'sourceManifest.json')
    if os.path.exists(mp):
        man = json.load(open(mp, encoding='utf-8')).get('objects', {})
        nom = [o['id'] for o in objs if o.get('uuid') and o['uuid'] not in man and (o.get('source') or {}).get('origin') != 'out-of-package']
        soft(nom, 'sourceManifest.json lists all %d objects' % len(objs), 'sourceManifest.json lists every object (evidence checks resolve files through it)')
    else:
        soft(['work/sourceManifest.json not found'], '', 'sourceManifest.json lists every object (evidence checks resolve files through it)')
    run_path = os.path.join(work, 'run.json')
    if os.path.exists(run_path):
        run = json.load(open(run_path, encoding='utf-8'))
        read = ' '.join(g.get('file', '') if isinstance(g, dict) else str(g) for g in run.get('guidesRead', []))
        required = sorted(os.path.basename(f) for sub in ('passes', 'catalogs', 'schema') for f in glob.glob(os.path.join(guides_dir, sub, '*.md')))
        miss = [g for g in required if g not in read] if required else ([] if run.get('guidesRead') else ['(no guides logged)'])
        check('run.json logs the guides read for each pass', not miss, 'all %d guides logged' % max(len(required), len(run.get('guidesRead', []))) if not miss else 'not logged: %s' % ', '.join(miss))
    else:
        check('run.json logs the guides read for each pass', False, 'work/run.json not found')

    write_outputs(gate, items, args, work, out_json, inv, inv_dir, schema_path, len(objs))
    return 0 if all(g['passed'] for g in gate) else 1


def write_outputs(gate, items, args, work, out_json, inv=None, inv_dir='', schema_path='', n_objs=0):
    npass = sum(g['passed'] for g in gate)
    if inv is not None:
        print('Inventory: %s   schema file: %s   inventory schemaVersion: %s   objects: %d' % (os.path.basename(inv_dir), os.path.basename(schema_path), inv.get('schemaVersion', '1.x'), n_objs))
    for g in gate:
        print('[%s] %s\n       %s' % ('PASS' if g['passed'] else 'FAIL', g['check'], g['evidence']))
    print('\n%d of %d checks passed' % (npass, len(gate)))
    self_items = []
    for n in (1, 2, 3, 4, 5, 6, 7, 8):
        cs = items.get(n, [])
        if n == 7:                              # groups are project-level (Phase G3, ki_groups.py check): never computed per inventory
            self_items.append({'n': 7, 'passed': None, 'applicable': False, 'counts': {'checks': 0}, 'failures': [],
                               'note': 'not applicable at inventory level: group checks run in Phase G3 (ki_groups.py check) on the project registry'})
            continue
        self_items.append({'n': n, 'passed': all(c['passed'] for c in cs) if cs else True, 'counts': {'checks': len(cs)},
                           'failures': [c['evidence'] for c in cs if not c['passed']]})
    doc = {'schemaVersion': '1.0', 'writtenBy': 'inv_validate.py --write-gate', 'ts': datetime.datetime.now().replace(microsecond=0).isoformat(),
           'passed': npass == len(gate), 'checks': gate,
           'selfCheck': {'note': 'item 4 = forbidden terms (computed here); item 7 = groups (Phase G3, not applicable at inventory level, passed is null)', 'items': self_items}}
    if '--write-gate' in args:
        os.makedirs(work, exist_ok=True)
        p = os.path.join(work, 'quality-gate.json')
        tmp = p + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(doc, f, indent=1, ensure_ascii=False)
            f.flush()
        os.replace(tmp, p)
        print('quality gate written to', p)
    if out_json:
        with open(out_json, 'w', encoding='utf-8') as f:
            json.dump(doc, f, indent=1, ensure_ascii=False)


if __name__ == '__main__':
    sys.exit(main())
