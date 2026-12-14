"""Generates inventory.xlsx from inventory.json (schema 3.0; nothing typed by hand). A read-only view for people: no sign-off, scope or review columns.

Usage: python -E inventory_to_xlsx.py <inventory.json> <out.xlsx> [--hints <target-hints.json>] [--basis <field-basis.json>] [--gate <quality-gate.json>]
Requires openpyxl (on this machine it lives in the user site-packages: run with `python -E`, not `python -I`).
Layout: agents/appian-inventory/outputs/xlsx-layout.md. Row 1 of every data sheet is the basis band (Observed / Derived / Interpreted / Mixed from
field-basis.json, coloured), row 2 the header, row 3 onward the data. Without --hints the workbook has no target-technology columns.
The validator and self-check result is read from work/quality-gate.json (next to the inventory, or --gate).
"""
import sys, os, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inv_subtypes import parts_summary
from inv_common import is_out_of_package
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import CellIsRule

if len(sys.argv) < 3:
    print(__doc__)
    sys.exit(2)


class Loose(dict):
    """a missing optional field reads as an empty value (sources such as MCP runs do not fill every optional field)"""
    def __missing__(self, key):
        return ''


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


INV = json.load(open(sys.argv[1], encoding='utf-8'), object_hook=Loose)
OUT = sys.argv[2]
HINTS = json.load(open(arg('--hints'), encoding='utf-8')) if arg('--hints') else None
HERE = os.path.dirname(os.path.abspath(__file__))
BASIS_PATH = arg('--basis', os.path.join(HERE, '..', 'agents', 'appian-inventory', 'schema', 'field-basis.json'))
BASIS = json.load(open(BASIS_PATH, encoding='utf-8')).get('fields', {}) if os.path.exists(BASIS_PATH) else {}
GATE_PATH = arg('--gate') or next((p for p in (os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), '..', 'work', 'quality-gate.json'),
                                                os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), 'work', 'quality-gate.json')) if os.path.exists(p)), None)
GATE = json.load(open(GATE_PATH, encoding='utf-8')) if GATE_PATH else None
OBJ = {o['id']: o for o in INV['objects']}
OBJ_ROW = {}
BAND_WARN = []

HDR_FILL = PatternFill('solid', fgColor='1F4E78')
HDR_FONT = Font(bold=True, color='FFFFFF')
BAND_FILL = {'Observed': PatternFill('solid', fgColor='C6EFCE'), 'Derived': PatternFill('solid', fgColor='DDEBF7'),
             'Interpreted': PatternFill('solid', fgColor='FCE4D6'), 'Mixed': PatternFill('solid', fgColor='E4DFEC')}
RED = PatternFill('solid', bgColor='FFC7CE', fgColor='FFC7CE')
AMB = PatternFill('solid', bgColor='FFEB9C', fgColor='FFEB9C')
REDF = Font(color='9C0006', bold=True)
AMBF = Font(color='7F6000', bold=True)
THIN = Side(style='thin', color='BFBFBF')
CELL_BASIS = {'observed': 'Observed', 'derived': 'Derived', 'interpreted': 'Interpreted'}

wb = Workbook()
wb.remove(wb.active)


def nm(i):
    return '%s %s' % (i, OBJ[i]['name']) if i in OBJ else str(i)


def names(ids):
    return '; '.join(nm(i) for i in ids)


def band_of(path):
    if not path:
        return ''
    if path in BASIS:
        return BASIS[path]
    reg = path.split('[]')[0] + '[]'
    return BASIS.get(reg, '')


def sheet(title, cols, rows, basis_col=None, freeze='B3'):
    """cols: list of (header, field path or None, width, wrap). basis_col: header of a record-level basis column (coloured per value)."""
    ws = wb.create_sheet(title)
    hdr = [c[0] for c in cols]
    ws.append([band_of(c[1]) for c in cols])
    ws.append(hdr)
    for j, c in enumerate(cols, 1):
        b = ws.cell(row=1, column=j)
        b.fill = BAND_FILL.get(b.value, PatternFill())
        b.font = Font(italic=True, size=9, color='404040')
        b.alignment = Alignment(horizontal='center')
        if not b.value and c[1]:
            BAND_WARN.append('%s: %s (%s)' % (title, c[0], c[1]))
        h = ws.cell(row=2, column=j)
        h.fill = HDR_FILL
        h.font = HDR_FONT
        h.alignment = Alignment(wrap_text=True, vertical='center')
    for r in rows:
        ws.append(list(r))
    ws.freeze_panes = freeze
    ws.auto_filter.ref = 'A2:%s%d' % (get_column_letter(len(hdr)), max(3, ws.max_row))
    for idx, c in enumerate(cols, 1):
        ws.column_dimensions[get_column_letter(idx)].width = c[2]
    for row in ws.iter_rows(min_row=3, max_row=ws.max_row):
        for c in row:
            c.alignment = Alignment(wrap_text=bool(cols[c.column - 1][3]), vertical='top')
            c.border = Border(top=THIN, bottom=THIN, left=THIN, right=THIN)
    ws.row_dimensions[2].height = 30
    n = max(ws.max_row, 3)
    for j, c in enumerate(cols, 1):
        col = get_column_letter(j)
        rng = '%s3:%s%d' % (col, col, n)
        if c[0] == 'Blocker':
            ws.conditional_formatting.add(rng, CellIsRule(operator='equal', formula=['"YES"'], fill=RED, font=REDF))
        if c[0] == 'Type' and title == 'Candidate Issues':
            ws.conditional_formatting.add(rng, CellIsRule(operator='equal', formula=['"Defect Candidate"'], fill=AMB, font=AMBF))
        if c[0] == 'Status':
            ws.conditional_formatting.add(rng, CellIsRule(operator='equal', formula=['"unreferenced"'], fill=AMB, font=AMBF))
        if basis_col and c[0] == basis_col:
            for v, lab in CELL_BASIS.items():
                ws.conditional_formatting.add(rng, CellIsRule(operator='equal', formula=['"%s"' % v], fill=BAND_FILL[lab]))
    return ws, hdr


