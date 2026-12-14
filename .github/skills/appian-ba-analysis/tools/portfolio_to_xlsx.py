#!/usr/bin/env python3
"""Portfolio Index workbook: portfolio-index.json -> portfolio-index.xlsx (docs/V3-CONTRACT.md section 2.3).

Usage: python -E portfolio_to_xlsx.py <portfolio-index.json> <out.xlsx>

Needs openpyxl (user site-packages: run with `python -E`, not -I). A generated view; the index is derived and never edited by hand.
Sheets: Applications, External Systems, Shared Assets, Edges, Unresolved, README. Row 1 is a basis band (Observed / Derived / Interpreted /
Mixed) over the column headers, row 2 the filterable headers; header rows and the first column are frozen.
Exit 0 ok, 1 missing library, 2 usage.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ba_common as bc  # noqa: E402

try:
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
except ImportError:  # pragma: no cover
    openpyxl = None

BAND = {'Observed': 'DDEBF7', 'Derived': 'E2EFDA', 'Interpreted': 'FFF2CC', 'Mixed': 'EDEDED'}


def props(p):
    def one(x):
        return ('%s (known in %s)' % (x.get('value', ''), x.get('knownIn', ''))) if x.get('status') == 'known' else 'UNKNOWN'
    return [one((p or {}).get(k, {})) for k in ('authentication', 'baseUrl', 'contract', 'owner')]


def used(u):
    return '; '.join('%s:%s%s' % (x['application'], x.get('objectId', ''), ('/' + x['externalInterface']) if x.get('externalInterface') else '') for x in u)


def sheet(wb, name, cols, rows):
    ws = wb.create_sheet(name)
    thin = Side(style='thin', color='999999')
    for c, (h, basis, w) in enumerate(cols, 1):
        a = ws.cell(row=1, column=c, value=basis)
        a.fill = PatternFill('solid', fgColor=BAND[basis])
        a.font = Font(italic=True, size=9)
        a.alignment = Alignment(horizontal='center')
        b = ws.cell(row=2, column=c, value=h)
        b.fill = PatternFill('solid', fgColor='1F3864')
        b.font = Font(bold=True, color='FFFFFF')
        b.alignment = Alignment(wrap_text=True, vertical='center')
        b.border = Border(top=thin, bottom=thin, left=thin, right=thin)
        ws.column_dimensions[get_column_letter(c)].width = w
    for r, row in enumerate(rows, 3):
        for c, v in enumerate(row, 1):
            cell = ws.cell(row=r, column=c, value=v)
            cell.alignment = Alignment(wrap_text=True, vertical='top')
    ws.freeze_panes = 'B3'
    ws.auto_filter.ref = 'A2:%s%d' % (get_column_letter(len(cols)), max(2, 2 + len(rows)))
    ws.row_dimensions[2].height = 30
    return ws


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('index')
    ap.add_argument('out')
    a = ap.parse_args(argv)
    if openpyxl is None:
        bc.die('openpyxl is not importable. It lives in the user site-packages: run this script with `python -E` (not -I).', 1)
    idx = bc.read_json(a.index)
    if idx is None:
        bc.die('index not found: %s' % a.index, 2)
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    sheet(wb, 'Applications', [('App code', 'Observed', 12), ('Name', 'Observed', 40), ('UUID', 'Observed', 44), ('Appian version', 'Observed', 18),
                               ('Inventory', 'Derived', 40), ('Inventory hash', 'Derived', 24)],
          [[x['appCode'], x.get('name', ''), x.get('uuid', ''), x.get('appianVersion', ''),
            next((i['inventory'] for i in idx.get('inputs', []) if i['application'] == x['appCode']), ''),
            next((i['hash'][:16] for i in idx.get('inputs', []) if i['application'] == x['appCode']), '')] for x in idx.get('applications', [])])
    sheet(wb, 'External Systems', [('Id', 'Derived', 9), ('Name', 'Observed', 34), ('Kind', 'Derived', 16), ('Used by (app:object/interface)', 'Observed', 50),
                                   ('Authentication', 'Observed', 26), ('Base URL', 'Observed', 26), ('Contract', 'Observed', 30), ('Owner', 'Observed', 16),
                                   ('Match', 'Derived', 15), ('Confirmed', 'Derived', 10), ('Known Issues', 'Derived', 18), ('Normalized key', 'Derived', 28)],
          [[s['id'], s['name'], s['kind'], used(s['usedBy'])] + props(s['properties']) +
           [s['matchConfidence'], 'yes' if s['confirmed'] else 'no', '; '.join(s.get('knownIssues', [])), s['normalizedKey']] for s in idx.get('externalSystems', [])])
    sheet(wb, 'Shared Assets', [('Id', 'Derived', 9), ('Kind', 'Derived', 16), ('Name', 'Observed', 38), ('Used by (app:object)', 'Observed', 50),
                                ('Match', 'Derived', 15), ('Confirmed', 'Derived', 10), ('Known Issues', 'Derived', 18), ('Normalized key', 'Derived', 28)],
          [[s['id'], s['kind'], s['key'], used(s['usedBy']), s['matchConfidence'], 'yes' if s['confirmed'] else 'no', '; '.join(s.get('knownIssues', [])),
            s['normalizedKey']] for s in idx.get('sharedAssets', [])])
    sheet(wb, 'Edges', [('Id', 'Derived', 9), ('From app', 'Observed', 10), ('From object', 'Observed', 12), ('To app', 'Observed', 10), ('To object', 'Observed', 12),
                        ('To uuid', 'Observed', 30), ('Kind', 'Derived', 24), ('Via', 'Derived', 20), ('Match', 'Derived', 15), ('Confirmed', 'Derived', 10)],
          [[e['id'], e['from']['application'], e['from'].get('objectId', ''), e['to']['application'], e['to'].get('objectId', ''), e['to'].get('uuid', ''),
            e['kind'], e['via'], e['matchConfidence'], 'yes' if e.get('confirmed') else 'no'] for e in idx.get('edges', [])])
    sheet(wb, 'Unresolved', [('App', 'Observed', 10), ('Reference', 'Observed', 56), ('Found in', 'Observed', 12), ('Probable type', 'Interpreted', 16), ('Reason', 'Derived', 24)],
          [[u['application'], u['uuid'], u['foundIn'], u['probableType'], u['reason']] for u in idx.get('unresolvedReferences', [])])
    ws = wb.create_sheet('README')
    ws.column_dimensions['A'].width = 24
    ws.column_dimensions['B'].width = 110
    lines = [('Portfolio Index', 'Generated %s by %s for project %s. Derived and regenerated; nobody edits it by hand.' % (bc.now_iso(), idx.get('builtBy', ''), idx.get('project', ''))),
             ('Counts', '%d applications, %d external systems, %d shared assets, %d edges, %d unresolved references.' % (
                 len(idx.get('applications', [])), len(idx.get('externalSystems', [])), len(idx.get('sharedAssets', [])), len(idx.get('edges', [])), len(idx.get('unresolvedReferences', [])))),
             ('Match and Confirmed', 'exact = same uuid in both inventories (a fact). name-and-type and normalized-name are candidates: Confirmed stays no until the coordinator or the BA lists the match in registry/portfolio-confirmations.json.'),
             ('UNKNOWN', 'A property no inventory knows. Where one application knows it, the value is shown with the application that knows it.'),
             ('Known Issues', 'Registry issues whose components touch the entry (match by application and object id). The registry keeps the other direction.'),
             ('Basis band (row 1)', 'Observed = read from an inventory. Derived = computed by the builder. Interpreted = written by an agent in the inventory.')]
    for r, (k, v) in enumerate(lines, 1):
        ws.cell(row=r, column=1, value=k).font = Font(bold=True)
        c = ws.cell(row=r, column=2, value=v)
        c.alignment = Alignment(wrap_text=True, vertical='top')
    tmp = a.out + '.tmp'
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    wb.save(tmp)
    os.replace(tmp, a.out)
    print('wrote %s: %s' % (a.out, ', '.join('%s %d' % (w.title, max(0, w.max_row - 2)) for w in wb if w.title != 'README')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
