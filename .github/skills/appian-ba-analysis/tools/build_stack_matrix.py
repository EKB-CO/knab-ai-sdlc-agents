#!/usr/bin/env python3
"""Generate the verification stack matrix from the coverage workbook (docs/V3-CONTRACT.md section 4.2).

Usage: python -E build_stack_matrix.py <story-coverage-matrices.xlsx> <out.json> [--stack appian] [--sheet NAME] [--summary-sheet NAME]

Reads the stack's sheet (default: the first sheet whose name starts with the stack name, case-insensitive) and the stack's column of the
summary sheet ('Summary (cross-stack)'). Writes agents/verification/stacks/<stack>/coverage-matrix.json with the keys
_generated, stack, storyTypes, levels, levelCounts, matrix, summary. Deterministic: the same workbook gives the same bytes.
Cell format of the stack sheet: first line = level (FULL, PARTIAL, GAP, NOT NEEDED), the rest = the note.
Needs openpyxl (user site-packages): run with `python -E`. Exit 0 ok, 1 missing library or sheet, 2 usage.
"""
import argparse
import os
import re
import sys
import warnings

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ba_common as bc  # noqa: E402

try:
    import openpyxl
except ImportError:  # pragma: no cover
    openpyxl = None

LEVELS = ['FULL', 'PARTIAL', 'GAP', 'NOT NEEDED']
STORY_TYPES = {'A': 'Capability', 'B': 'Behavior', 'C': 'Data', 'D': 'Integration'}


def split_cell(v):
    t = str(v or '').strip()
    first, _, rest = t.partition('\n')
    level = first.strip().upper()
    if level not in LEVELS:
        bc.die('unknown coverage level %r in cell %r' % (first, t[:60]), 1)
    return level, rest.strip()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('xlsx')
    ap.add_argument('out')
    ap.add_argument('--stack', default='appian')
    ap.add_argument('--sheet')
    ap.add_argument('--summary-sheet', default='Summary (cross-stack)')
    a = ap.parse_args(argv)
    if openpyxl is None:
        bc.die('openpyxl is not importable. It lives in the user site-packages: run this script with `python -E` (not -I).', 1)
    warnings.simplefilter('ignore')
    wb = openpyxl.load_workbook(a.xlsx, data_only=True)
    name = a.sheet or next((n for n in wb.sheetnames if n.lower().startswith(a.stack.lower())), None)
    if name is None or name not in wb.sheetnames:
        bc.die('no sheet for stack %r in %s (sheets: %s)' % (a.stack, a.xlsx, ', '.join(wb.sheetnames)), 1)
    ws = wb[name]
    matrix, counts = [], {l: 0 for l in LEVELS}
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0] is None or str(row[0]).strip() == '':
            continue
        cov = {}
        for key, cell in zip('ABCD', row[2:6]):
            level, note = split_cell(cell)
            cov[key] = {'level': level, 'note': note}
            counts[level] += 1
        matrix.append({'number': str(row[0]).strip(), 'section': str(row[1] or '').strip(), 'coverage': cov,
                       'otherType': str(row[6]).strip() if len(row) > 6 and row[6] is not None else ''})
    summary, hdr, col = [], [], None
    if a.summary_sheet in wb.sheetnames:
        sws = wb[a.summary_sheet]
        hdr = [str(c.value or '') for c in sws[1]]
        col = next((i for i, h in enumerate(hdr) if h.lower().startswith(a.stack.lower())), None)
        if col is not None:
            for row in sws.iter_rows(min_row=2, values_only=True):
                if row[0] is None or str(row[0]).strip() == '':
                    continue
                summary.append({'number': str(row[0]).strip(), 'section': str(row[1] or '').strip(), a.stack.lower(): str(row[col] or '').strip()})
    doc = {'_generated': 'by a script from docs/%s, sheet "%s" and the %s column of the summary sheet. Do not edit by hand; regenerate after the workbook changes.'
                         % (os.path.basename(a.xlsx), name, re.sub(r'\s*\(.*$', '', hdr[col]) if summary else a.stack),
           'stack': a.stack.lower(), 'storyTypes': STORY_TYPES, 'levels': LEVELS, 'levelCounts': counts, 'matrix': matrix, 'summary': summary}
    bc.write_json_atomic(a.out, doc)
    print('wrote %s: stack %s, %d sections, %s, %d summary rows' % (a.out, a.stack, len(matrix), ', '.join('%s %d' % kv for kv in counts.items()), len(summary)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