def link_ids(ws, hdr, cols):
    """hyperlink cells whose text starts with an OBJ id (first id) to the Objects sheet"""
    for cname in cols:
        if cname not in hdr:
            continue
        ci = hdr.index(cname) + 1
        for r in range(3, ws.max_row + 1):
            c = ws.cell(row=r, column=ci)
            v = str(c.value or '')
            if v.startswith('OBJ-') and v[:8] in OBJ_ROW:
                c.hyperlink = "#'Objects'!A%d" % OBJ_ROW[v[:8]]
                c.font = Font(color='0563C1', underline='single')


YN = {True: 'yes', False: 'no'}

# ------------------------------------------------------------------ Objects (first, for hyperlink rows)
for idx, o in enumerate(INV['objects'], start=3):
    OBJ_ROW[o['id']] = idx
rows = []
for o in INV['objects']:
    sec = '; '.join('%s: %s' % (s['group'], s['level']) for s in o['security'])
    s_ = o['source']
    bs = o['basis']
    rows.append([o['id'], o['name'], o['type'], o['subtype'], parts_summary(o), o['folder'], o['businessCapability'], o['purpose'],
                 (bs['purpose'] if isinstance(bs, dict) and bs['purpose'] else ''), o['evidence'], o['status'], YN.get(o.get('environmentSpecific'), 'UNKNOWN'),
                 len(o['precedents']), len(o['dependents']), ', '.join(o['businessRuleIds']), sec, s_['origin'], s_['appianVersion'], s_['versionId']])
objs_ws, objs_hdr = sheet('Objects', [
    ('ID', 'objects[].id', 11, 0), ('Name', 'objects[].name', 38, 0), ('Type', 'objects[].type', 15, 0), ('Subtype', 'objects[].subtype', 26, 1),
    ('Counts', 'objects[].counts', 52, 1), ('Folder', 'objects[].folder', 28, 1), ('Capability', 'objects[].businessCapability', 30, 1), ('Purpose', 'objects[].purpose', 70, 1),
    ('Purpose basis', 'objects[].basis', 14, 0), ('Evidence', 'objects[].evidence', 40, 1), ('Status', 'objects[].status', 14, 0), ('Env-specific', 'objects[].environmentSpecific', 12, 0),
    ('# Precedents', 'objects[].precedents', 12, 0), ('# Dependents', 'objects[].dependents', 12, 0), ('Business rules', 'objects[].businessRuleIds', 22, 1),
    ('Security (role map)', 'objects[].security', 40, 1), ('Origin', 'objects[].source.origin', 14, 0), ('Appian version', 'objects[].source.appianVersion', 14, 0),
    ('Version id', 'objects[].source.versionId', 34, 0)], rows)

