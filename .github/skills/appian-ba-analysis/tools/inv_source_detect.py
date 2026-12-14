#!/usr/bin/env python3
"""Auto-detect the available Appian application source (export folder, MCP server, or both).

Usage: python -I inv_source_detect.py --dir <path> [--site <url>] [--json]

Reports what it finds to stdout (human-readable) or as JSON (--json).
Exit code 0 = source found, 1 = no source detected, 2 = usage error.

Detection rules:
- Export: <dir>/app/application/ exists with at least one .xml file,
           and <dir>/app/META-INF/export.log exists.
- MCP:    --site is given (reachability is not checked here; inv_capture.py handles it).

Also reports the export's Appian version from the XML namespace in the application file.

Standard library only. No MCP calls.
"""
import sys
import os
import json
import re
import xml.etree.ElementTree as ET


def find_app_dir(path):
    """Find the app/ directory inside path, handling nested export structures.
    Returns the full path to the directory containing 'application/', 'content/', etc.
    or None if not found."""
    # Direct: <path>/app/application/
    if os.path.isdir(os.path.join(path, 'app', 'application')):
        return os.path.join(path, 'app')
    # One level deep: <path>/*/app/application/
    for d in os.listdir(path):
        d1 = os.path.join(path, d)
        if os.path.isdir(d1) and d != '__MACOSX':
            if os.path.isdir(os.path.join(d1, 'app', 'application')):
                return os.path.join(d1, 'app')
            # Two levels deep (SSDM pattern)
            for d2 in os.listdir(d1):
                d2p = os.path.join(d1, d2)
                if os.path.isdir(d2p) and d2 != '__MACOSX':
                    if os.path.isdir(os.path.join(d2p, 'app', 'application')):
                        return os.path.join(d2p, 'app')
                    if os.path.isdir(os.path.join(d2p, 'application')) and not os.path.isdir(os.path.join(d2p, 'app')):
                        # Direct subdirectory structure (no 'app/' wrapper)
                        return d2p
    return None


def detect_export(path):
    """Returns (isExport, version, objectCount, appDir) or (False, None, 0, None)."""
    app_dir = find_app_dir(path)
    if not app_dir:
        return False, None, 0, None
    app_xml_dir = os.path.join(app_dir, 'application') if os.path.isdir(os.path.join(app_dir, 'application')) else app_dir
    export_log = os.path.join(app_dir, 'META-INF', 'export.log') if os.path.isdir(os.path.join(app_dir, 'META-INF')) else None
    # Detect version from the application XML namespace
    version = None
    try:
        if os.path.isdir(app_xml_dir):
            xml_files = [f for f in os.listdir(app_xml_dir) if f.endswith('.xml')]
        else:
            xml_files = []
        if xml_files:
            raw = open(os.path.join(app_xml_dir, xml_files[0]), encoding='utf-8').read()
            m = re.search(r'xmlns(?::\w+)?="(http://www\.appian\.com/ae/types/\d+)"', raw)
            if m:
                ns = m.group(1)
                yr = ns.rsplit('/', 1)[-1]
                ver_map = {'2009': '21.4'}
                version = ver_map.get(yr, f'unknown namespace {ns}')
    except Exception:
        pass
    # Count objects from export.log
    obj_count = 0
    if export_log and os.path.isfile(export_log):
        try:
            for line in open(export_log, encoding='utf-8'):
                m = re.search(r'Total objects:\s*(\d+)', line)
                if m:
                    obj_count = int(m.group(1))
                    break
        except Exception:
            pass
    # Fallback: count XML/XSD files in subdirectories
    if obj_count == 0:
        for d in os.listdir(app_dir) if os.path.isdir(app_dir) else []:
            dp = os.path.join(app_dir, d)
            if os.path.isdir(dp) and d not in ('META-INF',):
                obj_count += sum(1 for f in os.listdir(dp) if f.endswith('.xml') or f.endswith('.xsd'))
    return True, version, obj_count, app_dir


def detect_extra_dirs(app_dir):
    """Find subdirectories not handled by the 21.4 parser (tempoReport, webApi, etc.)."""
    extras = []
    if not os.path.isdir(app_dir):
        return extras
    standard = {'application', 'connectedSystem', 'content', 'dataStore', 'datatype',
                'group', 'processModel', 'processModelFolder', 'recordType', 'site', 'META-INF'}
    for d in sorted(os.listdir(app_dir)):
        dp = os.path.join(app_dir, d)
        if os.path.isdir(dp) and d not in standard:
            count = len([f for f in os.listdir(dp) if f.endswith('.xml') or f.endswith('.xsd')])
            extras.append({'dir': d, 'count': count})
    return extras


def detect_out_of_package(path):
    """Find SQL, properties, PDF, DOCX files outside the app/ directory."""
    files = []
    for root, _, fs in os.walk(path):
        for f in fs:
            ext = os.path.splitext(f)[1].lower()
            if ext in ('.sql', '.properties', '.pdf', '.docx', '.txt', '.csv'):
                rel = os.path.relpath(os.path.join(root, f), path).replace(os.sep, '/')
                if not rel.startswith('app/') and not rel.startswith('docx_media/'):
                    try:
                        sz = os.path.getsize(os.path.join(root, f))
                    except OSError:
                        sz = 0
                    files.append({'path': rel, 'name': f, 'sizeBytes': sz, 'type': ext.lstrip('.')})
    return sorted(files, key=lambda x: x['path'])


def main():
    args = sys.argv[1:]
    dir_path = None
    site = None
    as_json = False
    i = 0
    while i < len(args):
        if args[i] == '--dir' and i + 1 < len(args):
            i += 1; dir_path = args[i]
        elif args[i] == '--site' and i + 1 < len(args):
            i += 1; site = args[i]
        elif args[i] == '--json':
            as_json = True
        elif args[i] in ('-h', '--help'):
            print(__doc__); return 0
        i += 1

    if not dir_path:
        print("ERROR: --dir is required", file=sys.stderr)
        print(__doc__); return 2

    result = {'sources': [], 'appianVersion': None, 'objectCount': 0, 'extraDirs': [], 'outOfPackageFiles': [], 'appDir': None}
    is_export, version, count, app_dir = detect_export(dir_path)
    if is_export:
        result['sources'].append('export')
        result['appianVersion'] = version
        result['objectCount'] = count
        result['appDir'] = app_dir
        result['extraDirs'] = detect_extra_dirs(app_dir)
    if site:
        result['sources'].append('mcp')
    result['outOfPackageFiles'] = detect_out_of_package(dir_path)

    if not result['sources']:
        if as_json:
            json.dump({'error': 'no source detected', 'path': dir_path}, sys.stdout, indent=1)
        else:
            print(f"No source detected in {dir_path}")
        return 1

    if as_json:
        json.dump(result, sys.stdout, indent=1, default=str)
    else:
        print(f"Sources: {', '.join(result['sources'])}")
        if 'export' in result['sources']:
            print(f"  Appian version: {result['appianVersion'] or 'unknown'}")
            print(f"  Object count (from export.log): {result['objectCount']}")
            if result['extraDirs']:
                for d in result['extraDirs']:
                    print(f"  Extra dir: {d['dir']} ({d['count']} objects)")
        if 'mcp' in result['sources']:
            print(f"  MCP site: {site}")
        if result['outOfPackageFiles']:
            print(f"  Out-of-package files: {len(result['outOfPackageFiles'])}")
            for f in result['outOfPackageFiles'][:10]:
                print(f"    {f['path']} ({f['sizeBytes']} bytes)")
    return 0


if __name__ == '__main__':
    sys.exit(main())
