#!/usr/bin/env python3
"""Rule-based candidate detectors for the inventory (no model, no judgement, no application names).

Usage: python -I inv_detect.py <parsed.json> <out.json> [--capture <MCP capture dir>] [--export <export dir>]

Reads parsed.json (from inv_parse.py or inv_mcp_normalize.py) and the SAIL text where available, and writes
  businessRuleCandidates: conditions, group checks, validations, thresholds, routing, with a verbatim quote and a location
  defectCandidates: pointers to suspicious patterns (constant gateway conditions, gateways without default path, integration results
                    never evaluated, empty process models, commented-out code, literals equal to a constant, duplicate names ...).
                    They become Defect Candidates (candidate issues, source suspicious-behavior, with a category) only when the agent confirms them.
Every entry is a DRAFT for the agent to confirm, edit or dismiss (status 'draft'). Nothing is dropped and nothing is
decided here: a candidate is a pointer to evidence, never a finding and never a confirmed defect.
"""
import sys, os, re, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inv_src import load_sail, strip_comments, strip_strings, first_arg, squash, line_of  # noqa: E402

GATEWAY = ('XOR', 'OR')
START_END = ('Start Node', 'End Node')
SECRET_NAME = re.compile(r'(API_?KEY|SECRET|PASSWORD|PASSWD|TOKEN|PRIVATE_?KEY|CREDENTIAL)', re.I)
GROUP_FN = re.compile(r'(?i)\b(?:a!)?isusermemberofgroup\b|\busergroups?\s*\(|\bgetgroupsforuser\b')
VALID_RX = re.compile(r'\b(validations|validationGroup|a!validationMessage|required)\s*:')
CMP_NUM = re.compile(r'(?:[<>]=?|<>)\s*-?\d+(?:\.\d+)?|-?\d+(?:\.\d+)?\s*(?:[<>]=?|<>)')
IF_RX = re.compile(r'(?<![A-Za-z0-9_!])(?:a!)?(if|match)\s*\(')
WRITE_RX = re.compile(r'\b(writeToDataStoreEntity|writeToMultipleDataStoreEntities|deleteFromDataStoreEntities|writeRecords|deleteRecords|startProcess|completeTask|sendEmail|syncRecords|updateConstant)\b')
LIT_CMP = re.compile(r'(?:=|<>)\s*"([^"]{3,40})"|"([^"]{3,40})"\s*(?:=|<>)')
SECRET_PATTERNS = [('aws-access-key-id', re.compile(r'\bAKIA[0-9A-Z]{16}\b')), ('google-api-key', re.compile(r'\bAIza[0-9A-Za-z_\-]{30,}\b')),
                   ('private-key-block', re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----')), ('password-assignment', re.compile(r'(?i)\bpassword\s*[:=]\s*"[^"\s]{4,}"'))]
ADDR_RX = re.compile(r'''["'][^"'\s]{0,40}@[A-Za-z0-9-]+(?:\.[A-Za-z]{2,})+''')
NUM_RX = re.compile(r'(?<![\w.!])(\d{3,})(?![\w.])')

# Layout functions that indicate an interface (not an expression rule)
LAYOUT_FNS = re.compile(
    r'(?<![A-Za-z0-9_!])(?:a!)?(formLayout|columnsLayout|sectionLayout|cardLayout|sideBySideLayout|'
    r'billboardLayout|buttonArrayLayout|milestoneLayout|pieLayout|stackedSeriesLayout|'
    r'textField|paragraphField|pickerField|dropdownField|radioButtonField|checkboxField|'
    r'dateField|userPickerField|imageField|fileUploadField|linkField|buttonArrayField|'
    r'richTextDisplayField|richTextDisplayImage|pagingGrid|readOnlyGrid|editableGrid|'
    r'linkField|submitLayout|validationGroup|recordActionField|documentDownloadField)\b'
)
# Record views calling a single rule without arguments
RULE_CALL_NO_ARGS = re.compile(r'rule!\s*(\w+)\s*\(\s*\)')
# Dashboards: interfaces with no inputs
DASHBOARD_INDICATORS = re.compile(r'(?i)\b(dashboard|home\s*page|landing|overview|summary)\b')


class Out:
    def __init__(self):
        self.br, self.df = [], []

    def b(self, obj, kind, loc, quote, note=''):
        self.br.append({'id': 'BRC-%04d' % (len(self.br) + 1), 'family': kind, 'objectUuid': obj['uuid'], 'objectName': obj['name'],
                        'location': loc, 'quote': squash(quote), 'note': note, 'status': 'draft'})

    def d(self, obj, kind, loc, quote, note=''):
        self.df.append({'id': 'DFC-%04d' % (len(self.df) + 1), 'family': kind, 'objectUuid': obj['uuid'], 'objectName': obj['name'],
                        'location': loc, 'quote': squash(quote), 'note': note, 'status': 'draft'})


def iter_text_files(roots):
    for key in ('capture', 'export'):
        r = roots.get(key)
        if not r:
            continue
        for d, _, fs in os.walk(r):
            for f in fs:
                if f.lower().endswith(('.xml', '.json', '.sail', '.properties', '.txt')) and os.path.getsize(os.path.join(d, f)) < 2000000:
                    yield os.path.join(d, f), os.path.relpath(os.path.join(d, f), r).replace(os.sep, '/')


def const_numbers(objs):
    out = {}
    for o in objs.values():
        if o['kind'] == 'constant':
            for v in o.get('const_values') or []:
                if re.fullmatch(r'\d{3,}', str(v)):
                    out.setdefault(str(v), o['name'])
    return out


def conditions(node):
    """[(expression, target node id)] of a gateway, from the decision block (MCP) or the expression/node parameters (export)"""
    dec = node.get('decision')
    if isinstance(dec, dict) and dec.get('conditions'):
        return [(c.get('expression') or '', str(c.get('targetNodeId'))) for c in dec['conditions']]
    ex = node.get('exprs') or []
    exprs = [e.get('expr') or '' for e in ex if e.get('param') in ('expression',)]
    tgts = [e.get('value') or '' for e in ex if e.get('param') == 'node']
    return list(zip(exprs, tgts)) if exprs else []


def default_node(node):
    dec = node.get('decision')
    if isinstance(dec, dict) and dec.get('defaultNodeId') not in (None, ''):
        return str(dec['defaultNodeId'])
    for e in node.get('exprs') or []:
        if e.get('param') == 'defaultNode':
            return str(e.get('value') or '')
    return ''


def is_true(expr):
    return re.sub(r'[\s=]', '', expr or '').lower() in ('true', 'true()')


def detect_pm(pm, o, objs, out):
    nodes = pm.get('nodes') or {}
    pname = pm['name']
    all_expr = ' '.join((e.get('expr') or '') for n in nodes.values() for e in (n.get('exprs') or []))
    if nodes and all(n.get('cls') in START_END for n in nodes.values()):
        out.d(o, 'empty-process-model', pname, pname, 'only start and end nodes')
    blob = all_expr + ' ' + ' '.join(str(x) for n in nodes.values() for x in (n.get('outputs') or []))
    for v in pm.get('pvs') or []:
        if v.get('name') and not re.search(r'(?<![\w])%s(?![\w])' % re.escape(v['name']), blob):
            out.d(o, 'unused-process-variable', '%s / %s "%s"' % (pname, 'parameter' if v.get('parameter') else 'variable', v['name']), v['name'],
                  'declared but not read or written by any node expression or output')
    for nid, n in nodes.items():
        loc = '%s / node %s "%s"' % (pname, nid, n.get('name'))
        flows = {str(f.get('to')): f.get('label') or '' for f in (n.get('flows') or [])}
        if n.get('cls') in GATEWAY:
            conds = conditions(n)
            for expr, tgt in conds:
                if expr.strip():
                    out.b(o, 'gateway-condition', loc + ' / condition', expr, 'target node %s, label "%s"' % (tgt, flows.get(tgt, '')))
                if is_true(expr):
                    out.d(o, 'constant-condition', loc, expr, 'condition is the constant true; path to node %s labelled "%s"; default path labels: %s'
                          % (tgt, flows.get(tgt, ''), sorted(set(v for k, v in flows.items() if k != tgt))))
            dn = default_node(n)
            if conds and dn in ('', '-1', 'None'):
                out.d(o, 'no-default-path', loc, n.get('name') or '', 'gateway has conditions but no default path')
        if n.get('cls') == 'Call Integration':
            for outp in n.get('outputs') or []:
                m = re.match(r'(\w+):AC!(Success|Error)\b', str(outp))
                if m and not re.search(r'pv!%s\b' % re.escape(m.group(1)), all_expr):
                    out.d(o, 'integration-result-not-evaluated', loc, str(outp), 'the %s flag is stored in pv %s but no expression of the model reads it' % (m.group(2), m.group(1)))
        for a in (n.get('assignees') or []):
            t = a.get('text') if isinstance(a, dict) else str(a)
            if t:
                out.b(o, 'task-assignment', loc + ' / assignee', t, 'who receives the task')
        if n.get('timers'):
            out.b(o, 'timer', loc + ' / timer', json.dumps(n['timers'], default=str)[:200], 'timer on the node')


def detect_rule(o, text, consts, out):
    if not text:
        return
    clean = strip_strings(strip_comments(text))
    for m in IF_RX.finditer(clean):
        arg = first_arg(clean, m.end() - 1)
        if len(arg.strip()) >= 4:
            s = m.end()
            out.b(o, 'condition', '%s / line %d' % (o['name'], line_of(text, m.start())), text[s:s + len(arg)])
    for m in GROUP_FN.finditer(clean):
        out.b(o, 'group-check', '%s / line %d' % (o['name'], line_of(text, m.start())), text[max(0, m.start() - 20):m.start() + 120], 'authorization or visibility by group')
    for m in VALID_RX.finditer(clean):
        out.b(o, 'validation', '%s / line %d' % (o['name'], line_of(text, m.start())), text[m.start():m.start() + 120])
    for m in CMP_NUM.finditer(clean):
        out.b(o, 'threshold', '%s / line %d' % (o['name'], line_of(text, m.start())), text[max(0, m.start() - 40):m.end() + 20])
    has_write = bool(WRITE_RX.search(clean))
    if has_write and not GROUP_FN.search(clean):
        out.d(o, 'write-without-group-check', o['name'], '', 'the object contains a write or process start and no group check (weak signal: the check may be in a caller)')
    for m in re.finditer(r'/\*(.*?)\*/', text, flags=re.S):
        body = m.group(1)
        if len(body) >= 150 and re.search(r'[a-zA-Z!]\w*\s*\(', body) and ':' in body:
            out.d(o, 'commented-out-code', '%s / line %d' % (o['name'], line_of(text, m.start())), body, 'a comment that contains code')
    for m in NUM_RX.finditer(clean):
        if m.group(1) in consts:
            out.d(o, 'literal-equals-constant', '%s / line %d' % (o['name'], line_of(text, m.start())), text[max(0, m.start() - 40):m.end() + 20],
                  'the number %s equals the value of constant %s' % (m.group(1), consts[m.group(1)]))
    # NEW: record views calling a single rule without arguments
    rule_calls = RULE_CALL_NO_ARGS.findall(clean)
    if len(rule_calls) == 1 and not IF_RX.search(clean) and not WRITE_RX.search(clean) and not VALID_RX.search(clean):
        out.b(o, 'implicit-rule-call', '%s / line %d' % (o['name'], line_of(text, text.index('rule!')) if 'rule!' in text else 0),
              'rule!%s() with no arguments and no other logic' % rule_calls[0],
              'this interface/rule calls exactly one rule with no arguments: the called rule is likely a business rule')
    # NEW: dashboard detection (interface with no inputs)
    has_inputs = bool(o.get('inputs'))
    if not has_inputs and o.get('name') and DASHBOARD_INDICATORS.search(o['name']):
        out.b(o, 'dashboard', o['name'], 'name matches dashboard/home/landing/overview/summary and has no inputs',
              'dashboard or landing page candidate')
    elif not has_inputs and LAYOUT_FNS.search(clean):
        out.b(o, 'dashboard', o['name'], 'has layout functions but no inputs',
              'possible dashboard or site page (no rule inputs declared)')


def detect_record(o, objs, pms, out):
    ex = o.get('extra') or {}
    for kind in ('recordActions', 'relatedActions'):
        for a in ex.get(kind) or []:
            loc = '%s / %s "%s"' % (o['name'], kind, a.get('key'))
            for key in ('visibility', 'visible', 'visibilityExpression'):
                if str(a.get(key)).strip().lower() in ('false', '=false', 'false()'):
                    out.d(o, 'hidden-action', loc, str(a.get(key)), 'the action is never visible')
            pu = a.get('processModelUuid')
            if pu:
                pm = pms.get(pu)
                out.b(o, 'action-starts-process', loc, a.get('displayName') or a.get('key') or '', 'starts process model %s' % (pm['name'] if pm else pu))
                if pm and (pm.get('nodes') and all(n.get('cls') in START_END for n in pm['nodes'].values())):
                    out.d(o, 'action-starts-empty-process', loc, a.get('key') or '', 'the started process model has only start and end nodes')
    for r in o.get('roles') or []:
        for g in r.get('groups') or []:
            pass


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__); return 2
    parsed, outp = a[0], a[1]
    roots = {}
    for i, x in enumerate(a):
        if x == '--capture': roots['capture'] = a[i + 1]
        if x == '--export': roots['export'] = a[i + 1]
    j = json.load(open(parsed, encoding='utf-8'))
    objs, pms = j['objects'], j['processModels']
    consts = const_numbers(objs)
    out = Out()
    for u, o in objs.items():
        o.setdefault('uuid', u)
        if o['kind'] == 'rule':
            detect_rule(o, load_sail(o, roots), consts, out)
        elif o['kind'] == 'recordType':
            detect_record(o, objs, pms, out)
        elif o['kind'] == 'connectedSystem' and str((o.get('extra') or {}).get('authType')).lower() in ('none', ''):
            if (o.get('extra') or {}).get('authType') is not None:
                out.d(o, 'no-authentication', o['name'], 'authType=%s' % o['extra'].get('authType'), 'the connected system declares no authentication')
        elif o['kind'] == 'constant' and SECRET_NAME.search(o['name']):
            out.d(o, 'secret-like-constant', o['name'], o['name'], 'the name looks like a secret: check the raw data for a value in clear text')
    for u, pm in pms.items():
        o = objs.get(u) or {'uuid': u, 'name': pm['name'], 'kind': 'processModel'}
        detect_pm(pm, o, objs, out)
        # NEW: timer boundary detection on process model nodes
        for nid, n in (pm.get('nodes') or {}).items():
            timers = n.get('timers')
            if timers and isinstance(timers, list) and len(timers) > 0:
                out.b(o, 'timer', '%s / node %s "%s"' % (pm['name'], nid, n.get('name', '')),
                      json.dumps(timers, default=str)[:200],
                      'timer or escalation on process node')
    for u, o in objs.items():
        if o['kind'] in ('recordType', 'site', 'report') and o.get('file'):
            fp = None
            for key in ('export', 'capture'):
                if roots.get(key) and os.path.exists(os.path.join(roots[key], o['file'].split(';')[0].replace('/', os.sep))):
                    fp = os.path.join(roots[key], o['file'].split(';')[0].replace('/', os.sep))
            if fp:
                import html as _h
                t = _h.unescape(open(fp, encoding='utf-8', errors='replace').read())
                for m in ADDR_RX.finditer(t):
                    out.d(o, 'hard-coded-address', '%s / %s' % (o['name'], o['file'].split(';')[0]), t[max(0, m.start() - 30):m.end() + 20],
                          'e-mail domain or address written into a definition')
                    break
    lits = collections.defaultdict(set)
    for u, o in objs.items():
        if o['kind'] == 'rule':
            t = load_sail(o, roots)
            for m in LIT_CMP.finditer(strip_comments(t)):
                lit = m.group(1) or m.group(2)
                lits[lit].add((o['uuid'], o['name']))
            for m in re.finditer(r'"([^"\n]{3,80})"', strip_comments(t)):
                if re.search(r'@[\w-]+\.[a-z]{2,}|https?://', m.group(1)):
                    out.d(o, 'hard-coded-address', '%s / line %d' % (o['name'], line_of(t, m.start())), m.group(0), 'e-mail domain or URL written into logic')
    for u, pm in pms.items():
        for n in (pm.get('nodes') or {}).values():
            for e in n.get('exprs') or []:
                for m in LIT_CMP.finditer(e.get('expr') or ''):
                    lits[m.group(1) or m.group(2)].add((u, pm['name'] + ' / node ' + str(n.get('name'))))
    for lit, where in lits.items():
        if len(where) >= 3 and re.search(r'[A-Za-z]{3}', lit):
            for uu, nm in sorted(where):
                o = objs.get(uu) or {'uuid': uu, 'name': nm, 'kind': 'processModel'}
                out.d(o, 'repeated-literal', nm, lit, 'the text "%s" is compared in %d places: a status or code written as free text' % (lit, len(where)))
    for fpath, rel in iter_text_files(roots):
        t = open(fpath, encoding='utf-8', errors='replace').read()
        for name, rx in SECRET_PATTERNS:
            for m in rx.finditer(t):
                owner = next((o for o in objs.values() if o.get('file') and rel.endswith(o['file'].split(';')[0])), None) or {'uuid': 'file:' + rel, 'name': rel}
                out.d(owner, 'secret-in-source', rel, '%s %s***MASKED***' % (name, m.group(0)[:4]), 'a value of this shape sits in clear text in the source file (security finding; never copy the value)')
                break
    names = collections.defaultdict(list)
    for u, o in objs.items():
        if o['kind'] not in ('rulesFolder', 'folder', 'processModelFolder', 'application'):
            names[(o['kind'], o['name'])].append(o)
    for (k, nm), L in names.items():
        if len(L) > 1:
            for o in L:
                out.d(o, 'duplicate-name', nm, nm, '%d objects of kind %s share this name' % (len(L), k))
    res = {'source': parsed, 'counts': {'businessRuleCandidates': len(out.br), 'defectCandidates': len(out.df)},
           'byFamily': {'br': dict(collections.Counter(x['family'] for x in out.br)), 'defect': dict(collections.Counter(x['family'] for x in out.df))},
           'businessRuleCandidates': out.br, 'defectCandidates': out.df}
    # Deterministic rule-type inference: interface vs expressionRule
    # Scans SAIL bodies for layout functions. If found, the rule is an interface; otherwise expressionRule.
    rule_types = {}
    for u, o in objs.items():
        if o['kind'] == 'rule':
            sail = load_sail(o, roots)
            if sail and LAYOUT_FNS.search(strip_comments(sail)):
                rule_types[u] = 'interface'
            else:
                rule_types[u] = 'expressionRule'
    # MCP source: extra.mcpType already gives the exact type; use it when available, heuristic otherwise
    for u, o in objs.items():
        if o['kind'] == 'rule' and (o.get('extra') or {}).get('mcpType'):
            rule_types[u] = 'interface' if o['extra']['mcpType'] == 'INTERFACE' else 'expressionRule'
    res['ruleTypes'] = rule_types
    res['ruleTypeCounts'] = dict(collections.Counter(rule_types.values()))
    json.dump(res, open(outp, 'w', encoding='utf-8'), indent=1)
    print(json.dumps(res['counts']), json.dumps(res['byFamily']['defect']), json.dumps(res.get('ruleTypeCounts', {})))
    return 0


if __name__ == '__main__':
    sys.exit(main())
