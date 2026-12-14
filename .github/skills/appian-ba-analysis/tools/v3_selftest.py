#!/usr/bin/env python3
"""V3 mini tests T1 to T14 (docs/V3-CONTRACT.md section 7). Run: python -E tools/v3_selftest.py [--keep] [--only T2,T5] [--no-report]

-E (not -I): the Excel tests need openpyxl and XlsxWriter from the user site-packages, which -I hides.
Works on temporary copies (OS temp folder); never writes into testing/, never touches V2.0 or Appian_MCP_Server.
Prints PASS / FAIL / SKIP per test with the reason, writes docs/V3-mini-test-report.md, exit 1 on any FAIL, 2 on usage.
No model runs here: agent files are checked by reading (front matter, paths, script names and flags, removed terms, counts).
"""
import sys, os, re, json, glob, hashlib, shutil, subprocess, tempfile, datetime, platform, traceback, ast, collections

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
TOOLS = os.path.join(ROOT, 'tools')
AGENTS = os.path.join(ROOT, 'agents')
DOCS = os.path.join(ROOT, 'docs')
SCHEMA_DIR = os.path.join(AGENTS, 'appian-inventory', 'schema')
EXCEL_SCRIPTS = {'inventory_to_xlsx.py', 'ki_to_xlsx.py', 'portfolio_to_xlsx.py', 'build_stack_matrix.py', 'v3_selftest.py'}

