#!/usr/bin/env python3
"""Registry workbook: registry/known-issues.json -> known-issues.xlsx (docs/V3-CONTRACT.md section 2.2,
agents/shared/known-issue-handling.md section 11). A generated, read-only view; changes go through findings.

Usage: python -E ki_to_xlsx.py <known-issues.json> <out.xlsx> [--portfolio-links portfolio-links.json] [--fallback-formulas]

Needs XlsxWriter (dynamic-array formulas). The library lives in the user site-packages, which `python -I` hides, so run with `python -E`.

Sheets (in this order)
  Issues         one row per Known Issue; derived columns Effective blocker, Groups, Applications, Portfolio links
  Groups         one row per group; derived columns Members and Applications
  Membership     flat: group, issue, role (+ group type and state, issue status)
  Issue View     input cell B1 (drop-down over the issue codes): the issue row, every group that contains it, and the co-members
                 of those groups. Excel 365/2021 uses FILTER. A second block to the right (columns M and further) holds the same
                 answer with AGGREGATE/INDEX helper rows for older Excel (25 groups, 100 co-members at most).
                 --fallback-formulas writes only the older-Excel block (use it when the FILTER function is not available).
  Risk Register  one row per risk (no rating column: assessment is on hold)
  README         legend, sources, how to use the Issue View
Row 1 of every data sheet is a basis band (Observed / Derived / Interpreted / Mixed / BA-owned) over the column headers; row 2 holds the
filterable headers; the first two columns and the header rows are frozen. Exit 0 ok, 1 missing library, 2 usage.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ba_common as bc  # noqa: E402
import ki_groups as kg  # noqa: E402

try:
    import xlsxwriter
except ImportError:  # pragma: no cover
    xlsxwriter = None

BAND = {'Observed': '#DDEBF7', 'Derived': '#E2EFDA', 'Interpreted': '#FFF2CC', 'Mixed': '#EDEDED', 'BA-owned': '#F8CBAD', '': '#FFFFFF'}
GROUP_ROWS_FALLBACK = 25
CO_ROWS_FALLBACK = 100


def build_rows(reg, links):
    issues = sorted(reg.get('knownIssues', []), key=lambda k: bc.id_number(k['code']))
    groups = sorted(reg.get('groups', []), key=lambda g: (g['type'], bc.id_number(g['code'])))
    by_issue = kg.groups_by_issue(reg)
    eff = kg.effective_blockers(reg)
    idx = {k['code']: k for k in issues}

    def comps(k):
        return '; '.join('%s:%s' % (c.get('application', ''), c.get('objectId', '')) for c in k.get('components', []))

    def apps(k):
        return sorted({c.get('application', '') for c in k.get('components', []) if c.get('application')})

    def resolution(k):
        return '\n'.join('%s %s: %s' % (str(r.get('date', ''))[:10], r.get('by', ''), r.get('text', '')) for r in k.get('resolution', []))

    iss_rows = []
    for k in issues:
        e = eff.get(k['code'], {})
        iss_rows.append([k['code'], k.get('type', ''), k.get('status', ''), 'Yes' if k.get('blocker') else 'No',
                         ('Yes' + (' (held by %s)' % ', '.join(e['heldBy']) if e.get('heldBy') else '')) if e.get('effective') else 'No',
                         k.get('source', ''), k.get('owner', ''), k.get('category', ''), k.get('description', ''), k.get('evidence', ''),
                         comps(k), resolution(k), '%s:%s' % (k.get('origin', {}).get('application', ''), k.get('origin', {}).get('localId', '')) if k.get('origin') else '',
                         '; '.join(by_issue.get(k['code'], [])), '; '.join(apps(k)), '; '.join(links.get(k['code'], [])), k.get('basis', '')])
    grp_rows, mem_rows = [], []
    for g in groups:
        members = g.get('members', [])
        text = '; '.join('%s%s' % (m['issue'], (' (%s)' % m['role']) if m.get('role') else '') for m in members)
        gapps = sorted({a for m in members for a in apps(idx.get(m['issue'], {}))})
        grp_rows.append([g['code'], g['type'], g.get('reasoning', ''), text, len(members), g.get('confirmedBy', ''), g.get('date', ''),
                         g.get('lowestSimilarity', '') if g['type'] == 'SIM' else '', g.get('state', 'active'), '; '.join(gapps)])
        for m in members:
            mem_rows.append([g['code'], m['issue'], m.get('role', ''), g['type'], g.get('state', 'active'), idx.get(m['issue'], {}).get('status', '')])
    risk_rows = []
    for r in sorted(reg.get('riskRegister', []), key=lambda x: bc.id_number(x['code'])):
        risk_rows.append([r['code'], r.get('description', ''), r.get('evidence', ''),
                          '; '.join('%s:%s' % (c.get('application', ''), c.get('objectId', '')) for c in r.get('components', [])),
                          '; '.join(r.get('relatedIssues', [])), r.get('source', ''), r.get('basis', ''), r.get('state', 'active'),
                          '%s:%s' % (r.get('origin', {}).get('application', ''), r.get('origin', {}).get('localId', '')) if r.get('origin') else ''])
    return iss_rows, grp_rows, mem_rows, risk_rows


ISSUE_COLS = [('Code', 'Derived', 10), ('Type', 'BA-owned', 16), ('Status', 'BA-owned', 22), ('Blocker', 'BA-owned', 9),
              ('Effective blocker', 'Derived', 20), ('Source', 'Mixed', 24), ('Owner', 'Mixed', 18), ('Category', 'Interpreted', 16),
              ('Description', 'Mixed', 70), ('Evidence', 'Mixed', 40), ('Components', 'Observed', 34), ('Resolution', 'BA-owned', 40),
              ('Origin', 'Derived', 14), ('Groups', 'Derived', 22), ('Applications', 'Derived', 14), ('Portfolio links', 'Derived', 16),
              ('Basis', 'Derived', 12)]
GROUP_COLS = [('Code', 'Derived', 14), ('Type', 'Derived', 8), ('Reasoning', 'BA-owned', 60), ('Members', 'Derived', 48),
              ('Member count', 'Derived', 10), ('Confirmed by', 'BA-owned', 16), ('Date', 'BA-owned', 12),
              ('Lowest similarity', 'Derived', 12), ('State', 'BA-owned', 9), ('Applications', 'Derived', 14)]
MEM_COLS = [('Group', 'Derived', 14), ('Issue', 'Derived', 10), ('Role', 'BA-owned', 10), ('Group type', 'Derived', 10),
            ('Group state', 'Derived', 10), ('Issue status', 'Derived', 22)]
RISK_COLS = [('Code', 'Derived', 10), ('Description', 'Interpreted', 70), ('Evidence', 'Observed', 40), ('Components', 'Observed', 34),
             ('Related issues', 'Derived', 20), ('Source', 'Interpreted', 30), ('Basis', 'Derived', 12), ('State', 'Derived', 9),
             ('Origin', 'Derived', 14)]


def write_table(wb, name, cols, rows):
    ws = wb.add_worksheet(name)
    hdr = wb.add_format({'bold': True, 'border': 1, 'bg_color': '#1F3864', 'font_color': '#FFFFFF', 'text_wrap': True, 'valign': 'vcenter'})
    wrap = wb.add_format({'text_wrap': True, 'valign': 'top'})
    for c, (h, basis, w) in enumerate(cols):
        ws.write(0, c, basis, wb.add_format({'bg_color': BAND[basis], 'align': 'center', 'italic': True, 'font_size': 9, 'border': 1}))
        ws.write(1, c, h, hdr)
        ws.set_column(c, c, w, wrap)
    for r, row in enumerate(rows):
        for c, v in enumerate(row):
            ws.write(r + 2, c, v)
    ws.freeze_panes(2, 1 if name != 'Membership' else 0)
    ws.autofilter(1, 0, max(1 + len(rows), 2), len(cols) - 1)
    ws.set_row(1, 30)
    return ws


def issue_view(wb, n_iss, n_grp, n_mem, fallback_only):
    ws = wb.add_worksheet('Issue View')
    bold = wb.add_format({'bold': True})
    head = wb.add_format({'bold': True, 'bg_color': '#1F3864', 'font_color': '#FFFFFF', 'border': 1, 'text_wrap': True})
    inp = wb.add_format({'bold': True, 'bg_color': '#FFFF99', 'border': 2})
    note = wb.add_format({'italic': True, 'font_color': '#7F7F7F'})
    wrap = wb.add_format({'text_wrap': True, 'valign': 'top'})
    ws.set_column(0, 0, 16)
    ws.set_column(1, 1, 18)
    ws.set_column(2, 3, 28)
    ws.set_column(4, 11, 20)
    ws.write(0, 0, 'Issue code', bold)
    ws.write(0, 1, 'KI-001', inp)
    ws.write(0, 2, 'Pick or type a KI code in the yellow cell. Everything below follows it.', note)
    ws.data_validation(0, 1, 0, 1, {'validate': 'list', 'source': '=Issues!$A$3:$A$%d' % n_iss, 'error_type': 'warning'})
    I = 'Issues!$%s$3:$%s$' + str(n_iss)
    ic = lambda col: I % (col, col)
    # 1. the issue (INDEX/MATCH: works in every Excel version)
    ws.write(2, 0, '1. The issue', bold)
    cols = [('Code', 'A'), ('Type', 'B'), ('Status', 'C'), ('Blocker', 'D'), ('Effective blocker', 'E'), ('Source', 'F'), ('Owner', 'G'),
            ('Category', 'H'), ('Groups', 'N'), ('Applications', 'O')]
    for c, (h, _) in enumerate(cols):
        ws.write(3, c, h, head)
        ws.write_formula(4, c, '=IFERROR(INDEX(%s,MATCH($B$1,%s,0)),"not found")' % (ic(cols[c][1]), ic('A')), wrap)
    ws.write(5, 0, 'Description', bold)
    ws.write_formula(5, 1, '=IFERROR(INDEX(%s,MATCH($B$1,%s,0)),"")' % (ic('I'), ic('A')), wrap)
    ws.write(6, 0, 'Components', bold)
    ws.write_formula(6, 1, '=IFERROR(INDEX(%s,MATCH($B$1,%s,0)),"")' % (ic('K'), ic('A')), wrap)

    G = 'Groups!$%s$3:$%s$' + str(n_grp)
    M = 'Membership!$%s$3:$%s$' + str(n_mem)
    gc = lambda col: G % (col, col)
    mc = lambda col: M % (col, col)
    if not fallback_only:
        ws.write(8, 0, '2. Groups that contain the issue (FILTER: Excel 365 or 2021; up to 30 rows)', bold)
        for c, h in enumerate(['Group', 'Type', 'Reasoning', 'Members', 'Count', 'Confirmed by', 'Date', 'Lowest similarity', 'State', 'Applications']):
            ws.write(9, c, h, head)
        f = '=IFERROR(FILTER(Groups!$A$3:$J$%d,COUNTIFS(%s,%s,%s,$B$1)>0),"no group")' % (n_grp, mc('A'), gc('A'), mc('B'))
        ws.write_dynamic_array_formula(10, 0, 10, 0, f)
        ws.write(42, 0, '3. Co-members: the other issues in those groups (FILTER; up to 60 rows)', bold)
        for c, h in enumerate(['Group', 'Issue', 'Role', 'Group type', 'Group state', 'Issue status']):
            ws.write(43, c, h, head)
        f = ('=IFERROR(FILTER(Membership!$A$3:$F$%d,(COUNTIFS(%s,%s,%s,$B$1)>0)*(%s<>$B$1)),"none")'
             % (n_mem, mc('A'), mc('A'), mc('B'), mc('B')))
        ws.write_dynamic_array_formula(44, 0, 44, 0, f)
    # fallback block (older Excel): AGGREGATE/INDEX helper rows
    c0 = 12 if not fallback_only else 0
    ws.set_column(c0, c0 + 8, 18)
    top = 8
    ws.write(top, c0, 'Older Excel (no FILTER): groups of the issue, 25 rows', bold)
    for c, h in enumerate(['Group', 'Type', 'Reasoning', 'Members', 'State']):
        ws.write(top + 1, c0 + c, h, head)
    first, last = top + 2, top + 1 + GROUP_ROWS_FALLBACK
    colL = xlsxwriter.utility.xl_col_to_name(c0)
    for r in range(first, last + 1):
        rown = r + 1
        ws.write_formula(r, c0, '=IFERROR(INDEX(%s,AGGREGATE(15,6,(ROW(%s)-ROW(Membership!$B$3)+1)/(%s=$B$1),ROWS(%s$%d:%s%d))),"")'
                         % (mc('A'), mc('B'), mc('B'), colL, first + 1, colL, rown))
        for k, src in enumerate(['B', 'C', 'D', 'I']):
            ws.write_formula(r, c0 + 1 + k, '=IF($%s%d="","",IFERROR(INDEX(%s,MATCH($%s%d,%s,0)),""))' % (colL, rown, gc(src), colL, rown, gc('A')), wrap)
    ctop = last + 2
    ws.write(ctop, c0, 'Older Excel: co-members of those groups, 100 rows', bold)
    for c, h in enumerate(['Group', 'Issue', 'Role', 'Group type', 'Group state', 'Issue status', 'helper: membership row']):
        ws.write(ctop + 1, c0 + c, h, head)
    cf = ctop + 2
    gl = '$%s$%d:$%s$%d' % (colL, first + 1, colL, last + 1)
    hcol = xlsxwriter.utility.xl_col_to_name(c0 + 6)
    for r in range(cf, cf + CO_ROWS_FALLBACK):
        rown = r + 1
        ws.write_formula(r, c0 + 6, '=IFERROR(AGGREGATE(15,6,(ROW(%s)-ROW(Membership!$B$3)+1)/((%s<>$B$1)*(COUNTIF(%s,%s)>0)),ROWS(%s$%d:%s%d)),"")'
                         % (mc('B'), mc('B'), gl, mc('A'), hcol, cf + 1, hcol, rown))
        for k, src in enumerate(['A', 'B', 'C', 'D', 'E', 'F']):
            ws.write_formula(r, c0 + k, '=IF($%s%d="","",INDEX(%s,$%s%d))' % (hcol, rown, mc(src), hcol, rown))
    ws.freeze_panes(1, 0)
    return ws


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('registry')
    ap.add_argument('out')
    ap.add_argument('--portfolio-links')
    ap.add_argument('--fallback-formulas', action='store_true', help='write only the older-Excel block in the Issue View')
    a = ap.parse_args(argv)
    if xlsxwriter is None:
        bc.die('XlsxWriter is not importable. It lives in the user site-packages: run this script with `python -E` (not -I), '
               'or install it with `pip install XlsxWriter`.', 1)
    reg = bc.read_json(a.registry)
    if reg is None:
        bc.die('registry not found: %s' % a.registry, 2)
    links = bc.read_json(a.portfolio_links, {}) if a.portfolio_links else {}
    iss, grp, mem, risk = build_rows(reg, links or {})
    tmp = a.out + '.tmp'
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    wb = xlsxwriter.Workbook(tmp, {'use_future_functions': True})
    wb.set_properties({'title': 'Registry of Known Issues', 'comments': 'Generated by tools/ki_to_xlsx.py from known-issues.json. Read-only view.'})
    n_iss, n_grp, n_mem = max(2 + len(iss), 3), max(2 + len(grp), 3), max(2 + len(mem), 3)
    write_table(wb, 'Issues', ISSUE_COLS, iss)
    write_table(wb, 'Groups', GROUP_COLS, grp)
    write_table(wb, 'Membership', MEM_COLS, mem)
    issue_view(wb, n_iss, n_grp, n_mem, a.fallback_formulas)
    write_table(wb, 'Risk Register', RISK_COLS, risk)
    ws = wb.add_worksheet('README')
    ws.set_column(0, 0, 26)
    ws.set_column(1, 1, 110)
    bold = wb.add_format({'bold': True})
    lines = [('Registry of Known Issues', 'Generated %s from known-issues.json (run %s). Project %s. Read-only view: change records through findings and the BA, then regenerate.'
              % (bc.now_iso(), reg.get('lastImportRun', ''), reg.get('project', ''))),
             ('Counts', '%d issues, %d groups (%d active), %d risks, %d membership rows.' % (len(iss), len(grp), sum(1 for g in reg.get('groups', []) if g.get('state', 'active') == 'active'), len(risk), len(mem))),
             ('Types', 'Open Question, Defect Candidate (suspected, source suspicious-behavior), Legacy Defect (BusinessOwner approved, always Closed). Every type is reproduced as the source behaves.'),
             ('Groups', 'GR-SIM similar to, GR-BLK blocks / blocked by, GR-CAU causes / caused by, GR-LNK linked to. Groups link issues; nothing is merged.'),
             ('Effective blocker', 'Derived: the issue is a blocker itself and not Closed, or an issue that blocks it is not Closed. Stories citing it stay in draft.'),
             ('Basis band (row 1)', 'Observed = read from the source. Derived = computed by a script. Interpreted = written by a model, with evidence. Mixed = each record carries its own basis (column Basis). BA-owned = typed by a person; an import never overwrites it.'),
             ('Issue View', 'Type or pick a KI code in B1. Block 1 shows the issue, block 2 the groups that contain it, block 3 the other issues in those groups. '
                            'Excel 365/2021 uses FILTER (columns A to J). The block from column M uses AGGREGATE/INDEX helper rows and works in older Excel (25 groups, 100 co-members at most).'),
             ('Simple filter', 'Without formulas: autofilter "contains KI-001" on the Groups column of Issues or on the Members column of Groups.'),
             ('Not tested here', 'The FILTER and AGGREGATE formulas were checked structurally (openpyxl) and not calculated by Excel in the build environment.')]
    for r, (k, v) in enumerate(lines):
        ws.write(r, 0, k, bold)
        ws.write(r, 1, v, wb.add_format({'text_wrap': True, 'valign': 'top'}))
    wb.close()
    os.replace(tmp, a.out)
    print('wrote %s: %d issues, %d groups, %d membership rows, %d risks' % (a.out, len(iss), len(grp), len(mem), len(risk)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
