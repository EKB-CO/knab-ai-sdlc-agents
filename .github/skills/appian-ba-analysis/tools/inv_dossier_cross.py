#!/usr/bin/env python3
"""Compact dossier for the cross-cutting passes (capabilities, personas, journeys, state models, couplings): one read for the whole application.

Usage: python -I inv_dossier_cross.py <assembled work dir> <out dossier.json> [--parsed parsed.json]

Reads the pass files of an assembled work folder (inv_assemble.py) and writes a compact view: every object with purpose and capability,
the batch capabilities to consolidate, every business rule (one line), candidate issue (Open Question or Defect Candidate), execution pattern, entry point,
plus the process-model flow starters. Statements are cut to keep the dossier small; ids let the reader open the pass files for detail.
"""
import sys, os, json, collections
sys.dont_write_bytecode = True


SKIP_TYPES = ('constant', 'folder', 'rulesFolder', 'processModelFolder', 'connectedSystem', 'document', 'application')


def cut(s, n):
    s = ' '.join(str(s or '').split())
    return s if len(s) <= n else s[:n - 1] + '…'


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__); return 2
    d, out = a[0], a[1]
    P = {}
    for f in os.listdir(d):
        if f.startswith('pass') and f.endswith('.json'):
            for k, v in json.load(open(os.path.join(d, f), encoding='utf-8')).items():
                P.setdefault(k, []).extend(v if isinstance(v, list) else [v])
    dos = {'about': 'compact view of the whole application for the cross-cutting passes; ids refer to the assembled pass files',
           'counts': {k: len(v) for k, v in P.items()},
           'objects': [{'id': o['id'], 'name': o['name'], 'type': o.get('type'), 'purpose': cut(o.get('purpose'), 110), 'capability': o.get('businessCapability'), 'status': o.get('status')} for o in P.get('objects', []) if o.get('type') not in SKIP_TYPES],
           'objectsOmitted': dict(collections.Counter(o.get('type') for o in P.get('objects', []) if o.get('type') in SKIP_TYPES)),
           'batchCapabilities': [{'id': c['id'], 'name': c.get('name'), 'description': cut(c.get('description'), 140)} for c in P.get('capabilities', [])],
           'rules': [{'id': r['id'], 'type': r.get('type'), 'objects': r.get('objectIds'), 'statement': cut(r.get('statement'), 105), 'at': cut(r.get('location'), 60)} for r in P.get('businessRules', [])],
           'candidateIssues': [{'id': x['id'], 'type': x.get('type'), 'source': x.get('source'), 'category': x.get('category'), 'owner': x.get('owner'), 'blocker': x.get('blocker'),
                                'objects': [c.get('objectId') for c in x.get('components', []) if isinstance(c, dict)], 'what': cut(x.get('description'), 120)} for x in P.get('candidateIssues', [])],
           'patterns': [{'id': x['id'], 'kind': x.get('kind'), 'objects': x.get('objectIds'), 'driver': cut(x.get('driver'), 80)} for x in P.get('executionPatterns', [])],
           'entryPoints': P.get('entryPoints', []),
           'notStateful': [{'item': cut(x.get('item'), 80), 'reason': cut(x.get('reason'), 100)} for x in P.get('notStateful', [])],
           'configuration': [{'key': c.get('key'), 'objectId': c.get('objectId'), 'value': cut(c.get('valueOrMasked'), 40)} for c in P.get('configuration', [])][:80]}
    tmp = out + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(dos, f, indent=0, ensure_ascii=False)
        f.flush()
    os.replace(tmp, out)
    print('bytes', os.path.getsize(out), dos['counts'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