# ------------------------------------------------------------------ Object Totals (sites, record types, process models, subtypes)
if any(o.get('counts') for o in INV['objects']):
    ots = wb.create_sheet('Object Totals')
    ots['A1'] = 'Totals per site, record type and process model'
    ots['A1'].font = Font(bold=True, size=14)
    ots['A2'] = 'Counts are derived by tools/inv_subtypes.py (what each object holds inside). Subtype = the kind of the object; a deduced subtype is marked basis "interpreted" on the Objects sheet.'
    ots['A2'].font = Font(italic=True, color='595959')
    cur = [4]

    def block(title, headers, rows, num_from, note=''):
        r0 = cur[0]
        ots.cell(row=r0, column=1, value=title).font = Font(bold=True, size=12)
        for j, h in enumerate(headers, 1):
            c = ots.cell(row=r0 + 1, column=j, value=h)
            c.fill = HDR_FILL
            c.font = HDR_FONT
            c.alignment = Alignment(wrap_text=True, vertical='center')
        r = r0 + 2
        for row in rows:
            for j, v in enumerate(row, 1):
                c = ots.cell(row=r, column=j, value=v)
                c.border = Border(top=THIN, bottom=THIN, left=THIN, right=THIN)
                c.alignment = Alignment(wrap_text=(j == 2), vertical='top')
                if j == 1 and str(v) in OBJ_ROW:
                    c.hyperlink = "#'Objects'!A%d" % OBJ_ROW[str(v)]
                    c.font = Font(color='0563C1', underline='single')
            r += 1
        if rows:
            ots.cell(row=r, column=2, value='Total').font = Font(bold=True)
            for j in range(num_from, len(headers) + 1):
                c = ots.cell(row=r, column=j, value=sum(x[j - 1] for x in rows if isinstance(x[j - 1], int)))
                c.font = Font(bold=True)
                c.border = Border(top=Side(style='medium', color='1F4E78'))
            r += 1
        if note:
            ots.cell(row=r, column=1, value=note).font = Font(italic=True, color='595959')
            r += 1
        cur[0] = r + 1

    def pv(o, k):
        return (o.get('counts') or {}).get(k, 0)

    sites = [o for o in INV['objects'] if o['type'] == 'site']
    if sites:
        block('Sites', ['ID', 'Site', 'Subtype', 'Pages', 'Interface pages', 'Record list pages', 'Action pages', 'Other pages'],
              [[o['id'], o['name'], o['subtype'], pv(o, 'pages'), pv(o, 'pages.interface'), pv(o, 'pages.recordList'), pv(o, 'pages.action'), pv(o, 'pages.other')] for o in sites], 4)
    rts = [o for o in INV['objects'] if o['type'] == 'recordType']
    if rts:
        block('Record types', ['ID', 'Record type', 'Data access', 'Fields', 'Relationships', 'Views', 'Record actions', 'Related actions', '# Dependents'],
              [[o['id'], o['name'], o['subtype'], pv(o, 'fields'), pv(o, 'relationships'), pv(o, 'views'), pv(o, 'recordActions'), pv(o, 'relatedActions'), len(o['dependents'])] for o in rts], 4,
              note='Not counted: user filters, record-level and field-level security (the current parser does not read them).')
    pms = [o for o in INV['objects'] if o['type'] == 'processModel']
    if pms:
        block('Process models', ['ID', 'Process model', 'Subtype', 'Nodes', 'Events', 'Gateways', 'User tasks', 'Script tasks', 'Smart services', 'Integration calls', 'Subprocesses', 'Flows', 'Lanes', 'Variables', 'Parameters', 'Timers', 'Assignee groups'],
              [[o['id'], o['name'], o['subtype']] + [pv(o, k) for k in ('nodes', 'nodes.events', 'nodes.gateways', 'nodes.userTasks', 'nodes.scriptTasks', 'nodes.smartServices', 'nodes.integrationCalls', 'nodes.subprocesses', 'flows', 'lanes', 'variables', 'parameters', 'timers', 'assigneeGroups')] for o in pms], 4)
    st = collections.Counter((o['type'], o['subtype']) for o in INV['objects'])
    block('Subtypes by object type', ['Type', 'Subtype', 'Objects'], [[t_, s_, n_] for (t_, s_), n_ in sorted(st.items())], 3)
    for col, wdt in zip('ABCDEFGHIJKLMNOPQ', [16, 40, 30, 12, 14, 14, 14, 14, 14, 16, 14, 10, 10, 11, 11, 10, 14]):
        ots.column_dimensions[col].width = wdt
    ots.freeze_panes = 'C4'

# ------------------------------------------------------------------ Dependencies
rows = [[e['from'], OBJ[e['from']]['name'] if e['from'] in OBJ else '', e['to'], OBJ[e['to']]['name'] if e['to'] in OBJ else '', e['kind'], e['locationRef'], e['occurrences'] or 1] for e in INV['dependencies']]
ws, hdr = sheet('Dependencies', [('From ID', 'dependencies[].from', 12, 0), ('From name', 'objects[].name', 36, 0), ('To ID', 'dependencies[].to', 12, 0), ('To name', 'objects[].name', 36, 0),
                                 ('Kind', 'dependencies[].kind', 20, 0), ('Location reference', 'dependencies[].locationRef', 30, 1), ('Occurrences', 'dependencies[].occurrences', 12, 0)], rows)
link_ids(ws, hdr, ['From ID', 'To ID'])
start = ws.max_row + 3
ws.cell(row=start - 1, column=1, value='Unresolved references (objects not exported / internal ids)').font = Font(bold=True)
for j, h in enumerate(['UUID', 'Found in', 'Probable type', 'Reason'], 1):
    c = ws.cell(row=start, column=j, value=h)
    c.fill = HDR_FILL
    c.font = HDR_FONT
for k, u in enumerate(INV['unresolvedReferences'], 1):
    ws.cell(row=start + k, column=1, value=u['uuid'])
    ws.cell(row=start + k, column=2, value=u['foundIn'])
    ws.cell(row=start + k, column=3, value=u['probableType'])
    ws.cell(row=start + k, column=4, value=u['reason'])
    if u['foundIn'] in OBJ_ROW:
        ws.cell(row=start + k, column=2).hyperlink = "#'Objects'!A%d" % OBJ_ROW[u['foundIn']]
        ws.cell(row=start + k, column=2).font = Font(color='0563C1', underline='single')
ws.auto_filter.ref = 'A2:G%d' % (len(INV['dependencies']) + 2)

# ------------------------------------------------------------------ Journeys
rows = []
for j in INV['journeys']:
    for s in j['steps']:
        rows.append([j['id'], j['name'], j['actor'], s['n'], s['actor'], s['action'], names(s['objectIds']), s['outcome'], ' | '.join(j['alternativePaths']) if s['n'] == 1 else '', j['basis']])
sheet('Journeys', [('Journey ID', 'journeys[].id', 12, 0), ('Journey', 'journeys[].name', 40, 1), ('Journey actor', 'journeys[].actor', 30, 1), ('Step', 'journeys[].steps', 8, 0),
                   ('Step actor', 'journeys[].steps', 24, 0), ('Action', 'journeys[].steps', 60, 1), ('Objects', 'journeys[].steps', 60, 1), ('Outcome', 'journeys[].steps', 34, 1),
                   ('Alternative paths', 'journeys[].alternativePaths', 60, 1), ('Basis', 'journeys[].basis', 12, 0)], rows, basis_col='Basis')