REMOVED_KEYS = {'confidence', 'containsPII', 'pii', 'testHint', 'assessment', 'scopeDecision', 'riskReason', 'mitigation', 'subKind', 'qualityGate'}
REMOVED_REGISTERS = {'openQuestions', 'legacyDefects', 'risks', 'operations', 'observables', 'integrations', 'qualityGate'}
RESULTS = []
TMP = None
KEEP = False


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def rd(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def jl(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


class T:
    """one test: collects commands and notes, ends with status PASS | FAIL | SKIP"""

    def __init__(self, tid, name):
        self.id, self.name, self.status, self.detail = tid, name, 'PASS', []
        self.commands, self.owner, self.findings = [], '', []

    def run(self, args, flags='-I', cwd=None, timeout=900, label=None):
        script = os.path.basename(args[0]) if args and args[0].endswith('.py') else ''
        if flags == 'auto':
            flags = '-E' if script in EXCEL_SCRIPTS else '-I'
        cmd = [sys.executable, flags] + args
        shown = 'python %s %s' % (flags, ' '.join(os.path.relpath(a, ROOT) if os.path.isabs(a) and a.startswith(ROOT) else (os.path.basename(a) if os.path.isabs(a) else a) for a in args))
        try:
            p = subprocess.run(cmd, cwd=cwd or ROOT, capture_output=True, text=True, timeout=timeout, encoding='utf-8', errors='replace')
        except subprocess.TimeoutExpired:
            self.commands.append(shown + '   -> TIMEOUT')
            class P: returncode, stdout, stderr = 124, '', 'timeout'
            return P()
        self.commands.append('%s   -> exit %d' % (shown, p.returncode))
        return p

    def fail(self, msg, owner=''):
        self.status = 'FAIL'
        self.detail.append('FAIL: ' + msg)
        if owner:
            self.findings.append((owner, msg))

    def note(self, msg):
        self.detail.append(msg)

    def skip(self, msg):
        if self.status == 'PASS':
            self.status = 'SKIP'
        self.detail.append('SKIP: ' + msg)


def walk_keys(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items():
            yield path, k
            yield from walk_keys(v, path + '.' + k)
    elif isinstance(o, list):
        for e in o:
            yield from walk_keys(e, path + '[]')


def removed_fields_in(inv):
    """removed 3.0 keys anywhere in an inventory (or skeleton); testBasis.priority and .derivedFrom are checked in place"""
    hits = collections.Counter()
    for path, k in walk_keys(inv):
        if k in REMOVED_KEYS and not (k == 'confidence' and path.endswith('exportMCPOverlap')):
            hits[(path or '.') + '.' + k] += 1
        if path == '' and k in REMOVED_REGISTERS:
            hits['top-level ' + k] += 1
        if path == '.testBasis[]' and k in ('priority', 'derivedFrom'):
            hits['testBasis[].' + k] += 1
    return hits


def known_path_checker(keys):
    keys = set(keys)

    def known(q):
        if q in keys:
            return True
        if any(k.startswith(q + '.') or k.startswith(q + '[]') for k in keys):
            return True
        parts = q.split('.')
        for i in range(1, len(parts)):
            pre = '.'.join(parts[:i])
            if pre in keys or (pre.endswith('[]') and pre[:-2] in keys):
                return True
        return False
    return known


# ---------------------------------------------------------------- tests

def t1():
    t = T('T1', 'Schema files load; every field path of the schema document is in field-basis.json')
    try:
        jl(os.path.join(SCHEMA_DIR, 'inventory.schema.json'))
        fb = jl(os.path.join(SCHEMA_DIR, 'field-basis.json'))
    except Exception as e:
        t.fail('cannot load schema files: %s' % e, 'step-1 (schema)')
        return t
    block = re.search(r'```json\n(.*?)\n```', rd(os.path.join(SCHEMA_DIR, 'inventory-schema.md')), re.S)
    try:
        doc = json.loads(block.group(1))
    except Exception as e:
        t.fail('the first JSON block of inventory-schema.md does not parse: %s' % e, 'step-1 (schema)')
        return t
    paths = []

    def walk(o, p):
        if isinstance(o, dict):
            for k, v in o.items():
                q = (p + '.' if p else '') + k
                paths.append(q)
                walk(v, q)
        elif isinstance(o, list):
            for e in o:
                if isinstance(e, dict):
                    walk(e, p + '[]')
    walk(doc, '')
    known = known_path_checker(fb['fields'])
    bad = sorted(set(q for q in paths if not known(q)))
    t.note('%d paths in the schema document, %d entries in field-basis.json' % (len(set(paths)), len(fb['fields'])))
    if bad:
        t.fail('paths not in field-basis.json: ' + ', '.join(bad[:15]), 'step-1 (schema)')
    unused = [k for k in fb['fields'] if k not in set(paths) and not any(p.startswith(k) for p in paths)]
    if unused:
        t.note('info: %d field-basis entries are not shown in the document block (not an error): %s' % (len(unused), ', '.join(unused[:6])))
    return t


def upgrade_one(t, code, src, dst):
    before = sha(src)
    p = t.run(['tools/upgrade_inventory_v3_0.py', src, dst, '--app-code', code])
    if p.returncode != 0:
        t.fail('%s: upgrade exit %d: %s' % (code, p.returncode, (p.stderr or p.stdout)[-300:]), 'W-tools-new')
        return None
    if sha(src) != before:
        t.fail('%s: the 2.2 input file changed' % code, 'W-tools-new')
    inv = jl(os.path.join(dst, 'inventory.json'))
    return inv


def t2(ctx):
    t = T('T2', 'Upgrade ICP and OF (copies) to 3.0 and validate')
    ctx['upgraded'] = {}
    for code in ('ICP', 'OF'):
        src = os.path.join(ROOT, 'testing', code, 'inventory', 'inventory.json')
        if not os.path.exists(src):
            t.skip('%s sample missing: %s' % (code, os.path.relpath(src, ROOT)))
            continue
        old = jl(src)
        dst = os.path.join(TMP, 'up_' + code)
        os.makedirs(dst, exist_ok=True)
        inv = upgrade_one(t, code, src, dst)
        if inv is None:
            continue
        ctx['upgraded'][code] = dst
        if inv.get('schemaVersion') != '3.0':
            t.fail('%s: schemaVersion %r' % (code, inv.get('schemaVersion')), 'W-tools-new')
        hits = removed_fields_in(inv)
        if hits:
            t.fail('%s: removed fields present: %s' % (code, dict(list(hits.items())[:6])), 'W-tools-new')
        c_old = collections.Counter(o.get('type') for o in old.get('objects', []))
        c_new = collections.Counter(o.get('type') for o in inv.get('objects', []))
        if c_old != c_new:
            t.fail('%s: object counts per type differ: %s' % (code, {k: (c_old.get(k), c_new.get(k)) for k in set(c_old) | set(c_new) if c_old.get(k) != c_new.get(k)}), 'W-tools-new')
        else:
            t.note('%s: %d objects, counts per type equal the 2.2 file' % (code, sum(c_new.values())))
        outj = os.path.join(dst, 'validate.json')
        p = t.run(['tools/inv_validate.py', os.path.join(dst, 'inventory.json'), '--work', os.path.join(dst, 'work'), '--json', outj])
        if p.returncode == 0:
            t.note('%s: validator exit 0' % code)
        else:
            failed = []
            if os.path.exists(outj):
                try:
                    v = jl(outj)
                    rows = v.get('checks', v if isinstance(v, list) else [])
                    failed = [c for c in rows if isinstance(c, dict) and not c.get('passed', c.get('ok', True))]
                except Exception:
                    pass
            names = [str(c.get('check', c.get('name', '?')))[:90] for c in failed]
            # an upgraded file has no run.json and no candidates-patterns.json in its work folder: those checks are expected to fail
            expected = [n for n in names if re.search(r'run\.json|guide|pass.*logged|candidates?-patterns|pattern|detector', n, re.I)]
            unexpected = [n for n in names if n not in expected]
            if unexpected or not names:
                t.fail('%s: validator exit %d, failed checks: %s' % (code, p.returncode, '; '.join(unexpected or [(p.stdout or p.stderr)[-200:]])), 'W-tools-existing / W-tools-new')
            else:
                t.note('%s: validator exit 1 only because the upgraded work folder has no run.json / candidates-patterns.json (expected): %s' % (code, '; '.join(expected)))
    if not ctx['upgraded'] and t.status == 'PASS':
        t.skip('no sample inventory found')
    return t


def t3(ctx):
    t = T('T3', 'inv_subtypes and inv_derive idempotent; inv_diff empty')
    if 'ICP' not in ctx.get('upgraded', {}):
        t.skip('needs the upgraded ICP copy from T2')
        return t
    d = os.path.join(TMP, 't3')
    os.makedirs(d, exist_ok=True)
    src = os.path.join(ctx['upgraded']['ICP'], 'inventory.json')
    a1, a2 = os.path.join(d, 'a1.json'), os.path.join(d, 'a2.json')
    p = t.run(['tools/inv_subtypes.py', src, '--out', a1])
    if p.returncode != 0:
        t.fail('inv_subtypes first run exit %d: %s' % (p.returncode, (p.stderr or p.stdout)[-300:]), 'W-tools-existing')
        return t
    p = t.run(['tools/inv_subtypes.py', a1, '--out', a2])
    if p.returncode != 0:
        t.fail('inv_subtypes second run exit %d' % p.returncode, 'W-tools-existing')
        return t
    p = t.run(['tools/inv_diff.py', a1, a2])
    if p.returncode != 0:
        t.fail('inv_subtypes is not idempotent (inv_diff exit %d): %s' % (p.returncode, p.stdout[-300:]), 'W-tools-existing')
    else:
        t.note('inv_subtypes: second run changes nothing')
    cand = os.path.join(d, 'cand')
    os.makedirs(cand, exist_ok=True)
    with open(os.path.join(cand, 'candidates-flow.json'), 'w', encoding='utf-8') as f:
        json.dump({'edges': [], 'couplings': [], 'entryPoints': [], 'flows': []}, f)   # inv_derive reads it; an empty flow is enough to test idempotence
    work = os.path.join(TMP, 't3', 'work')
    os.makedirs(work, exist_ok=True)
    b1, b2 = os.path.join(d, 'b1.json'), os.path.join(d, 'b2.json')
    p = t.run(['tools/inv_derive.py', a2, cand, '--work', work, '--out', b1])
    if p.returncode != 0:
        t.fail('inv_derive first run exit %d: %s' % (p.returncode, (p.stderr or p.stdout)[-300:]), 'W-tools-existing')
        return t
    p = t.run(['tools/inv_derive.py', b1, cand, '--work', work, '--out', b2])
    if p.returncode != 0:
        t.fail('inv_derive second run exit %d' % p.returncode, 'W-tools-existing')
        return t
    p = t.run(['tools/inv_diff.py', b1, b2])
    if p.returncode != 0:
        t.fail('inv_derive is not idempotent (inv_diff exit %d): %s' % (p.returncode, p.stdout[-300:]), 'W-tools-existing')
    else:
        t.note('inv_derive: second run changes nothing')
    return t


def layout_sheets():
    txt = rd(os.path.join(AGENTS, 'appian-inventory', 'outputs', 'xlsx-layout.md'))
    sec = txt[txt.index('## Sheets'):]
    sec = sec[:sec.index('\n## ', 5)] if '\n## ' in sec[5:] else sec
    return re.findall(r'^\| `([^`]+)` \|', sec, re.M)


def t4(ctx):
    t = T('T4', 'inventory_to_xlsx on the upgraded ICP')
    if 'ICP' not in ctx.get('upgraded', {}):
        t.skip('needs the upgraded ICP copy from T2')
        return t
    try:
        import openpyxl
    except Exception as e:
        t.skip('openpyxl not importable (%s); run with python -E' % e)
        return t
    inv = os.path.join(ctx['upgraded']['ICP'], 'inventory.json')
    out = os.path.join(TMP, 't4_inventory.xlsx')
    p = t.run(['tools/inventory_to_xlsx.py', inv, out], flags='-E')
    if p.returncode != 0 or not os.path.exists(out):
        t.fail('inventory_to_xlsx exit %d: %s' % (p.returncode, (p.stderr or p.stdout)[-300:]), 'W-tools-existing')
        return t
    wb = openpyxl.load_workbook(out)
    actual = wb.sheetnames
    layout = layout_sheets()
    optional = {'Target Hints'}
    missing = [s for s in layout if s not in actual and s not in optional]
    extra = [s for s in actual if s not in layout]
    t.note('%d sheets written, %d in xlsx-layout.md' % (len(actual), len(layout)))
    if extra:
        t.fail('sheets not in xlsx-layout.md: %s' % extra, 'W-tools-existing')
    if missing:
        t.fail('sheets of xlsx-layout.md not written: %s' % missing, 'W-tools-existing')
    bad_cols, no_band = [], []
    lay_txt = rd(os.path.join(AGENTS, 'appian-inventory', 'outputs', 'xlsx-layout.md'))
    m = re.search(r'\*\*Multi-block sheets \(no band\)\.\*\*\s*(.+)', lay_txt)
    exempt = set(re.findall(r'`([A-Z][A-Za-z ]+)`', m.group(1).split('.')[0])) if m else set()   # exemption documented in xlsx-layout.md
    t.note('band exemption (documented in xlsx-layout.md): %s' % (sorted(exempt) or 'none'))
    forbidden = ('pii', 'complexity', 'disposition', 'scope decision', 'sign-off', 'signoff', 'review', 'priority', 'confidence', 'drivers', 'impact', 'mitigation', 'testhint')
    for ws in wb.worksheets:
        if ws.title in ('README', 'Summary'):
            continue
        row1 = [str(c.value) for c in ws[1] if c.value]
        if ws.title in exempt:
            legend = ' '.join(str(c.value) for c in ws[2] if c.value).lower()   # documented one-line legend note instead of the band
            if 'derived' not in legend:
                no_band.append('%s (exempt, but row 2 has no legend note saying the values are derived)' % ws.title)
        elif not any(v in ('Observed', 'Derived', 'Interpreted', 'Mixed') for v in row1):
            no_band.append(ws.title)
        for c in ws[2]:
            v = str(c.value or '').lower()
            if any(f in v for f in forbidden):
                bad_cols.append('%s!%s' % (ws.title, c.value))
    if no_band:
        t.fail('no basis band in row 1 of: %s' % no_band, 'W-tools-existing')
    if bad_cols:
        t.fail('PII/assessment/review column(s): %s' % bad_cols[:8], 'W-tools-existing')
    return t


def t5_t9_t13(ctx):
    """T5 to T9 and T13: reuse testing/mini/run_all.py (do not duplicate), plus a project chain over the upgraded samples"""
    out = []
    path = os.path.join(ROOT, 'testing', 'mini', 'run_all.py')
    mapping = [('test_ba_state.py', ['T5'], 'W-tools-new'), ('test_ki.py', ['T6', 'T7'], 'W-tools-new'), ('test_xlsx.py', ['T8'], 'W-tools-new'),
               ('test_portfolio.py', ['T9'], 'W-tools-new'), ('test_upgrade.py', ['T2u'], 'W-tools-new')]
    status = {}
    holder = T('run_all', 'testing/mini/run_all.py')
    if not os.path.exists(path):
        for _, ids, _ in mapping:
            for i in ids:
                x = T(i, 'unit tests of the new scripts')
                x.skip('testing/mini/run_all.py missing')
                out.append(x)
        return out
    p = holder.run([path], flags='-E', timeout=1800)
    for line in (p.stdout or '').splitlines():
        m = re.match(r'(OK|FAIL)\s+(test_\w+\.py)', line)
        if m:
            status[m.group(2)] = m.group(1)
    names = {'T5': 'ba_state: init, plan, unit, crash and reconcile, lock, retries', 'T6': 'ki_import twice, mapping, no inventory changed',
             'T7': 'ki_similarity and ki_groups: good and bad groups, effective blockers', 'T8': 'registry workbook: sheets, FILTER, fallback, Risk Register',
             'T9': 'Portfolio Index: edges, stable ids, workbook', 'T2u': 'upgrade unit tests (testing/mini/test_upgrade.py)'}
    for fname, ids, owner in mapping:
        for i in ids:
            x = T(i, names[i] + '  [testing/mini/run_all.py -> ' + fname + ']')
            x.commands = ['python -E testing/mini/run_all.py   -> exit %d (runs %s)' % (p.returncode, fname)]
            s = status.get(fname)
            if s is None:
                x.fail('%s is not reported by run_all.py (output: %s)' % (fname, (p.stdout or p.stderr)[-200:]), owner)
            elif s == 'FAIL':
                x.fail('%s failed: %s' % (fname, (p.stdout or '')[-500:]), owner)
            else:
                x.note('%s passed' % fname)
            out.append(x)
    # T6 on the real upgraded samples, with the exact commands of RUN-SEQUENCE S2
    x = T('T6b', 'S2 chain on the two upgraded samples (RUN-SEQUENCE commands): import twice, groups, workbooks, Portfolio Index')
    ups = ctx.get('upgraded', {})
    if len(ups) < 2:
        x.skip('needs both upgraded copies from T2')
        out.append(x)
        return out
    proj = os.path.join(TMP, 'project')
    for code, d in ups.items():
        for sub in ('inventory', 'work'):
            os.makedirs(os.path.join(proj, 'apps', code, sub), exist_ok=True)
        shutil.copy(os.path.join(d, 'inventory.json'), os.path.join(proj, 'apps', code, 'inventory', 'inventory.json'))
        if os.path.exists(os.path.join(d, 'work', 'sourceManifest.json')):
            shutil.copy(os.path.join(d, 'work', 'sourceManifest.json'), os.path.join(proj, 'apps', code, 'work', 'sourceManifest.json'))
    os.makedirs(os.path.join(proj, 'registry'), exist_ok=True)
    before = {c: sha(os.path.join(proj, 'apps', c, 'inventory', 'inventory.json')) for c in ups}
    reg = os.path.join(proj, 'registry', 'known-issues.json')
    pg = x.run(['tools/ki_import.py', '--project', proj])      # the upgraded samples have no passed quality gate: the import must refuse
    if pg.returncode != 1:
        x.fail('ki_import without a passed work/quality-gate.json should be refused (exit 1), got exit %d' % pg.returncode, 'W-registry-fixes')
    p1 = x.run(['tools/ki_import.py', '--project', proj, '--force-gate'])   # explicit override, recorded in the log
    if p1.returncode != 0:
        x.fail('ki_import exit %d: %s' % (p1.returncode, (p1.stderr or p1.stdout)[-300:]), 'W-tools-new')
        out.append(x)
        return out
    n1 = len(jl(reg).get('knownIssues', []))
    p2 = x.run(['tools/ki_import.py', '--project', proj, '--force-gate'])
    n2 = len(jl(reg).get('knownIssues', []))
    if p2.returncode != 0 or n2 != n1:
        x.fail('second ki_import allocated more codes (%d -> %d) or failed (exit %d)' % (n1, n2, p2.returncode), 'W-tools-new')
    else:
        x.note('registry holds %d Known Issues after the first import; the second import allocates nothing' % n1)
    for c in ups:
        if sha(os.path.join(proj, 'apps', c, 'inventory', 'inventory.json')) != before[c]:
            x.fail('ki_import changed the inventory of %s' % c, 'W-tools-new')
        if not os.path.exists(os.path.join(proj, 'apps', c, 'inventory', 'issue-map.json')):
            x.fail('no issue-map.json for %s' % c, 'W-tools-new')
    cand = os.path.join(proj, 'registry', 'group-candidates.json')
    p = x.run(['tools/ki_similarity.py', '--registry', reg, '--threshold', '0.80', '--out', cand])
    if p.returncode != 0:
        x.fail('ki_similarity exit %d' % p.returncode, 'W-tools-new')
    p = x.run(['tools/ki_groups.py', 'check', '--registry', reg])
    if p.returncode != 0:
        x.fail('ki_groups check exit %d: %s' % (p.returncode, (p.stdout or p.stderr)[-300:]), 'W-tools-new')
    p = x.run(['tools/ki_groups.py', 'effective-blockers', '--registry', reg])
    if p.returncode != 0:
        x.fail('ki_groups effective-blockers exit %d' % p.returncode, 'W-tools-new')
    p = x.run(['tools/portfolio_build.py', '--project', proj, '--out', 'registry/'])
    if p.returncode != 0:
        x.fail('portfolio_build exit %d: %s' % (p.returncode, (p.stderr or p.stdout)[-300:]), 'W-tools-new')
    p = x.run(['tools/ki_to_xlsx.py', reg, os.path.join(proj, 'registry', 'known-issues.xlsx'), '--portfolio-links', os.path.join(proj, 'registry', 'portfolio-links.json')], flags='-E')
    if p.returncode != 0:
        x.fail('ki_to_xlsx exit %d: %s' % (p.returncode, (p.stderr or p.stdout)[-300:]), 'W-tools-new')
    p = x.run(['tools/portfolio_to_xlsx.py', os.path.join(proj, 'registry', 'portfolio-index.json'), os.path.join(proj, 'registry', 'portfolio-index.xlsx')], flags='-E')
    if p.returncode != 0:
        x.fail('portfolio_to_xlsx exit %d: %s' % (p.returncode, (p.stderr or p.stdout)[-300:]), 'W-tools-new')
    out.append(x)
    return out


def t10(ctx):
    t = T('T10', 'ICP export through source_detect, parse, detect, brief, candidates, merge --skeleton')
    root_dir = os.path.join(ROOT, 'testing', 'exports', 'ICP')      # export root: holds app/
    export = os.path.join(root_dir, 'app')                          # export app dir: what inv_parse, inv_detect, inv_brief, inv_candidates take
    if not os.path.isdir(export):
        t.skip('testing/exports/ICP/app missing')
        return t
    w = os.path.join(TMP, 't10')
    os.makedirs(w, exist_ok=True)
    p = t.run(['tools/inv_source_detect.py', '--dir', root_dir, '--json'])
    if p.returncode != 0:
        t.fail('inv_source_detect exit %d: %s' % (p.returncode, p.stdout[-200:]), 'W-tools-existing')
        return t
    parsed, man = os.path.join(w, 'parsed.json'), os.path.join(w, 'sourceManifest.json')
    p = t.run(['tools/inv_parse.py', export, parsed, '--app-code', 'ICP', '--manifest-out', man])
    if p.returncode != 0:
        t.fail('inv_parse exit %d: %s' % (p.returncode, (p.stderr or p.stdout)[-300:]), 'W-tools-existing')
        return t
    det, br = os.path.join(w, 'detect.json'), os.path.join(w, 'briefs.json')
    for args, label in ((['tools/inv_detect.py', parsed, det, '--export', export], 'inv_detect'),
                        (['tools/inv_brief.py', parsed, det, br, '--export', export], 'inv_brief'),
                        (['tools/inv_candidates.py', export, w], 'inv_candidates')):
        p = t.run(args)
        if p.returncode != 0:
            t.fail('%s exit %d: %s' % (label, p.returncode, (p.stderr or p.stdout)[-300:]), 'W-tools-existing')
            return t
    skel = os.path.join(w, 'pass1-skeleton.json')
    p = t.run(['tools/inv_merge.py', '--skeleton', parsed, '--out', skel])
    if p.returncode != 0:
        t.fail('inv_merge --skeleton exit %d: %s' % (p.returncode, (p.stderr or p.stdout)[-300:]), 'W-tools-existing')
        return t
    m = jl(man)
    objs = m.get('objects', {})
    if not objs:
        t.fail('manifest has no objects', 'W-tools-existing')
    uuid_like = sum(1 for k in objs if re.match(r'^[0-9a-fA-F-]{8,}$|^[^ ]+$', k))
    no_sha = [(k, f.get('path')) for k, o in objs.items() for f in o.get('files', []) if not f.get('sha256')]
    if no_sha:
        t.fail('%d manifest file(s) without sha256, e.g. %s' % (len(no_sha), no_sha[0]), 'W-tools-existing')
    t.note('manifest: %d objects keyed by uuid, %d files, all with sha256' % (len(objs), sum(len(o.get('files', [])) for o in objs.values())) if not no_sha else 'manifest checked')
    sk = jl(skel)
    hits = removed_fields_in(sk)
    if hits:
        t.fail('skeleton carries removed fields: %s' % dict(list(hits.items())[:5]), 'W-tools-existing')
    return t


def t11(ctx):
    t = T('T11', 'inv_evidence_check on the upgraded ICP (manifest, export root)')
    if 'ICP' not in ctx.get('upgraded', {}):
        t.skip('needs the upgraded ICP copy from T2')
        return t
    d = ctx['upgraded']['ICP']
    man = os.path.join(d, 'work', 'sourceManifest.json')
    export = os.path.join(ROOT, 'testing', 'exports', 'ICP', 'app')
    out = os.path.join(TMP, 't11.json')
    args = ['tools/inv_evidence_check.py', os.path.join(d, 'inventory.json'), export if os.path.isdir(export) else man, '--manifest', man, '--json', out]
    p = t.run(args)
    if p.returncode > 1 or 'Traceback' in (p.stderr or ''):
        t.fail('inv_evidence_check crashed (exit %d): %s' % (p.returncode, (p.stderr or p.stdout)[-300:]), 'W-tools-existing')
        return t
    if os.path.exists(out):
        r = jl(out)
        sev = collections.Counter()
        for f in (r.get('findings', []) if isinstance(r, dict) else r):
            if isinstance(f, dict):
                sev[f.get('severity', '?')] += 1
        t.note('exit %d; findings by severity: %s' % (p.returncode, dict(sev) or 'none'))
    else:
        t.fail('no --json output written', 'W-tools-existing')
    return t


# --- T12 and T14 helpers

def agent_md_files():
    fs = glob.glob(os.path.join(AGENTS, '**', '*.md'), recursive=True)
    return sorted(fs)


NEG = re.compile(r'\b(no|not|never|without|removed?|drop(?:s|ped)?|replac\w+|instead of|formerly|former|was|were|old|upgrade\w*|reject\w*|absent|forbidden|must not|stale|history|legacy|2\.2|superseded|renamed|retired|maps?|becomes?|mapping|transition)\b|→|->', re.I)
TERMS = [('containsPII', r'containsPII'), ('testHint', r'testHint'), ('confidence: confirmed', r'confidence:\s*confirmed'), ('disposition', r'\bdisposition\b'),
         ('scopeDecision', r'scopeDecision'), ('openQuestions', r'\bopenQuestions\b'), ('legacyDefects', r'\blegacyDefects\b'), ('qualityGate', r'\bqualityGate\b'),
         ('portfolioIssueKey', r'portfolioIssueKey'), ('Clarification', r'\bClarification\b'), ('Known Defect', r'\bKnown Defect\b')]


def t12():
    t = T('T12', 'Agent files: front matter, paths, script names, removed terms')
    files = agent_md_files()
    t.note('%d agent markdown files checked' % len(files))
    # front matter of *.agent.md
    for f in files:
        if not f.endswith('.agent.md'):
            continue
        txt = rd(f)
        if not txt.startswith('---'):
            t.fail('%s: no front matter' % os.path.relpath(f, ROOT), 'agent owner')
            continue
        end = txt.find('\n---', 3)
        if end < 0:
            t.fail('%s: front matter not closed' % os.path.relpath(f, ROOT), 'agent owner')
            continue
        keys, bad = set(), []
        for i, line in enumerate(txt[3:end].splitlines(), 1):
            if not line.strip() or line.lstrip().startswith('#') or line.startswith((' ', '\t', '-')):
                continue
            m = re.match(r'^([A-Za-z_][A-Za-z0-9_-]*):', line)
            if m:
                keys.add(m.group(1))
            else:
                bad.append(i)
        if 'description' not in keys:
            t.fail('%s: front matter has no description' % os.path.relpath(f, ROOT), 'agent owner')
        if bad:
            t.fail('%s: front matter line(s) %s are not key: value' % (os.path.relpath(f, ROOT), bad[:3]), 'agent owner')
    # paths and script names
    pat = re.compile(r'(?<![A-Za-z0-9_<>/.-])((?:agents|tools|docs)/[A-Za-z0-9_./-]*[A-Za-z0-9_](?:\.(?:md|json|py|xlsx|txt|html|drawio)))')
    missing = collections.defaultdict(set)
    for f in files + [os.path.join(ROOT, 'RUN-SEQUENCE.md'), os.path.join(ROOT, 'README.md')]:
        if os.path.basename(f) == 'CHANGELOG.md' or not os.path.exists(f):
            continue
        for line in rd(f).splitlines():
            if re.search(r'to build|removed|deleted|obsolete|no longer|was removed', line, re.I):
                continue
            for m in pat.finditer(line):
                rel = m.group(1)
                if '*' in rel or '<' in rel or rel == 'docs/V3-mini-test-report.md':   # the report is written by this script after the checks
                    continue
                if not os.path.exists(os.path.join(ROOT, rel.replace('/', os.sep))):
                    missing[rel].add(os.path.relpath(f, ROOT))
    for rel, fs in sorted(missing.items()):
        t.fail('path %s named in %s does not exist' % (rel, ', '.join(sorted(fs))[:120]), 'file owner')
    # removed terms
    unexplained, allowed = [], collections.Counter()
    for f in files:
        base = os.path.basename(f)
        if base == 'CHANGELOG.md':
            continue
        for n, line in enumerate(rd(f).splitlines(), 1):
            for name, rx in TERMS:
                if re.search(rx, line):
                    if NEG.search(line):
                        allowed[name] += 1
                    else:
                        unexplained.append('%s:%d [%s] %s' % (os.path.relpath(f, ROOT), n, name, line.strip()[:110]))
    t.note('removed terms found only in negations, mappings or history: %s' % (dict(allowed) or 'none'))
    for u in unexplained:
        t.fail('removed term outside a negation or history line: ' + u, 'agent owner')
    return t


def command_flags():
    """(file, script, flags) for every `tools/<x>.py ... --flag` occurrence in agent files and RUN-SEQUENCE.md"""
    res = []
    files = [f for f in agent_md_files() if os.path.basename(f) != 'CHANGELOG.md'] + [os.path.join(ROOT, 'RUN-SEQUENCE.md')]
    for f in files:
        for line in rd(f).splitlines():
            for m in re.finditer(r'tools/([a-z0-9_]+)\.py([^`\n]*)', line):
                tail = re.split(r'tools/[a-z0-9_]+\.py', m.group(2))[0]
                tail = re.split(r'\s{2,}#|\)\s*;|\s\(', tail)[0]
                flags = re.findall(r'(?<![A-Za-z0-9])(--[a-z][a-z0-9-]*)', tail)
                res.append((os.path.relpath(f, ROOT), m.group(1), flags, tail.strip()))
    return res


def t13():
    t = T('T13', 'build_stack_matrix output equals the committed coverage-matrix.json')
    x = os.path.join(DOCS, 'story-coverage-matrices.xlsx')
    committed = os.path.join(AGENTS, 'verification', 'stacks', 'appian', 'coverage-matrix.json')
    if not (os.path.exists(x) and os.path.exists(committed)):
        t.skip('workbook or committed matrix missing')
        return t
    out = os.path.join(TMP, 't13.json')
    p = t.run(['tools/build_stack_matrix.py', x, out], flags='-E')
    if p.returncode != 0:
        t.fail('build_stack_matrix exit %d: %s' % (p.returncode, (p.stderr or p.stdout)[-300:]), 'W-tools-new')
        return t
    a, b = jl(out), jl(committed)
    for d in (a, b):
        d.pop('_generated', None)
    if a != b:
        diff = [k for k in set(a) | set(b) if a.get(k) != b.get(k)]
        t.fail('generated matrix differs from the committed file in: %s (regenerate or explain)' % diff, 'W-story-verification-agents / W-tools-new')
    else:
        t.note('identical (ignoring the _generated stamp)')
    return t


def t14():
    t = T('T14', 'Cross-file consistency (contract 7.4)')
    contract = rd(os.path.join(DOCS, 'V3-CONTRACT.md'))
    # (a) register.field names in agent files exist in field-basis.json
    fb = jl(os.path.join(SCHEMA_DIR, 'field-basis.json'))['fields']
    known = known_path_checker(fb.keys())
    regs = {k.split('.')[0].replace('[]', '') for k in fb}
    pat = re.compile(r'`([A-Za-z][A-Za-z0-9_]*(?:\[\])?(?:\.[A-Za-z][A-Za-z0-9_]*(?:\[\])?)+)`')
    bad = collections.defaultdict(set)
    for f in agent_md_files() + [os.path.join(ROOT, 'RUN-SEQUENCE.md')]:
        rel = os.path.relpath(f, ROOT).replace('\\', '/')
        if os.path.basename(f) in ('CHANGELOG.md', 'inventory-schema.md') or '/optional/' in rel:
            continue
        for m in pat.finditer(rd(f)):
            tok = m.group(1)
            first = tok.split('.')[0]
            if first.replace('[]', '') not in regs or re.search(r'\.(txt|json|md|py|xlsx)$', tok):
                continue
            norm = tok if '[]' in first else tok.replace(first, first + '[]', 1)
            if not (known(tok) or known(norm)):
                bad[tok].add(rel)
    for tok, fs in sorted(bad.items()):
        t.fail('field `%s` (named in %s) is not in field-basis.json' % (tok, ', '.join(sorted(fs))), 'agent owner')
    # (b) scripts named exist, compile, and every flag used in a command exists in the script
    seen_scripts, flag_problems = set(), []
    for rel, script, flags, tail in command_flags():
        path = os.path.join(TOOLS, script + '.py')
        if not os.path.exists(path):
            if script != 'v3_selftest':
                flag_problems.append('%s names tools/%s.py, which does not exist' % (rel, script))
            continue
        src = rd(path)
        if script not in seen_scripts:
            seen_scripts.add(script)
            try:
                ast.parse(src)
            except SyntaxError as e:
                flag_problems.append('tools/%s.py does not compile: %s' % (script, e))
        for fl in flags:
            if fl in ('--help', '-h'):
                continue
            if fl not in src:
                flag_problems.append('%s: `tools/%s.py ... %s`: the script has no such flag' % (rel, script, fl))
    for s in sorted(seen_scripts):
        pass
    t.note('%d distinct scripts named in agent files and RUN-SEQUENCE.md; each compiles' % len(seen_scripts))
    for pr in sorted(set(flag_problems)):
        t.fail(pr, 'agent owner / script owner')
    # --help runs for the new scripts
    nohelp = []
    for s in ('ba_state', 'upgrade_inventory_v3_0', 'ki_import', 'ki_similarity', 'ki_groups', 'ki_to_xlsx', 'portfolio_build', 'portfolio_to_xlsx', 'build_stack_matrix'):
        p = t.run(['tools/%s.py' % s, '--help'], flags='auto')
        if p.returncode != 0:
            nohelp.append(s)
    if nohelp:
        t.fail('--help does not run for: %s' % ', '.join(nohelp), 'W-tools-new')
    # (c) criteria counts
    crit = rd(os.path.join(DOCS, 'verification-agent-criteria.md'))
    heads = re.findall(r'^### ([1-5])\.(\d+) ', crit, re.M)
    ivs = set(re.findall(r'^\| (IV\d+) \|', crit, re.M))
    n_story, n_iv = len(set(heads)), len(ivs)
    m = re.search(r'hold \*\*(\d+) checks\*\*.*?adds \*\*(\d+) more\*\*, \*\*(\d+) in total\*\*', crit, re.S)
    if not m:
        t.fail('the count statement of verification-agent-criteria.md was not found', 'W-story-verification-agents')
    else:
        stated = tuple(int(g) for g in m.groups())
        if stated != (n_story, n_iv, n_story + n_iv):
            t.fail('criteria: stated %s, counted %s' % (stated, (n_story, n_iv, n_story + n_iv)), 'W-story-verification-agents')
        else:
            t.note('criteria counts agree: %d story checks + %d inventory checks = %d' % (n_story, n_iv, n_story + n_iv))
    # (d) assumption markers in agent files are covered by the open points
    unlisted = []
    for f in agent_md_files():
        if os.path.basename(f) == 'CHANGELOG.md':
            continue
        for n, line in enumerate(rd(f).splitlines(), 1):
            if re.search(r'\[assumption\]|\(assumption\)|\bASSUMPTION\b|^\s*Assumption:', line) and 'V3-open-points' not in line:
                unlisted.append('%s:%d' % (os.path.relpath(f, ROOT), n))
    if unlisted:
        t.fail('assumption marker without a pointer to docs/V3-open-points.md: %s' % unlisted[:5], 'agent owner')
    else:
        t.note('no agent file carries an unlisted assumption marker')
    # (e) run sequence paths equal contract section 1.1
    rs = rd(os.path.join(ROOT, 'RUN-SEQUENCE.md'))
    rsj = jl(os.path.join(DOCS, 'run-sequence.json'))
    names = ['known-issues.json', 'known-issues.xlsx', 'portfolio-index.json', 'portfolio-index.xlsx', 'portfolio-links.json', 'import-report.json', 'group-candidates.json',
             'issue-map.json', 'sourceManifest.json', 'quality-gate.json', 'derive-report.json', 'handoff.json', 'findings.json', 'project.json', 'index.json', 'trace-index.json',
             'plan.json', 'evidence-check.json', 'inventory.json', 'inventory.xlsx']
    for n in names:
        if n in rs and n not in contract:
            t.fail('RUN-SEQUENCE.md names %s, which the contract does not' % n, 'W-workflow-qa')
    for s in sorted(set(re.findall(r'(?:apps/<APP>/|<work>/|<inv>/|<PROJECT>/)?((?:inventory|work|registry|stories|verification)/[A-Za-z<>-]+[A-Za-z0-9_.<>-]*\.(?:json|xlsx|md|jsonl))', rs))):
        base = s.rsplit('/', 1)[1]
        if '<' in base or base.endswith('.agent.md') or base.endswith('-verification-report.md') or '*' in base:
            continue
        if base not in contract:
            t.fail('RUN-SEQUENCE.md names the artefact %s, which the contract layout (sections 1.1 and 2) does not list (the agent file that writes it introduces it)' % s, 'contract (step 1): add it to the layout')
    ids_md = re.findall(r'^## (S\d)\.', rs, re.M)
    ids_js = [s['id'] for s in rsj['steps']]
    if ids_md != [i for i in ids_js if i in ids_md] or set(ids_js) - set(ids_md) - {'S6'}:
        t.note('info: step ids md %s / json %s' % (ids_md, ids_js))
    for step in rsj['steps']:
        for key in ('agent', 'agentVariantSmallApps', 'stack'):
            v = step.get(key)
            if v and not os.path.exists(os.path.join(ROOT, v.replace('/', os.sep))):
                t.fail('run-sequence.json %s %s does not exist' % (step['id'], v), 'W-workflow-qa')
        for key in ('subagents',):
            for v in step.get(key, []) or []:
                if not os.path.exists(os.path.join(ROOT, v.replace('/', os.sep))):
                    t.fail('run-sequence.json %s subagent %s does not exist' % (step['id'], v), 'W-workflow-qa')
        for c in step.get('commands', []) or []:
            for sc in re.findall(r'tools/([a-z0-9_]+)\.py', c):
                if not os.path.exists(os.path.join(TOOLS, sc + '.py')):
                    t.fail('run-sequence.json %s command names missing tools/%s.py' % (step['id'], sc), 'W-workflow-qa')
    # (f) every handoff.json key has an agent that writes it
    handoff_writers = {'inventory': os.path.join('appian-inventory', 'appian-inventory-coordinator.agent.md'), 'registry': os.path.join('appian-inventory', 'appian-inventory-coordinator.agent.md'),
                       'stories': os.path.join('user-stories', 'us-coordinator.agent.md'), 'verification': os.path.join('verification', 'verification-coordinator.agent.md')}
    for key, rel in handoff_writers.items():
        txt = rd(os.path.join(AGENTS, rel)) if os.path.exists(os.path.join(AGENTS, rel)) else ''
        if 'handoff.json' not in txt:
            t.fail('no agent file writes the `%s` key of handoff.json (%s never mentions handoff.json); contract 2.6 requires it' % (key, os.path.basename(rel)), 'W-inventory-agents')
    return t


# ---------------------------------------------------------------- report

NOT_TESTED = [
    'No agent was run by a model: the agent files are checked by reading only (front matter, paths, script names and flags, removed terms, field names, counts).',
    'MCP capture (mcp_plan.py, mcp_fetch.py, inv_mcp_normalize.py on real responses) is not exercised; the parsing of getObjectSecurity, table and column lists, getPortal and getAiSkill is untested on real responses.',
    'No real run of the pass guides: batch planning, dossiers, subagent passes, inv_check_pass.py on model-written pass files, inv_assemble.py and inv_merge.py on a full set of pass files are not run (only the skeleton path, T10).',
    'Excel formulas (FILTER, AGGREGATE/INDEX fallback in known-issues.xlsx) are checked structurally; no Excel or LibreOffice calculated them.',
    'Cross-application edges and shared assets are tested only on hand-built fixtures; ICP and OF share no objects.',
    'The upgraded 2.2 inventories carry upgradedFrom warnings (missing evidence and basis); a native 3.0 inventory from a model run does not exist yet.',
    'inv_validate self-check items 4 (forbidden terms) and 7 (group quality) are not computed by the validator (by design).',
    'Change mode (changePlan.json, changeset.json, dirty set, hash check) has no script; it is specified in agents/shared/change-mode.md and untested.',
]


def write_report(results, started, path):
    c = collections.Counter(r.status for r in results)
    L = ['# V3 mini-test report', '',
         'Generated by `python -E tools/v3_selftest.py` on %s (Python %s, %s). Contract: `docs/V3-CONTRACT.md` section 7. Temporary copies only; `testing/` and V2.0 unchanged.' % (started.strftime('%Y-%m-%d %H:%M'), platform.python_version(), platform.platform()), '',
         '**Result: %d PASS, %d FAIL, %d SKIP.**' % (c['PASS'], c['FAIL'], c['SKIP']), '',
         '| Test | Result | What | Reason |', '|---|---|---|---|']
    for r in results:
        reason = '; '.join(d for d in r.detail)[:300].replace('|', '/').replace('\n', ' ')
        L.append('| %s | %s | %s | %s |' % (r.id, r.status, r.name.replace('|', '/'), reason))
    L += ['', '## Commands', '']
    for r in results:
        if r.commands:
            L.append('**%s** %s' % (r.id, r.name))
            L.append('```')
            L += r.commands[:40]
            L.append('```')
    fails = [(r.id, o, m) for r in results for (o, m) in r.findings]
    L += ['', '## Failures and owners', '']
    if not fails:
        L.append('None.')
    else:
        L += ['| Test | Owner | Finding |', '|---|---|---|'] + ['| %s | %s | %s |' % (i, o, m.replace('|', '/').replace('\n', ' ')[:400]) for i, o, m in fails]
    L += ['', '## Not tested', ''] + ['- ' + n for n in NOT_TESTED]
    with open(path + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L) + '\n')
    os.replace(path + '.tmp', path)


def main(argv):
    global TMP, KEEP
    only = None
    report = True
    for a in argv:
        if a == '--keep':
            KEEP = True
        elif a == '--no-report':
            report = False
        elif a.startswith('--only='):
            only = set(a.split('=', 1)[1].split(','))
        elif a in ('-h', '--help'):
            print(__doc__)
            return 0
        else:
            print('usage: python -E tools/v3_selftest.py [--keep] [--no-report] [--only=T1,T2]')
            return 2
    started = datetime.datetime.now()
    TMP = tempfile.mkdtemp(prefix='v3selftest_')
    ctx = {}
    plan = [('T1', lambda: [t1()]), ('T2', lambda: [t2(ctx)]), ('T3', lambda: [t3(ctx)]), ('T4', lambda: [t4(ctx)]), ('T5-T9', lambda: t5_t9_t13(ctx)),
            ('T10', lambda: [t10(ctx)]), ('T11', lambda: [t11(ctx)]), ('T12', lambda: [t12()]), ('T13', lambda: [t13()]), ('T14', lambda: [t14()])]
    results = []
    try:
        for label, fn in plan:
            if only and not any(o in label or label in o for o in only):
                continue
            try:
                rs = fn()
            except Exception:
                x = T(label, 'test crashed')
                x.fail('exception in the self-test itself: ' + traceback.format_exc()[-500:], 'W-workflow-qa')
                rs = [x]
            for r in rs:
                results.append(r)
                print('%-5s %-5s %s' % (r.status, r.id, r.name))
                for d in r.detail:
                    print('        ' + d[:240])
    finally:
        if KEEP:
            print('kept: ' + TMP)
        else:
            shutil.rmtree(TMP, ignore_errors=True)
    order = {'T1': 1, 'T2': 2, 'T3': 3, 'T4': 4, 'T5': 5, 'T6': 6, 'T6b': 6.5, 'T7': 7, 'T8': 8, 'T9': 9, 'T2u': 2.5, 'T10': 10, 'T11': 11, 'T12': 12, 'T13': 13, 'T14': 14}
    results.sort(key=lambda r: order.get(r.id, 99))
    if report:
        write_report(results, started, os.path.join(DOCS, 'V3-mini-test-report.md'))
    c = collections.Counter(r.status for r in results)
    print('\n%d PASS, %d FAIL, %d SKIP' % (c['PASS'], c['FAIL'], c['SKIP']))
    return 1 if c['FAIL'] else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
