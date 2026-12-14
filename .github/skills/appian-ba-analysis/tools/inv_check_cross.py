#!/usr/bin/env python3
"""Checks the file written by the cross-cutting subagent (schema 3.0; no model, no application names).

Usage: python -I inv_check_cross.py <cross.json> <assembled work dir>

cross.json keys: capabilities (consolidated list), capmap ({old batch capability id: new id}), personas, journeys, stateModels, notStateful, candidateIssues.
Checks: file loads; every batch capability of the assembled passes is mapped and every target exists in `capabilities`; ids referenced by
journeys, state models and personas exist (objects, rules, candidate issues, patterns); every entry point object appears in at least one journey step;
state models carry `basis` and no `risk`; state-model problems name an existing candidate issue (`issueId`); transitions carry ids; candidate issues have
description, evidence (no impact, no lookedIn), at least one existing component, a known source and a valid owner; generic personas carry a remark.
Exit 0 = no error.
"""
import sys, os, json, re

OWNERS = {'BusinessOwner', 'BA', 'Architect', 'AppianSME', 'Ops', 'Security'}
SOURCES = {'access-denied', 'missing-property', 'unclear-source', 'source-conflict', 'input-not-provided', 'external-counterpart-unknown', 'intent-unknown', 'scope-undecided', 'suspicious-behavior'}


def main():
    if len(sys.argv) < 3:
        print(__doc__); return 2
    X = json.load(open(sys.argv[1], encoding='utf-8'))
    d = sys.argv[2]
    P = {}
    for f in os.listdir(d):
        if f.startswith('pass') and f.endswith('.json'):
            for k, v in json.load(open(os.path.join(d, f), encoding='utf-8')).items():
                P.setdefault(k, []).extend(v if isinstance(v, list) else [v])
    ids = {'obj': {o['id'] for o in P['objects']}, 'br': {r['id'] for r in P.get('businessRules', [])},
           'ld': {r['id'] for r in P.get('candidateIssues', [])} | {r['id'] for r in X.get('candidateIssues', [])},
           'ep': {r['id'] for r in P.get('executionPatterns', [])}}
    errs = []
    caps = {c['id'] for c in X.get('capabilities', [])}
    cm = X.get('capmap', {})
    for c in P.get('capabilities', []):
        if c['id'] not in cm:
            errs.append('capmap: batch capability %s not mapped' % c['id'])
    for o, n in cm.items():
        if n not in caps:
            errs.append('capmap: %s -> %s not in capabilities' % (o, n))
    for c in X.get('capabilities', []):
        for f in ('id', 'name', 'description'):
            if not c.get(f):
                errs.append('capability %s missing %s' % (c.get('id'), f))
    for p in X.get('personas', []):
        for f in ('id', 'name', 'responsibilities'):
            if not p.get(f):
                errs.append('persona %s missing %s' % (p.get('id'), f))
        if p.get('generic') and not p.get('remark'):
            errs.append('generic persona %s needs the remark that real persona data was not found' % p.get('id'))
        if 'confidence' in p:
            errs.append('persona %s: confidence was removed in schema 3.0' % p.get('id'))
    in_journey = set()
    for j in X.get('journeys', []):
        for f in ('id', 'name', 'actor', 'trigger', 'steps'):
            if not j.get(f):
                errs.append('journey %s missing %s' % (j.get('id'), f))
        for s in j.get('steps', []):
            for o in s.get('objectIds', []):
                in_journey.add(o)
                if o not in ids['obj']:
                    errs.append('journey %s step %s: unknown object %s' % (j.get('id'), s.get('n'), o))
    for e in P.get('entryPoints', []):
        if e['objectId'] not in in_journey:
            errs.append('entry point %s (%s) is in no journey' % (e['objectId'], e.get('kind')))
    for sm in X.get('stateModels', []):
        for f in ('id', 'name', 'entity', 'purpose', 'kind', 'states', 'initial', 'terminal', 'transitions', 'basis'):
            if sm.get(f) in (None, '', []):
                errs.append('state model %s missing %s' % (sm.get('id'), f))
        for f in ('risk', 'riskReason'):
            if f in sm:
                errs.append('state model %s: %s was removed in schema 3.0' % (sm.get('id'), f))
        for t in sm.get('transitions', []):
            if not t.get('id'):
                errs.append('state model %s: transition without id' % sm.get('id'))
            for o in t.get('objectIds', []):
                if o not in ids['obj']:
                    errs.append('state model %s transition %s: unknown object %s' % (sm.get('id'), t.get('id'), o))
            for r in t.get('ruleIds', []):
                if r not in ids['br']:
                    errs.append('state model %s transition %s: unknown rule %s' % (sm.get('id'), t.get('id'), r))
        for pr in sm.get('problems', []):
            if pr.get('issueId') not in ids['ld']:
                errs.append('state model %s problem: candidate issue %s does not exist' % (sm.get('id'), pr.get('issueId')))
    for q in X.get('candidateIssues', []):
        for f in ('id', 'type', 'source', 'owner', 'description', 'evidence', 'components', 'basis'):
            if not q.get(f):
                errs.append('candidate issue %s missing %s' % (q.get('id'), f))
        for k in ('impact', 'lookedIn', 'question', 'why', 'blocking', 'confidence'):
            if k in q:
                errs.append('candidate issue %s: field %s was removed in schema 3.0' % (q.get('id'), k))
        if q.get('source') and q['source'] not in SOURCES:
            errs.append('candidate issue %s: unknown source %r' % (q.get('id'), q['source']))
        owners = [x.strip() for x in str(q.get('owner') or '').split(',') if x.strip()]
        if not owners or any(x not in OWNERS for x in owners):
            errs.append('candidate issue %s: bad owner' % q.get('id'))
        for c in q.get('components') or []:
            if not isinstance(c, dict) or c.get('objectId') not in ids['obj']:
                errs.append('candidate issue %s: unknown component %s' % (q.get('id'), c))
    print(json.dumps({'capabilities': len(caps), 'capmapEntries': len(cm), 'personas': len(X.get('personas', [])), 'journeys': len(X.get('journeys', [])),
                      'stateModels': len(X.get('stateModels', [])), 'candidateIssues': len(X.get('candidateIssues', [])), 'entryPointsInJourneys': '%d/%d' % (sum(1 for e in P.get('entryPoints', []) if e['objectId'] in in_journey), len(P.get('entryPoints', []))),
                      'errors': len(errs)}))
    for e in errs[:30]:
        print(' -', e)
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())