# ------------------------------------------------------------------ Business Rules
rows = [[b['id'], b['capabilityId'], b['type'], b['statement'], b['values'], names(b['objectIds']), b['location'], b['evidence']] for b in INV['businessRules']]
sheet('Business Rules', [('BR ID', 'businessRules[].id', 10, 0), ('Capability', 'businessRules[].capabilityId', 12, 0), ('Type', 'businessRules[].type', 16, 0), ('Statement', 'businessRules[].statement', 80, 1),
                         ('Literal values', 'businessRules[].values', 34, 1), ('Objects', 'businessRules[].objectIds', 44, 1), ('Location', 'businessRules[].location', 44, 1),
                         ('Evidence', 'businessRules[].evidence', 60, 1)], rows)

# ------------------------------------------------------------------ State Machines
rows = []
for sm in INV['stateModels']:
    probs = '; '.join('%s (%s)' % (p['type'], p['issueId']) for p in sm['problems'])
    for t in sm['transitions']:
        rows.append([sm['id'], sm['name'], t['id'], t['from'], t['to'], t['trigger'], t['guard'], t['actor'], t['location'], ', '.join(t['ruleIds']), 'yes' if t['testCovered'] else 'no', probs, sm['basis']])
sheet('State Machines', [('SM ID', 'stateModels[].id', 9, 0), ('Machine', 'stateModels[].name', 36, 1), ('Transition ID', 'stateModels[].transitions', 13, 0), ('From', 'stateModels[].transitions', 28, 1),
                         ('To', 'stateModels[].transitions', 28, 1), ('Trigger', 'stateModels[].transitions', 34, 1), ('Guard', 'stateModels[].transitions', 44, 1), ('Actor', 'stateModels[].transitions', 24, 0),
                         ('Location', 'stateModels[].transitions', 44, 1), ('Rules', 'stateModels[].transitions', 14, 0), ('Test covered', 'stateModels[].transitions', 12, 0),
                         ('Problems (candidate issue)', 'stateModels[].problems', 60, 1), ('Basis', 'stateModels[].basis', 12, 0)], rows, basis_col='Basis')

# ------------------------------------------------------------------ Candidate Issues and Candidate Risks
rows = [[d['id'], d['type'], d['source'], d['owner'], 'YES' if d['blocker'] else 'no', d['description'], d['evidence'], names([c['objectId'] for c in d['components']]), d['category'], d['basis']] for d in INV['candidateIssues']]
sheet('Candidate Issues', [('ID (temporary)', 'candidateIssues[].id', 14, 0), ('Type', 'candidateIssues[].type', 16, 0), ('Source', 'candidateIssues[].source', 22, 0), ('Owner', 'candidateIssues[].owner', 20, 0),
                           ('Blocker', 'candidateIssues[].blocker', 9, 0), ('Description', 'candidateIssues[].description', 80, 1), ('Evidence', 'candidateIssues[].evidence', 50, 1),
                           ('Objects', 'candidateIssues[].components', 44, 1), ('Category', 'candidateIssues[].category', 16, 0), ('Basis', 'candidateIssues[].basis', 12, 0)], rows, basis_col='Basis')
rows = [[r['id'], r['description'], r['evidence'], names([c['objectId'] for c in r['components']]), ', '.join(r['relatedIssues']), r['source'], r['basis']] for r in INV['candidateRisks']]
if rows:
    sheet('Candidate Risks', [('ID (temporary)', 'candidateRisks[].id', 14, 0), ('Description', 'candidateRisks[].description', 80, 1), ('Evidence', 'candidateRisks[].evidence', 50, 1),
                              ('Objects', 'candidateRisks[].components', 44, 1), ('Related candidate issues', 'candidateRisks[].relatedIssues', 22, 1), ('Source', 'candidateRisks[].source', 30, 1),
                              ('Basis', 'candidateRisks[].basis', 12, 0)], rows, basis_col='Basis')

# ------------------------------------------------------------------ Processes
rows, nrows = [], []
for o in INV['objects']:
    if o['type'] != 'processModel':
        continue
    d = o['details']
    cats = d['nodeCategories'] or {}
    nodes = d['nodes'] or []
    ut = [n for n in nodes if n['cls'] == 'User Input Task']
    timers = [n['name'] for n in nodes if n['timers']]
    writes = [n['name'] for n in nodes if n['cls'] in ('Write to Data Store Entity', 'Delete from Data Store Entities', 'Export Data Store Entity to CSV')]
    integ = [n['name'] for n in nodes if n['cls'] == 'Call Integration']
    trig = d.get('startForm') and 'start form %s' % d['startForm'] or ''
    if any(n['cls'] == 'Start Node' and n['timers'] for n in nodes):
        trig = 'scheduled: timer on the Start Node' + (' (and start form %s)' % d['startForm'] if d.get('startForm') else '')
    elif not trig:
        trig = 'no start form: started by another object (rule, process or schedule); see Dependencies'
    cl = d.get('cleanup') or {}
    rows.append([o['id'], o['name'], trig, ', '.join(d['lanes'] or []), ', '.join('%s %d' % (k, v) for k, v in sorted(cats.items())),
                 '; '.join('%s -> %s (form %s)' % (n['name'], ' / '.join(n['assignees']) or '?', n['taskForm']) for n in ut) or '(none)',
                 '; '.join(timers) or '(none)', '; '.join(writes), '; '.join(integ) or '(none)', (d.get('alertRecipientsExpr') or '').replace('=', ''),
                 'action %s, archive %s d, delete %s d' % (cl.get('action', 'UNKNOWN'), cl.get('archiveDelay', 'UNKNOWN'), cl.get('deleteDelay', 'UNKNOWN')), ', '.join(d['parameters'] or []) or '(none)'])
    for n in nodes:
        nrows.append([o['id'], o['name'], n['id'], n['name'], n['cls'], n['lane'], ' / '.join(n['assignees']), n['taskForm'] or '',
                      '; '.join('%s: %s' % (e['param'], e['expr']) for e in n['expressions']), '; '.join(n['outputs']), '; '.join('-> %s %s' % (f['to'], f['label']) for f in n['flows'])])
