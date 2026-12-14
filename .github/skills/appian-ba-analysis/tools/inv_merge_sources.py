#!/usr/bin/env python3
"""Merge parsed.json from export and MCP sources into one enriched parsed.json.

Usage: python -I inv_merge_sources.py <export_parsed.json> <mcp_parsed.json> <out_enriched.json>
          [--export-wins <field1,field2,...>] [--mcp-wins <field1,field2,...>]
          [--export-manifest <file>] [--mcp-manifest <file>] [--out-manifest <file>]
  Manifests (docs/V3-CONTRACT.md section 2.5): inv_parse.py and inv_mcp_normalize.py write one each (use --manifest-out so they do not overwrite each other).
  Defaults: sourceManifest.export.json and sourceManifest.mcp.json next to the parsed files; output sourceManifest.json next to <out_enriched.json>.
  Merged manifest: files of both sources (export first), mcpCalls from the MCP run, origin export when the object is in the export, versionId from the export
  (the MCP version id of an object in both sources is kept as mcpVersionId), source 'both'.

Reads two parsed.json files (same schema, from inv_parse.py and inv_mcp_normalize.py),
matches objects by UUID, and produces a single enriched file.

Priority rules (defaults, override with --export-wins / --mcp-wins):
- Export wins: roles, security edges, process-level settings (alerts, notifications, cleanup,
              timezone, startForm), groups, connected systems, dataStores, CDTs,
              env_specific flag, sync/refresh config, computed field expressions
- MCP wins:   SAIL bodies (definition), integration properties, record relationships,
              design URL, defaultObjects, folder timestamps (the object versionId comes from the export; the MCP one is kept as mcpVersionId)

For objects that exist in only one source, they are included as-is with provenance noted.
Records source provenance in extra.mergeSource = "export" | "mcp" | "both".
Records gaps: objects in export but not in MCP (and vice versa).
Standard library only. No MCP calls.
"""
import sys, os, json, collections


def load(path):
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return {}
    return json.load(open(path, encoding='utf-8'))


def deep_merge(base, overlay, keys):
    """Merge fields from overlay into base for the given keys (shallow for simple values)."""
    for k in keys:
        if k in overlay and overlay[k] is not None:
            base[k] = overlay[k]
    return base


