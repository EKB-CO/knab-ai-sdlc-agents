#!/usr/bin/env python3
"""Candidate SIM sets at 0.80 similarity or above (agents/shared/known-issue-handling.md section 8).

Usage: python -I ki_similarity.py --registry known-issues.json [--threshold 0.80] --out group-candidates.json

Proposes, confirms nothing: the coordinator confirms each set and records it with ki_groups.py add.
Method (deterministic, standard library only): the description of every Known Issue is normalized (lower case; object names, identifiers,
quoted strings and numbers are masked, so '13 integrations' and '7 integrations' compare equal), split into word tokens and compared with
difflib.SequenceMatcher on the token lists (autojunk off). Sets are built greedily in code order as cliques: an issue joins a set only when it
is at least `threshold` similar to EVERY member (similarity is not transitive). An issue is in at most one candidate set, and issues that
already sit in an active SIM group are skipped. `lowestSimilarity` is the minimum pairwise value in the set.
Exit 0 always (candidates are not a failure), 2 usage.
"""
import argparse
import difflib
import itertools
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ba_common as bc  # noqa: E402

TOKEN = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_!:.\-/]*")


def normalize(text):
    """Masked token list of a description."""
    t = re.sub(r'"[^"]*"|\'[^\']*\'|`[^`]*`', ' qq ', str(text or ''))
    out = []
    for tok in TOKEN.findall(t):
        tok = tok.strip('.:-!/')
        if not tok:
            continue
        if re.fullmatch(r'[0-9]+([.,][0-9]+)*', tok):
            out.append('nn')
        elif re.search(r'[0-9_!:/]', tok) or re.search(r'[a-z][A-Z]', tok) or (tok.isupper() and len(tok) > 3 and '-' in tok):
            out.append('xx')
        else:
            out.append(tok.lower())
    # collapse runs of masks so a list of three names equals a list of one
    res = []
    for tok in out:
        if res and tok in ('xx', 'qq', 'nn') and res[-1] == tok:
            continue
        res.append(tok)
    return res


def pair_similarity(a, b):
    """Similarity of two token lists, 0..1 (rounded to 4 places)."""
    if not a or not b:
        return 0.0
    return round(difflib.SequenceMatcher(None, a, b, autojunk=False).ratio(), 4)


def candidates(registry, threshold=0.80):
    issues = sorted(registry.get('knownIssues', []), key=lambda k: bc.id_number(k['code']))
    in_sim = {m['issue'] for g in registry.get('groups', []) if g.get('type') == 'SIM' and g.get('state', 'active') == 'active'
              for m in g.get('members', [])}
    pool = [k for k in issues if k['code'] not in in_sim]
    toks = {k['code']: normalize(k.get('description', '')) for k in pool}
    sim_cache = {}

    def sim(x, y):
        key = (x, y) if x < y else (y, x)
        if key not in sim_cache:
            a, b = toks[x], toks[y]
            # cheap bound before the quadratic matcher
            if not a or not b or 2.0 * min(len(a), len(b)) / (len(a) + len(b)) < threshold:
                sim_cache[key] = 0.0
            else:
                sim_cache[key] = pair_similarity(a, b)
        return sim_cache[key]

    used, out = set(), []
    for k in pool:
        c = k['code']
        if c in used:
            continue
        members = [c]
        for o in pool:
            oc = o['code']
            if oc == c or oc in used or oc in members or bc.id_number(oc) < bc.id_number(c):
                continue
            if all(sim(oc, m) >= threshold for m in members):
                members.append(oc)
        if len(members) >= 2:
            pairs = [{'a': a, 'b': b, 'similarity': sim(a, b)} for a, b in itertools.combinations(members, 2)]
            used.update(members)
            by = {i['code']: i for i in issues}
            out.append({'members': members, 'lowestSimilarity': min(p['similarity'] for p in pairs), 'pairs': pairs,
                        'type': sorted({by[m]['type'] for m in members}), 'source': sorted({by[m]['source'] for m in members}),
                        'applications': sorted({cp['application'] for m in members for cp in by[m].get('components', [])}),
                        'sample': by[members[0]].get('description', '')[:240]})
    return out, len(pool), len(in_sim)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--registry', required=True)
    ap.add_argument('--threshold', type=float, default=0.80)
    ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    reg = bc.read_json(a.registry)
    if reg is None:
        bc.die('registry not found: %s' % a.registry, 2)
    cands, n, skipped = candidates(reg, a.threshold)
    bc.write_json_atomic(a.out, {'schemaVersion': '1.0', 'generatedAt': bc.now_iso(), 'threshold': a.threshold, 'registry': os.path.abspath(a.registry),
                                 'registryHash': bc.sha256_json({'knownIssues': reg.get('knownIssues', []), 'groups': reg.get('groups', [])}),
                                 'compared': n, 'skippedAlreadyInSimGroup': skipped, 'confirmed': False, 'candidates': cands})
    print('%d issues compared (%d skipped: already in a SIM group), %d candidate sets at >= %.2f -> %s'
          % (n, skipped, len(cands), a.threshold, a.out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