D = 'objects[].details'
ws, hdr = sheet('Processes', [('ID', 'objects[].id', 11, 0), ('Process model', 'objects[].name', 36, 1), ('Trigger', D, 40, 1), ('Lanes', D, 30, 1), ('Nodes by type', D, 36, 1), ('User tasks + assignees', D, 60, 1),
                              ('Timers', D, 22, 1), ('Data writes/deletes/exports', D, 50, 1), ('Integrations', D, 36, 1), ('Alert recipients (expr)', D, 40, 1), ('Archiving', D, 30, 1), ('Parameters', D, 24, 1)], rows)
link_ids(ws, hdr, ['ID'])
ws, hdr = sheet('Process Nodes', [('Process ID', 'objects[].id', 11, 0), ('Process model', 'objects[].name', 34, 0), ('Node', D, 8, 0), ('Name', D, 36, 1), ('Class', D, 28, 0), ('Lane', D, 18, 0),
                                  ('Assignee(s)', D, 30, 1), ('Task form', D, 30, 0), ('Expressions', D, 70, 1), ('Output mappings', D, 70, 1), ('Flows', D, 40, 1)], nrows)
link_ids(ws, hdr, ['Process ID'])

# ------------------------------------------------------------------ Data Model (no PII column)
rows = []
for d in INV['dataModel']:
    first = True
    for f in d['fields']:
        rows.append([d['cdt'], d['entity'], d['table'], d['recordType'], f['cdtField'], f['xsdType'], f['column'], f['type'], f['key'], f['recordField'], '; '.join(d['issues']) if first else ''])
        first = False
sheet('Data Model', [('CDT', 'dataModel[]', 36, 0), ('Entity', 'dataModel[]', 36, 0), ('Table', 'dataModel[]', 36, 0), ('Record type', 'dataModel[]', 30, 0), ('CDT field', 'dataModel[]', 24, 0),
                     ('XSD type', 'dataModel[]', 16, 0), ('Column', 'dataModel[]', 24, 0), ('Column definition (annotation)', 'dataModel[]', 26, 1), ('Key', 'dataModel[]', 10, 0),
                     ('Record field', 'dataModel[]', 24, 0), ('Issues (per CDT, first row)', 'dataModel[].issues', 80, 1)], rows)

# ------------------------------------------------------------------ Execution Patterns (operations are part of this register)
EP = INV.get('executionPatterns', [])
if EP:
    rows = [[e['id'], e['kind'], names(e['objectIds']), e['where'], e['driver'], e['bound'], e['sideEffects'], e['termination'], e['explanation'], e['evidence'], e['candidateId'], e['basis']] for e in EP]
    sheet('Execution Patterns', [('EP ID', 'executionPatterns[].id', 10, 0), ('Kind', 'executionPatterns[].kind', 16, 0), ('Objects', 'executionPatterns[].objectIds', 36, 1), ('Where', 'executionPatterns[].where', 40, 1),
                                 ('Driver', 'executionPatterns[].driver', 40, 1), ('Bound', 'executionPatterns[].bound', 24, 1), ('Side effects', 'executionPatterns[].sideEffects', 36, 1),
                                 ('Termination', 'executionPatterns[].termination', 36, 1), ('Explanation', 'executionPatterns[].explanation', 60, 1), ('Evidence', 'executionPatterns[].evidence', 50, 1),
                                 ('Candidate', 'executionPatterns[].candidateId', 12, 0), ('Basis', 'executionPatterns[].basis', 12, 0)], rows, basis_col='Basis')
FL = INV.get('interfaceFlows', [])
if FL:
    rows = []
    for f in FL:
        nm_ = OBJ[f['objectId']]['name'] if f['objectId'] in OBJ else f['objectId']
        for d_, items in (('upstream', f.get('upstream', [])), ('downstream', f.get('downstream', [])), ('inner', f.get('inner', []))):
            for x in items:
                rows.append([f['id'], f['objectId'], nm_, f['role'], d_, x.get('kind', ''), (OBJ[x['objectId']]['name'] if x.get('objectId') in OBJ else x.get('name', x.get('target', ''))), x.get('trigger', ''), x.get('location', '')])
        if not f.get('upstream'):
            rows.append([f['id'], f['objectId'], nm_, f['role'], 'upstream', 'NONE', 'no caller found (orphan?)', '', ''])
        c = f.get('contract') or {}
        if c:
            rows.append([f['id'], f['objectId'], nm_, f['role'], 'contract', 'ruleInputs', '; '.join('%s:%s%s' % (r.get('name'), r.get('type'), '*' if r.get('required') else '') for r in c.get('ruleInputs', [])) or '-', '', str(c.get('returns', ''))])
    ws, hdr = sheet('Interface Flow', [('Flow ID', 'interfaceFlows[]', 10, 0), ('Object ID', 'interfaceFlows[]', 11, 0), ('Object', 'interfaceFlows[]', 36, 1), ('Role', 'interfaceFlows[]', 16, 0),
                                       ('Direction', 'interfaceFlows[]', 12, 0), ('Kind', 'interfaceFlows[]', 16, 0), ('Target / contract', 'interfaceFlows[]', 60, 1), ('Trigger', 'interfaceFlows[]', 30, 1),
                                       ('Location / returns', 'interfaceFlows[]', 50, 1)], rows)
    link_ids(ws, hdr, ['Object ID'])
