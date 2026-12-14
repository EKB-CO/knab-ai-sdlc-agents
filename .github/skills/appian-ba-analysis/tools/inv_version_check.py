#!/usr/bin/env python3
"""Version check: compare export and MCP object lists to verify they match.

Usage: python -I inv_version_check.py <export_parsed.json> <listApplicationObjects.json> [--json]

Without MCP access, use a saved listApplicationObjects.json from a previous fetch.
Reports: object count comparison, UUID overlap percentage, version confidence.
Exit 0 = match confirmed, 1 = mismatch found, 2 = usage error.

Standard library only.
"""
import sys, os, json


def load(path):
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return {}
    return json.load(open(path, encoding='utf-8'))


def extract_mcp_uuids(list_obj):
    """Extract all UUIDs from a listApplicationObjects response."""
    uuids = {}
    list_obj = list_obj or {}
    for key, val in list_obj.items():
        items = val.get('items', val) if isinstance(val, dict) else val
        if not isinstance(items, list):
            continue
        for it in items:
            u = it.get('uuid')
            if u:
                uuids[u] = {'type': key, 'name': it.get('name', '')}
    return uuids


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__); return 2
    as_json = '--json' in a

    exp = load(a[0])
    mcp_list = load(a[1])

    if not exp or not exp.get('objects'):
        print('ERROR: export parsed.json is empty or missing', file=sys.stderr); return 1

    exp_uuids = set(exp['objects'].keys())
    mcp_uuids = extract_mcp_uuids(mcp_list)

    exp_count = len(exp_uuids)
    mcp_count = len(mcp_uuids)
    overlap = exp_uuids & set(mcp_uuids.keys())
    overlap_pct = round(100 * len(overlap) / exp_count, 1) if exp_count else 0
    exp_only = exp_uuids - set(mcp_uuids.keys())
    mcp_only = set(mcp_uuids.keys()) - exp_uuids

    # Confidence assessment
    if overlap_pct >= 95 and abs(exp_count - mcp_count) <= max(exp_count * 0.05, 5):
        confidence = 'high'
        verdict = 'exportCurrent'
    elif overlap_pct >= 80:
        confidence = 'medium'
        verdict = 'exportPossiblyStale'
    else:
        confidence = 'low'
        verdict = 'exportStale'

    result = {
        'exportObjectCount': exp_count,
        'mcpObjectCount': mcp_count,
        'overlapCount': len(overlap),
        'overlapPercent': overlap_pct,
        'exportOnlyCount': len(exp_only),
        'mcpOnlyCount': len(mcp_only),
        'confidence': confidence,
        'verdict': verdict,
        'exportOnlySample': sorted(exp_only)[:5],
        'mcpOnlySample': sorted(mcp_only)[:5],
    }

    if as_json:
        json.dump(result, sys.stdout, indent=1)
    else:
        print(f'Export: {exp_count} objects, MCP: {mcp_count} objects')
        print(f'Overlap: {result["overlapCount"]} ({overlap_pct}%)')
        print(f'Export-only: {result["exportOnlyCount"]}, MCP-only: {result["mcpOnlyCount"]}')
        print(f'Confidence: {confidence} ({verdict})')
        if result['exportOnlySample']:
            print(f'Export-only UUIDs: {result["exportOnlySample"]}')
        if result['mcpOnlySample']:
            print(f'MCP-only UUIDs: {result["mcpOnlySample"]}')

    return 0 if confidence == 'high' else 1


if __name__ == '__main__':
    sys.exit(main())
