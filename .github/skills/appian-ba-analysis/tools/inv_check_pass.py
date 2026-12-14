#!/usr/bin/env python3
"""One-command check of a pass file written by an analysis subagent (schema 3.0 pass-file contract; no model, no application names).

Usage: python -I inv_check_pass.py <pass.json> <skeleton-pass1.json> <source dir> [<source dir> ...] [--manifest sourceManifest.json] [--dossier dossier.json]

Checks: the file loads; no register or field removed in 3.0 (assessment, openQuestions, legacyDefects, risks, operations, observables, integrations,
confidence, testHint, risk, impact, lookedIn, containsPII, disposition ...); every register entry has the required fields; ids referenced in objectIds and
components exist in the skeleton; candidate issues have the right type for their id prefix (Q- Open Question, LD- Defect Candidate), a known source, a valid
owner, a boolean blocker, a category only on Defect Candidates, at least one component and evidence, and no fix/recommendation field; execution patterns
carry `explanation` and `evidence`; `testInputs` cover an id and carry an `input`; every evidence quote occurs verbatim (whitespace-normalised,
JSON-escape tolerant) in some .json/.sail/.xml file under the source dirs or listed in the manifest. A candidate issue or risk evidence is composite
(object, location, short quote): only its "double quoted" fragments are verified.
With --dossier: for a batch of objects (inv_dossier_obj.py) every `reviewItems` entry must appear in the register `itemCoverage` ([{item, result: rule|defect|issue|pattern|none, ref, why}]).
Every pattern candidate (`patternCandidates`) must appear in the register `patternCoverage` ([{candidate, result: pattern|none, ref, why}]); every node listed in the
dossier's `reviewNodes` must appear in the register `nodeCoverage` ([{objectId, node, result: rule|defect|issue|pattern|none, ref}]; `ref` must name an existing
entry (a business rule, a candidate issue or an execution pattern) unless result is none, and `none` needs a `why`).
Prints one compact summary and the first errors. Exit 0 = no error, 1 = errors.
"""
import sys, os, re, json, glob

# coverage results that must carry a ref: 'defect' (2.x name) and 'issue' (3.0 wording, candidate issue) mean the same thing
COVERAGE_REF_RESULTS = ('rule', 'defect', 'issue', 'pattern')

REQ = {
    'objects': ['id', 'uuid', 'name', 'type', 'purpose', 'businessCapability'],
    'businessRules': ['id', 'statement', 'type', 'objectIds', 'location', 'evidence'],
    'candidateIssues': ['id', 'type', 'source', 'owner', 'blocker', 'description', 'evidence', 'components', 'basis'],
    'candidateRisks': ['id', 'description', 'evidence', 'components', 'basis'],
    'executionPatterns': ['id', 'kind', 'objectIds', 'where', 'driver', 'explanation', 'evidence', 'basis'],
    'entryPoints': ['objectId', 'kind', 'actor'],
    'capabilities': ['id', 'name', 'description'],
    'testInputs': ['covers', 'input'],
}
OWNERS = {'BusinessOwner', 'BA', 'Architect', 'AppianSME', 'Ops', 'Security'}
SOURCES = {'access-denied', 'missing-property', 'unclear-source', 'source-conflict', 'input-not-provided', 'external-counterpart-unknown', 'intent-unknown',
           'scope-undecided', 'suspicious-behavior'}
CATEGORIES = {'null-handling', 'error-handling', 'dead-end', 'bypass', 'race-condition', 'inconsistency', 'validation-gap', 'security', 'data-integrity', 'other'}
REMOVED_REGISTERS = {'assessment', 'openQuestions', 'legacyDefects', 'risks', 'operations', 'observables', 'integrations', 'qualityGate'}
REMOVED_FIELDS = {'confidence', 'testHint', 'risk', 'riskReason', 'impact', 'lookedIn', 'containsPII', 'pii', 'disposition', 'scopeDecision', 'mitigation', 'priority', 'subKind', 'notes', 'outputs'}
QUOTED = re.compile(r'"([^"\n]{3,200})"|\u201c([^\u201d\n]{3,200})\u201d')
FIXWORD = re.compile(r'(?i)^(fix|recommend|recommendation|suggest|proposal|remediation|correction)')


def norm(s):
    return re.sub(r'\s+', ' ', s or '').strip()