CPL = INV.get('couplings', [])
if CPL:
    rows = [[c['id'], c['medium'], c['name'], '; '.join(c['writers']), '; '.join(c['readers'])] for c in CPL]
    sheet('Couplings', [('CP ID', 'couplings[]', 10, 0), ('Medium', 'couplings[]', 14, 0), ('Name', 'couplings[]', 36, 1), ('Writers', 'couplings[]', 60, 1), ('Readers', 'couplings[]', 70, 1)], rows)
EXT = INV.get('externalInterfaces', [])
if EXT:
    rows = [[e['id'], e['locality'], e['direction'], e['counterpart'], e['protocol'], e['auth'], YN.get(e.get('envSpecific'), ''), names(e['objectIds']), e['trigger'], e['data'], e['errorHandling'], YN.get(e.get('consumerKnown'), '')] for e in EXT]
    sheet('External Interfaces', [('EI ID', 'externalInterfaces[].id', 9, 0), ('Locality', 'externalInterfaces[].locality', 12, 0), ('Direction', 'externalInterfaces[].direction', 11, 0),
                                  ('Counterpart', 'externalInterfaces[].counterpart', 44, 1), ('Protocol', 'externalInterfaces[].protocol', 26, 1), ('Auth', 'externalInterfaces[].auth', 24, 1),
                                  ('Env-specific', 'externalInterfaces[].envSpecific', 12, 0), ('Objects', 'externalInterfaces[].objectIds', 36, 1), ('Trigger', 'externalInterfaces[].trigger', 40, 1),
                                  ('Data', 'externalInterfaces[].data', 50, 1), ('Error handling', 'externalInterfaces[].errorHandling', 40, 1), ('Consumer known', 'externalInterfaces[].consumerKnown', 14, 0)], rows)
rows = [[p['id'], p['name'], p['version'], names(p['usedBy'])] for p in INV['plugins']]
if rows:
    sheet('Plugins', [('Plugin id', 'plugins[].id', 34, 0), ('Name', 'plugins[].name', 36, 0), ('Version', 'plugins[].version', 12, 0), ('Used by', 'plugins[].usedBy', 70, 1)], rows)

# ------------------------------------------------------------------ Security (persona x action; generic personas carry their remark) and Config
rows = []
for p in INV['personas']:
    if p['generic']:
        rows.append(['persona (generic)', '%s %s' % (p['id'], p['name']), p['remark'], '', '', ''])
for s in INV['securityMatrix']:
    rows.append(['persona x action', s['persona'], s['action'], 'yes' if s['allowed'] else 'no', names(s['enforcedBy']), s['basis']])
for g in INV['groupUsage']:
    rows.append(['group usage', g['group'], '; '.join(g['usedBy'][:12]) + (' ...' if len(g['usedBy']) > 12 else ''), '', '', ''])
sheet('Security', [('Section', None, 18, 0), ('Persona / group', 'securityMatrix[].persona', 34, 1), ('Action / used by / remark', 'securityMatrix[].action', 80, 1), ('Allowed', 'securityMatrix[].allowed', 9, 0),
                   ('Enforced by', 'securityMatrix[].enforcedBy', 60, 1), ('Basis', 'securityMatrix[].basis', 12, 0)], rows, basis_col='Basis')
rows = [[c['key'], nm(c['objectId']), c['valueOrMasked'], 'yes' if c['perEnvironment'] else 'no'] for c in INV['configuration']]
if rows:
    sheet('Config', [('Key', 'configuration[]', 42, 1), ('Object', 'configuration[]', 44, 1), ('Value (masked)', 'configuration[]', 60, 1), ('Per environment', 'configuration[]', 14, 0)], rows)