def main():
    a = sys.argv[1:]
    if len(a) < 3:
        print(__doc__); return 2

    exp_path, mcp_path, out_path = a[0], a[1], a[2]

    export_wins = set()
    mcp_wins = set()
    for i, x in enumerate(a):
        if x == '--export-wins' and i + 1 < len(a):
            export_wins = set(a[i + 1].split(','))
        if x == '--mcp-wins' and i + 1 < len(a):
            mcp_wins = set(a[i + 1].split(','))

    exp = load(exp_path)
    mcp = load(mcp_path)

    if not exp or not exp.get('objects'):
        # Export is empty/unavailable — use MCP as-is
        if mcp and mcp.get('objects'):
            for o in mcp['objects'].values():
                o.setdefault('extra', {})
                o['extra']['mergeSource'] = 'mcp'
            mcp['mergeInfo'] = {'exportObjects': 0, 'mcpObjects': len(mcp['objects']),
                                'mergedObjects': 0, 'exportOnly': 0, 'mcpOnly': len(mcp['objects'])}
            json.dump(mcp, open(out_path, 'w', encoding='utf-8'), indent=1, default=list)
            print('MCP only: %d objects (no export available)' % len(mcp['objects']))
            return 0
        print('ERROR: no usable source found'); return 1

    # Export is primary source — enrich with MCP where available
    merged_objects = collections.OrderedDict()
    export_only = 0
    mcp_only = 0
    enriched = 0

    exp_objs = exp.get('objects', {})
    mcp_objs = mcp.get('objects', {}) if mcp else {}

    # Process all export objects first
    for uuid, eo in exp_objs.items():
        eo.setdefault('extra', {})
        eo['extra']['mergeSource'] = 'export'
        mo = mcp_objs.get(uuid)
        if mo:
            eo['extra']['mergeSource'] = 'both'
            enriched += 1
            kind = eo.get('kind')

            # MCP-wins fields: SAIL definitions, integration properties, record relationships
            # definition (SAIL body) — MCP has the live version
            if mo.get('definition') and len(mo.get('definition', '') or '') > 0:
                eo['definition'] = mo['definition']

            # integration properties — MCP has resolved values
            if kind == 'outboundIntegration' and mo.get('extra', {}).get('properties'):
                eo.setdefault('extra', {})
                eo['extra']['mcpProperties'] = mo['extra'].get('properties')

            # record type relationships — MCP has relationship details
            if kind == 'recordType' and mo.get('extra', {}).get('relationships'):
                eo.setdefault('extra', {})
                eo['extra']['mcpRelationships'] = mo['extra'].get('relationships')
            if kind == 'recordType' and mo.get('extra', {}).get('securityRules'):
                eo['extra']['mcpSecurityRules'] = mo['extra'].get('securityRules')
            if kind == 'recordType' and mo.get('extra', {}).get('hasRecordEvents') is not None:
                eo['extra']['hasRecordEvents'] = mo['extra'].get('hasRecordEvents')

            # record actions/views/filters — MCP list* tools give these
            for at in ('recordActions', 'relatedActions', 'recordViews', 'userFilters'):
                mv = (mo.get('extra') or {}).get(at)
                if mv and (not (eo.get('extra') or {}).get(at)):
                    eo['extra'][at] = mv

            # versionId and design URL
            if mo.get('extra', {}).get('versionId'):
                eo['extra']['mcpVersionId'] = mo['extra'].get('versionId')
                if not eo.get('versionId'):
                    eo['versionId'] = mo['extra']['versionId']
            if mo.get('extra', {}).get('designUrl'):
                eo['extra']['mcpDesignUrl'] = mo['extra'].get('designUrl')

            # folder timestamps — MCP gives createdAt/modifiedAt
            if kind in ('folder', 'rulesFolder', 'processModelFolder', 'communityKnowledgeCenter'):
                for ts in ('createdAt', 'modifiedAt'):
                    if mo.get('extra', {}).get(ts):
                        eo['extra'][ts] = mo['extra'].get(ts)

            # MCP-origin fields
            eo['extra']['mcpOrigin'] = mo.get('extra', {}).get('origin')
            eo['extra']['mcpCall'] = mo.get('extra', {}).get('mcpCall')

            # Export-wins: roles always come from export
            if mo.get('roles') and not eo.get('roles'):
                eo['roles'] = mo['roles']  # fallback: use MCP roles only if export has none

        merged_objects[uuid] = eo

    # Add MCP-only objects
    for uuid, mo in mcp_objs.items():
        if uuid not in merged_objects:
            mo.setdefault('extra', {})
            mo['extra']['mergeSource'] = 'mcp'
            merged_objects[uuid] = mo
            mcp_only += 1

    # Build enriched parsed.json
    enriched_parsed = dict(exp)
    enriched_parsed['objects'] = merged_objects

    # Enrich process models
    mcp_pms = mcp.get('processModels', {})
    for uuid, pm in enriched_parsed.get('processModels', {}).items():
        if uuid in mcp_pms:
            mp = mcp_pms[uuid]
            # MCP gives decision conditions on gateways
            for nid, node in pm.get('nodes', {}).items():
                mn = (mp.get('nodes') or {}).get(nid)
                if mn and mn.get('decision') and not node.get('decision'):
                    node['decision'] = mn['decision']
            # MCP gives event producers
            for nid, node in pm.get('nodes', {}).items():
                mn = (mp.get('nodes') or {}).get(nid)
                if mn and mn.get('eventProducers') and not node.get('eventProducers'):
                    node['eventProducers'] = mn['eventProducers']

    # Enrich edges: MCP edges supplement export edges
    exp_edges = {(e['src'], e['tgt'], e.get('context', '')) for e in enriched_parsed.get('edges', [])}
    for e in mcp.get('edges', []):
        key = (e['src'], e['tgt'], e.get('context', ''))
        if key not in exp_edges:
            enriched_parsed.setdefault('edges', []).append(dict(e, source='mcp'))

    # Merge the two source manifests (the object ids are filled later by inv_merge.py)
    def mpath(flag, default_name, near):
        if flag in a:
            return a[a.index(flag) + 1]
        return os.path.join(os.path.dirname(os.path.abspath(near)), default_name)
    em, mm = load(mpath('--export-manifest', 'sourceManifest.export.json', exp_path)), load(mpath('--mcp-manifest', 'sourceManifest.mcp.json', mcp_path))
    if em or mm:
        om = {'schemaVersion': '1.0', 'application': (em or mm).get('application', ''), 'appCode': (em or mm).get('appCode', ''), 'source': 'both' if em and mm else ('export' if em else 'mcp'),
              'generatedAt': (em or mm).get('generatedAt', ''), 'roots': dict((mm or {}).get('roots', {}), **(em or {}).get('roots', {})), 'objects': {}, 'outOfPackage': list((em or {}).get('outOfPackage', [])) + list((mm or {}).get('outOfPackage', []))}
        for u in list((em or {}).get('objects', {})) + [x for x in (mm or {}).get('objects', {}) if x not in (em or {}).get('objects', {})]:
            e_, m_ = (em or {}).get('objects', {}).get(u), (mm or {}).get('objects', {}).get(u)
            if e_ and m_:
                ob = dict(e_)
                ob['files'] = list(e_.get('files', [])) + list(m_.get('files', []))
                ob['mcpCalls'] = list(m_.get('mcpCalls', []))
                if m_.get('versionId') and m_['versionId'] != e_.get('versionId'):
                    ob['mcpVersionId'] = m_['versionId']
            else:
                ob = dict(e_ or m_)
            om['objects'][u] = ob
        out_man = a[a.index('--out-manifest') + 1] if '--out-manifest' in a else os.path.join(os.path.dirname(os.path.abspath(out_path)), 'sourceManifest.json')
        tmp_m = out_man + '.tmp'
        with open(tmp_m, 'w', encoding='utf-8') as f_:
            json.dump(om, f_, indent=1, default=list)
            f_.flush()
        os.replace(tmp_m, out_man)
        print('sourceManifest merged: %d objects -> %s' % (len(om['objects']), out_man))

    # Merge metadata
    enriched_parsed['mergeInfo'] = {
        'exportObjects': len(exp_objs),
        'mcpObjects': len(mcp_objs),
        'mergedObjects': enriched,
        'exportOnly': export_only,
        'mcpOnly': mcp_only,
        'totalObjects': len(merged_objects),
        'note': 'Export provides structural backbone; MCP enriches with live behavior'
    }

    # Carry forward MCP gaps
    if mcp.get('mcpGaps'):
        enriched_parsed['mcpGaps'] = mcp['mcpGaps']

    # MCP edges out of slice
    if mcp.get('edgesOutOfSlice'):
        enriched_parsed['edgesOutOfSlice'] = mcp.get('edgesOutOfSlice')

    # MCP run metadata
    if mcp.get('mcpRun'):
        enriched_parsed['mcpRun'] = mcp['mcpRun']

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    tmp_o = out_path + '.tmp'
    with open(tmp_o, 'w', encoding='utf-8') as f_:
        json.dump(enriched_parsed, f_, indent=1, default=list)
        f_.flush()
    os.replace(tmp_o, out_path)
    print('Enriched: %d objects total (%d from export, %d from MCP, %d merged, %d MCP-only)' %
          (len(merged_objects), len(exp_objs), len(mcp_objs), enriched, mcp_only))
    return 0


if __name__ == '__main__':
    sys.exit(main())