def main():
    a = sys.argv[1:]
    dossier = None
    if '--dossier' in a:
        i = a.index('--dossier'); dossier = json.load(open(a[i + 1], encoding='utf-8')); del a[i:i + 2]
    manifest = None
    if '--manifest' in a:
        i = a.index('--manifest'); manifest = a[i + 1]; del a[i:i + 2]
    if len(a) < 2 or (len(a) < 3 and not manifest):
        print(__doc__); return 2
    errs = []
    try:
        j = json.load(open(a[0], encoding='utf-8'))
    except Exception as e:
        print('ERROR file does not load:', e); return 1
    ids = {o['id'] for o in json.load(open(a[1], encoding='utf-8'))['objects']}
    corpus = []
    if manifest and os.path.isfile(manifest):
        man = json.load(open(manifest, encoding='utf-8'))
        mbase = os.path.dirname(os.path.abspath(manifest))
        for mo in man.get('objects', {}).values():
            for f in mo.get('files', []):
                for r in (man.get('roots', {}).get('export'), man.get('roots', {}).get('mcp'), '.'):
                    if r is None:
                        continue
                    fp = os.path.join(r if os.path.isabs(r) else os.path.normpath(os.path.join(mbase, r)), f['path'])
                    if os.path.isfile(fp) and os.path.getsize(fp) < 3000000:
                        t = open(fp, encoding='utf-8', errors='replace').read()
                        corpus.append(norm(t))
                        break
    for d in a[2:]:
        for p in glob.glob(os.path.join(d, '**', '*'), recursive=True):
            if os.path.isfile(p) and p.endswith(('.json', '.sail', '.xml')) and os.path.getsize(p) < 3000000:
                t = open(p, encoding='utf-8', errors='replace').read()
                corpus.append(norm(t))
                try:
                    corpus.append(norm(json.dumps(json.loads(t), ensure_ascii=False)))
                except Exception:
                    pass
    big = '\n'.join(corpus)
    counts, q_ok, q_all = {}, 0, 0
    for reg in sorted(REMOVED_REGISTERS & set(j)):
        errs.append('register %s was removed in schema 3.0' % reg)

    def verbatim(e):
        return e in big or e.replace('"', '\\"') in big or norm(json.dumps(e, ensure_ascii=False)[1:-1]) in big

    for reg, items in j.items():
        if not isinstance(items, list):
            continue
        counts[reg] = len(items)
        for it in items:
            if not isinstance(it, dict):
                continue
            tag = '%s %s' % (reg, it.get('id') or it.get('objectId') or '?')
            for f in REQ.get(reg, []):
                if f not in it or it[f] in (None, '') or (f == 'components' and not it[f]):
                    errs.append('%s: missing %s' % (tag, f))
            if reg in ('objects', 'businessRules', 'candidateIssues', 'candidateRisks', 'executionPatterns', 'capabilities', 'testInputs'):
                for k in sorted(REMOVED_FIELDS & set(it)):
                    errs.append('%s: field %s was removed in schema 3.0' % (tag, k))
            for oid in (it.get('objectIds') or []) + ([it['objectId']] if it.get('objectId') else []) + [c.get('objectId') for c in (it.get('components') or []) if isinstance(c, dict)]:
                if oid not in ids:
                    errs.append('%s: unknown object id %s' % (tag, oid))
            if reg == 'candidateIssues':
                iid = str(it.get('id', ''))
                want = 'Defect Candidate' if iid.startswith('LD-') else 'Open Question'
                if it.get('type') != want:
                    errs.append('%s: type %r does not match the id prefix (Q- Open Question, LD- Defect Candidate)' % (tag, it.get('type')))
                if it.get('source') not in SOURCES:
                    errs.append('%s: source %r is not one of the nine sources' % (tag, it.get('source')))
                elif (it['source'] == 'suspicious-behavior') != (want == 'Defect Candidate'):
                    errs.append('%s: only suspicious-behavior is a Defect Candidate' % tag)
                if want == 'Defect Candidate' and it.get('category') not in CATEGORIES:
                    errs.append('%s: a Defect Candidate needs one of the ten categories' % tag)
                if want == 'Open Question' and it.get('category'):
                    errs.append('%s: an Open Question carries no category' % tag)
                owners = [x.strip() for x in str(it.get('owner') or '').split(',') if x.strip()]
                if not owners or any(x not in OWNERS for x in owners):
                    errs.append('%s: owner %r not in %s' % (tag, it.get('owner'), sorted(OWNERS)))
                if not isinstance(it.get('blocker'), bool):
                    errs.append('%s: blocker must be true or false' % tag)
                for k in it:
                    if FIXWORD.match(k):
                        errs.append('%s: field %s looks like a fix' % (tag, k))
                if want == 'Open Question' and len(str(it.get('description') or '')) > 600:
                    errs.append('%s: describe one precise gap (max 600 chars)' % tag)
            if reg in ('businessRules', 'executionPatterns') and it.get('evidence'):
                q_all += 1
                e = norm(it['evidence'])
                if len(e) > 200:
                    errs.append('%s: evidence longer than 200 chars' % tag)
                if verbatim(e):
                    q_ok += 1
                else:
                    errs.append('%s: evidence not found verbatim: %s' % (tag, e[:70]))
            if reg in ('candidateIssues', 'candidateRisks') and it.get('evidence'):
                if len(str(it['evidence'])) > 200:
                    errs.append('%s: evidence longer than 200 chars' % tag)
                for m in QUOTED.finditer(str(it['evidence'])):
                    fr = norm(m.group(1) or m.group(2))
                    q_all += 1
                    if verbatim(fr):
                        q_ok += 1
                    else:
                        errs.append('%s: quoted evidence not found verbatim: %s' % (tag, fr[:70]))
            if reg == 'testInputs':
                cv = it.get('covers')
                if not (isinstance(cv, str) or (isinstance(cv, list) and cv)):
                    errs.append('%s: covers names no id' % tag)
    if dossier:
        have = {(c.get('objectId'), str(c.get('node'))): c for c in j.get('nodeCoverage', []) if isinstance(c, dict)}
        refs = {it.get('id') for reg in ('businessRules', 'candidateIssues', 'executionPatterns') for it in j.get(reg, []) if isinstance(it, dict)}
        miss = 0
        batch = dossier.get('models', []) + dossier.get('objects', [])
        icov = {(c.get('item')): c for c in j.get('itemCoverage', []) if isinstance(c, dict)}
        imiss = 0
        for m in dossier.get('objects', []):
            for it in m.get('reviewItems', []):
                c = icov.get(it['id'])
                if not c:
                    imiss += 1; errs.append('itemCoverage: %s (%s) not accounted for' % (it['id'], it['kind'])); continue
                if c.get('result') in COVERAGE_REF_RESULTS and c.get('ref') not in refs:
                    errs.append('itemCoverage: %s names unknown ref %s' % (it['id'], c.get('ref')))
                if c.get('result') == 'none' and not c.get('why'):
                    errs.append('itemCoverage: %s result none without why' % it['id'])
        counts['itemCoverageMissing'] = imiss
        for m in dossier.get('models', []):
            for n in m['reviewNodes']:
                c = have.get((m['id'], str(n)))
                if not c:
                    miss += 1; errs.append('nodeCoverage: %s node %s not accounted for' % (m['id'], n)); continue
                if c.get('result') in COVERAGE_REF_RESULTS and c.get('ref') not in refs:
                    errs.append('nodeCoverage: %s node %s names unknown ref %s' % (m['id'], n, c.get('ref')))
                if c.get('result') == 'none' and not c.get('why'):
                    errs.append('nodeCoverage: %s node %s result none without why' % (m['id'], n))
        counts['nodeCoverageMissing'] = miss
        pat_refs = {it.get('id') for it in j.get('executionPatterns', []) if isinstance(it, dict)}
        pcov = {c.get('candidate'): c for c in j.get('patternCoverage', []) if isinstance(c, dict)}
        pmiss = 0
        for m in batch:
            for pcd in m.get('patternCandidates', []):
                c = pcov.get(pcd['id'])
                if not c:
                    pmiss += 1; errs.append('patternCoverage: %s (%s, node %s) not accounted for' % (pcd['id'], pcd['kind'], pcd['node'])); continue
                if c.get('result') == 'pattern' and c.get('ref') not in pat_refs:
                    errs.append('patternCoverage: %s names unknown pattern %s' % (pcd['id'], c.get('ref')))
                if c.get('result') == 'none' and not c.get('why'):
                    errs.append('patternCoverage: %s result none without why' % pcd['id'])
        counts['patternCoverageMissing'] = pmiss
    print(json.dumps({'registers': counts, 'quotesVerified': '%d/%d' % (q_ok, q_all), 'errors': len(errs)}))
    for e in errs[:25]:
        print(' -', e)
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())