# ------------------------------------------------------------------ Test Basis and Traceability
TB = INV.get('testBasis', [])
if TB:
    rows = [[t_['id'], ', '.join(t_['covers']), t_['precondition'], t_['input'], t_['expectedLegacy'], t_['observe'], t_['basis']] for t_ in TB]
    sheet('Test Basis', [('TB ID', 'testBasis[].id', 9, 0), ('Covers', 'testBasis[].covers', 28, 1), ('Precondition', 'testBasis[].precondition', 40, 1), ('Input', 'testBasis[].input', 44, 1),
                         ('Expected (legacy)', 'testBasis[].expectedLegacy', 60, 1), ('How to observe', 'testBasis[].observe', 44, 1), ('Basis', 'testBasis[].basis', 12, 0)], rows, basis_col='Basis')
    cov = collections.defaultdict(list)
    for t_ in TB:
        for c_ in t_['covers']:
            cov[c_].append(t_['id'])
    jr = collections.defaultdict(set)
    for j in INV.get('journeys', []):
        for s_ in j.get('steps', []):
            for i_ in s_.get('objectIds', []):
                jr[i_].add(j['id'])
    items = [(b['id'], 'business rule', b['statement'], b['objectIds']) for b in INV['businessRules']]
    items += [(tr['id'], 'transition', '%s: %s -> %s' % (sm['name'], tr['from'], tr['to']), tr.get('objectIds', [])) for sm in INV['stateModels'] for tr in sm['transitions']]
    items += [(e['id'], 'execution pattern', e['kind'] + ': ' + e['where'], e.get('objectIds', [])) for e in EP]
    items += [(e['id'], 'external interface', e['counterpart'], e.get('objectIds', [])) for e in EXT]
    items += [(l['id'], 'defect candidate', l['description'][:160], [c['objectId'] for c in l['components']]) for l in INV['candidateIssues'] if str(l['id']).startswith('LD-')]
    items += [('SEC-%d' % (i_ + 1), 'role x action', '%s: %s' % (s_['persona'], s_['action']), s_.get('enforcedBy', [])) for i_, s_ in enumerate(INV['securityMatrix'])]
    rows = [[i_, k_, d_, names(o_[:4]), ', '.join(sorted({j_ for x_ in o_ for j_ in jr.get(x_, [])})), ', '.join(cov.get(i_, [])) or 'NOT COVERED', 'yes' if cov.get(i_) else 'NO'] for i_, k_, d_, o_ in items]
    ws, hdr = sheet('Traceability', [('Item', None, 12, 0), ('Kind', None, 18, 0), ('Description', None, 80, 1), ('Objects', None, 44, 1), ('Journeys', None, 18, 0), ('Test basis', 'testBasis[].id', 22, 0), ('Covered', None, 10, 0)], rows)
    cl = get_column_letter(hdr.index('Covered') + 1)
    ws.conditional_formatting.add('%s3:%s%d' % (cl, cl, max(ws.max_row, 3)), CellIsRule(operator='equal', formula=['"NO"'], fill=RED, font=REDF))

# ------------------------------------------------------------------ Summary (counts and the validator result; no complexity, disposition or risk figures)
ws = wb.create_sheet('Summary')
S = INV['summary']
ws['A1'] = 'Summary'
ws['A1'].font = Font(bold=True, size=14)
r = 3
ws.cell(row=r, column=1, value='Objects per type and status').font = Font(bold=True)
r += 1
types = sorted({o['type'] for o in INV['objects']})
for j, h in enumerate(['Type', 'active', 'unreferenced', 'Total'], 1):
    c = ws.cell(row=r, column=j, value=h)
    c.fill = HDR_FILL
    c.font = HDR_FONT
cnt = collections.Counter((o['type'], o['status']) for o in INV['objects'])
for t in types:
    r += 1
    ws.cell(row=r, column=1, value=t)
    ws.cell(row=r, column=2, value=cnt[(t, 'active')])
    ws.cell(row=r, column=3, value=cnt[(t, 'unreferenced')])
    ws.cell(row=r, column=4, value=cnt[(t, 'active')] + cnt[(t, 'unreferenced')])
r += 1
ws.cell(row=r, column=1, value='Total').font = Font(bold=True)
ws.cell(row=r, column=4, value=len(INV['objects'])).font = Font(bold=True)
r += 2
ws.cell(row=r, column=1, value='Candidate issues by type and source').font = Font(bold=True)
by = collections.Counter((c['type'], c['source']) for c in INV['candidateIssues'])
for (t, s_), n_ in sorted(by.items()):
    r += 1
    ws.cell(row=r, column=1, value='%s: %s' % (t, s_))
    ws.cell(row=r, column=2, value=n_)
r += 2
ws.cell(row=r, column=1, value='Register totals').font = Font(bold=True)
for k in ('objectsExported', 'objectsTotal', 'businessRules', 'stateMachines', 'candidateIssues', 'blockers', 'candidateRisks', 'executionPatterns', 'externalInterfaces', 'testBasis', 'edges', 'personas', 'capabilities', 'journeys'):
    if k in S:
        r += 1
        ws.cell(row=r, column=1, value=k)
        v_ = S[k]
        ws.cell(row=r, column=2, value=('; '.join('%s: %s' % kv for kv in sorted(v_.items())) if isinstance(v_, dict) else v_))
r += 2
ws.cell(row=r, column=1, value='Quality gate (work/quality-gate.json)').font = Font(bold=True)
r += 1
if GATE:
    for j, h in enumerate(['Check', 'Result', 'Evidence'], 1):
        c = ws.cell(row=r, column=j, value=h)
        c.fill = HDR_FILL
        c.font = HDR_FONT
    for g in GATE.get('checks', []):
        r += 1
        ws.cell(row=r, column=1, value=g['check']).alignment = Alignment(wrap_text=True, vertical='top')
        c = ws.cell(row=r, column=2, value='PASS' if g['passed'] else 'FAIL')
        c.font = Font(bold=True, color='006100' if g['passed'] else '9C0006')
        ws.cell(row=r, column=3, value=g['evidence']).alignment = Alignment(wrap_text=True, vertical='top')
else:
    ws.cell(row=r, column=1, value='No quality-gate.json found: run tools/inv_validate.py --write-gate first.')
ws.column_dimensions['A'].width = 60
ws.column_dimensions['B'].width = 14
ws.column_dimensions['C'].width = 110
ws.column_dimensions['D'].width = 10
ws.freeze_panes = 'B2'

# ------------------------------------------------------------------ README
ws = wb.create_sheet('README')
run = INV['sourceRun']
lines = [
    ('Inventory workbook: ' + str(run['application']) + ' (' + str(run['appCode']) + ')', True),
    ('Generated from inventory.json (schema %s) by tools/inventory_to_xlsx.py. A read-only view: the JSON is the source of truth, and this workbook holds no sign-off, scope or review columns.' % INV['schemaVersion'], False),
    ('', False),
    ('Source run', True),
    ('Appian version %s; export date %s; agent run date %s; inputs: %s.' % (run['appianVersion'], run['exportDate'], run['agentRunDate'], ', '.join(run['inputs'] or [])), False),
    ('Limitations: ' + ' | '.join(run['limitations'] or []), False),
    (('Upgraded from schema %s: some basis and evidence fields are missing and are reported as warnings by the validator.' % run['upgradedFrom']) if run['upgradedFrom'] else '', False),
    ('', False),
    ('Basis legend (the coloured band above every header)', True),
    ('Observed (green) = read directly from the export or MCP metadata; Derived (blue) = computed by a script from observed data; Interpreted (orange) = written by the model, with an evidence quote; Mixed (lilac) = differs per record, the record carries its own Basis cell.', False),
    ('', False),
    ('How to read', True),
    ('Object ids (OBJ-nnnn) are hyperlinks to the Objects sheet (first id in a cell). Row 1 is the basis band, row 2 the header; both and the first column are frozen; every sheet has an autofilter. Secrets are masked as ***MASKED***. UNKNOWN = not determinable from the package (see Candidate Issues).', False),
    ('Candidate issues and candidate risks carry temporary ids (Q-, LD-, R-). The final KI-, GR- and RK- codes exist only in the project-level registry (registry/known-issues.xlsx).', False),
    ('Not in this workbook, by decision: assessment (disposition, complexity, drivers, risk rating, impact, priority), PII classification, scope decisions, review status. The agents run without an assessment until the method is reviewed (docs/assessment-methodology-for-review.md).' + (' The sheet "Target Hints" comes from the optional overlay file target-hints.json and holds suggestions only.' if HINTS else ''), False),
    ('', False),
    ('Sheets', True),
    ('README, Summary, Objects, Object Totals, Dependencies (with unresolved references), Journeys, Business Rules, State Machines, Candidate Issues, Candidate Risks, Execution Patterns, Interface Flow, Couplings, External Interfaces, Processes (+ Process Nodes), Data Model, Plugins, Security, Config, Test Basis, Traceability. Sheets for registers that a run did not produce are omitted.', False),
]
for i, (t, b) in enumerate(lines, 1):
    c = ws.cell(row=i, column=1, value=t)
    c.font = Font(bold=b, size=13 if b else 11)
    c.alignment = Alignment(wrap_text=True, vertical='top')
ws.column_dimensions['A'].width = 150
leg = len(lines) + 2
for k, (lab, fill) in enumerate(BAND_FILL.items()):
    c = ws.cell(row=leg + k, column=1, value=lab)
    c.fill = fill

# ------------------------------------------------------------------ optional overlay: target hints
if HINTS:
    rows = []
    for o in INV['objects']:
        h = (HINTS.get('objects') or {}).get(o['id']) or {}
        if h:
            rows.append(['object', o['id'], o['name'], h.get('hint', ''), h.get('component', '')])
    for cdt, fields in (HINTS.get('dataModel') or {}).items():
        for f, v in fields.items():
            rows.append(['column type', '', '%s.%s' % (cdt, f), v.get('postgresType', ''), ''])
    for k, v in (HINTS.get('stateModels') or {}).items():
        rows.append(['state model', k, '', v, ''])
    for k, v in (HINTS.get('configuration') or {}).items():
        rows.append(['configuration', '', k, v, ''])
    for k, v in (HINTS.get('plugins') or {}).items():
        rows.append(['plugin', '', k, v, ''])
    ws, hdr = sheet('Target Hints', [('Section', None, 16, 0), ('ID', None, 12, 0), ('Name / key', None, 44, 1), ('Hint', None, 90, 1), ('Component', None, 30, 0)], rows)
    link_ids(ws, hdr, ['ID'])

order = [n_ for n_ in ['README', 'Summary', 'Objects', 'Object Totals', 'Dependencies', 'Journeys', 'Business Rules', 'State Machines', 'Candidate Issues', 'Candidate Risks', 'Execution Patterns',
                       'Interface Flow', 'Couplings', 'External Interfaces', 'Processes', 'Process Nodes', 'Data Model', 'Plugins', 'Security', 'Config', 'Test Basis', 'Traceability', 'Target Hints'] if n_ in wb.sheetnames]
wb._sheets = [wb[n] for n in order]
tmp = OUT + '.tmp.xlsx'
wb.save(tmp)
os.replace(tmp, OUT)
print('saved', OUT, [ws.title for ws in wb.worksheets])
if BAND_WARN:
    print('WARNING: %d column(s) without an entry in field-basis.json (empty band cell), e.g. %s' % (len(BAND_WARN), '; '.join(BAND_WARN[:4])))
