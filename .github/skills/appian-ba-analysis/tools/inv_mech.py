"""Mechanical (judgement-free) facts of an inventory, computed from parsed.json (tools/inv_parse.py).

Used by inv_merge.py (to fill what the agent does not need to type) and by fixture builders.
Nothing here names an application: every value comes from parsed.json.

class Mech(parsed)
  .order(type_of)            uuids sorted by (type order, name); type_of(uuid) -> inventory type
  .security_of(uuid)         effective role map as [{group, level, appianRole}] (inherited roles resolved)
  .folder_path(uuid)         folder chain as text
  .details(uuid, edges, id2name)   auto details (constant values, CDT fields, process model nodes, ...)
  .inputs(uuid)              rule inputs / process parameters
  .edges(id_of)              EdgeList of dependency edges (parsed references + type usage) with kinds assigned
  .function_usage()          [{function, count}]
mask_secrets(text, name)     masks AWS access key ids and API-gateway ids; the whole value when the constant's name looks like a secret
"""
import os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inv_common as C

TYPE_ORDER = ['application', 'folder', 'group', 'dataStore', 'cdt', 'constant', 'interface', 'queryRule', 'expressionRule', 'processModel',
              'recordType', 'site', 'report', 'integration', 'connectedSystem', 'document', 'webApi', 'portal', 'aiSkill', 'dbTable']
KIND_TO_TYPE = {'rule': 'expressionRule', 'constant': 'constant', 'outboundIntegration': 'integration', 'connectedSystem': 'connectedSystem',
                'recordType': 'recordType', 'site': 'site', 'report': 'report', 'group': 'group', 'document': 'document', 'folder': 'folder',
                'rulesFolder': 'folder', 'communityKnowledgeCenter': 'folder', 'processModelFolder': 'folder', 'processModel': 'processModel',
                'datatype': 'cdt', 'dataStore': 'dataStore', 'application': 'application',
                'webApi': 'webApi', 'portal': 'portal', 'aiSkill': 'aiSkill', 'dbTable': 'dbTable'}
LEVEL = {'readers': 'viewer', 'authors': 'editor', 'administrators': 'admin', 'denyReaders': 'denied', 'denyAuthors': 'denied',
         'denyAdministrators': 'denied', 'ADMIN_OWNER': 'admin', 'EDITOR': 'editor', 'VIEWER': 'viewer', 'MANAGER': 'admin',
         'INITIATOR': 'editor', 'EXPLICIT_NONMEMBER': 'denied', 'record_type_administrator': 'admin', 'record_type_viewer': 'viewer',
         'site_administrator': 'admin', 'site_viewer': 'viewer'}


SECRET_NAME = re.compile(r'(API_?KEY|SECRET|PASSWORD|PASSWD|TOKEN|PRIVATE_?KEY|CREDENTIAL)', re.I)     # same list as inv_mcp_normalize.py


def mask_secrets(text, name=None):
    """Masks AWS access key ids and API-gateway ids; with `name` (a constant's name) the WHOLE value is masked when the name looks like a secret
    (password, token, key ...). Placeholders ('(empty; ...)', references 'entity X') and already masked values are left alone."""
    text = re.sub(r'AKIA[0-9A-Z]{16}', '***MASKED***', text or '')
    text = re.sub(r'https://[a-z0-9]+\.execute-api\.', 'https://<api-id>.execute-api.', text)
    if name and SECRET_NAME.search(name) and text.strip() and not text.startswith(('(', '***MASKED***', 'entity ', '<')):
        return '***MASKED***'
    return text


class EdgeList:
    """Dependency edges, one per (from, to, kind). Repeated references are collapsed: the first reference is kept as `locationRef`
    ('line N' | 'node: <name>' | short label | 'n/a') and every further one only raises `occurrences` (schema 3.0: no code text)."""

    def __init__(self):
        self.list, self._idx = [], {}

    def add(self, src, tgt, kind, loc_ref, occurrences=1):
        k = (src, tgt, kind)
        if k in self._idx:
            e = self._idx[k]
            e['occurrences'] += occurrences
            return
        e = {'from': src, 'to': tgt, 'kind': kind, 'locationRef': loc_ref or 'n/a', 'occurrences': occurrences}
        self._idx[k] = e
        self.list.append(e)


class Mech:
    def __init__(self, parsed):
        self.P = parsed
        self.O = parsed['objects']
        self.PMS = parsed['processModels']
        self.ENT = parsed['entities']
        self.name2uuid = {}
        for u, o in self.O.items():
            self.name2uuid.setdefault(o['name'], u)
        self.uid2name = {u: o['name'] for u, o in self.O.items()}
        self._memo = {}

    # ---------------------------------------------------------------- ids
    def default_type(self, u):
        return KIND_TO_TYPE.get(self.O[u]['kind'], 'unknown')

    def order(self, type_of=None):
        type_of = type_of or self.default_type

        def key(u):
            t = type_of(u)
            return (TYPE_ORDER.index(t) if t in TYPE_ORDER else 99, self.O[u]['name'].lower())
        return sorted(self.O.keys(), key=key)

    # ---------------------------------------------------------------- security
    def eff_roles(self, u):
        if u in self._memo:
            return self._memo[u]
        o = self.O[u]
        res = collections.OrderedDict()
        for r in o.get('roles', []):
            key = r['role']
            gs = [self.P['groups'].get(g, g) for g in r['groups']]
            if r.get('inherit') == 'true' and o.get('parent') in self.O and o['kind'] != 'group':
                gs = gs + [g for g in self.eff_roles(o['parent']).get(key, []) if g not in gs]
            if gs:
                res[key] = gs
        self._memo[u] = res
        return res

    def security_of(self, u):
        return [{'group': g, 'level': LEVEL.get(role, 'viewer'), 'appianRole': role} for role, gs in self.eff_roles(u).items() for g in gs]

    # ---------------------------------------------------------------- structure
    def folder_path(self, u):
        o = self.O[u]
        if o['kind'] == 'processModel':
            f = o.get('parent')
            return self.O[f]['name'] if f in self.O else ''
        chain, p, guard = [], o.get('parent'), 0
        while p in self.O and guard < 10:
            chain.append(self.O[p]['name'])
            p = self.O[p].get('parent')
            guard += 1
        return ' / '.join(reversed(chain))

    def inputs(self, u):
        o = self.O[u]
        if o['kind'] == 'processModel':
            return [dict(name=pv['name'], type=pv['type'].replace('n1:', '').replace('xsd:', '').replace('a:', '')) for pv in self.PMS[u]['pvs'] if pv['parameter']]
        return [dict(name=i['name'], type=i['type']) for i in o.get('inputs', [])]

    @staticmethod
    def pm_categories(pm):
        cats = collections.Counter()
        for nd in pm['nodes'].values():
            cats[{'Start Node': 'start', 'End Node': 'end', 'XOR': 'gateway-XOR', 'AND': 'gateway-AND', 'OR': 'gateway-OR', 'User Input Task': 'user-task',
                  'Unattended Multiple Questions': 'script-task', 'Call Integration': 'integration-call'}.get(nd['cls'], 'smart-service')] += 1
        return cats

    def pm_details(self, u):
        pm = self.PMS[u]
        nodes = []
        for gid, nd in sorted(pm['nodes'].items(), key=lambda x: int(x[0])):
            nodes.append(dict(id=gid, name=nd['name'], cls=nd['cls'], lane=pm['lanes'][nd['lane']] if nd['lane'] < len(pm['lanes']) else nd['lane'],
                              assignees=[a['text'] for a in nd['assignees']] if nd['assignees'] else [], taskForm=nd['form']['name'] if nd['form'] else None,
                              outputs=nd['outputs'], expressions=[dict(param=e['param'], expr=e['expr']) for e in nd['exprs'] if e['expr']],
                              flows=[dict(to=f['to'], label=f['label']) for f in nd['flows']], timers=[t['xml'][:300] for t in nd['timers']]))
        return dict(lanes=pm['lanes'], nodeCategories=dict(self.pm_categories(pm)), nodeCount=len(pm['nodes']), nodes=nodes, processVariables=pm['pvs'],
                    parameters=[pv['name'] for pv in pm['pvs'] if pv['parameter']], startForm=pm['startForm']['name'] if pm['startForm'] else None,
                    alertRecipientsExpr=pm['alertRecipientsExpr'], cleanup=dict(action=pm['cleanup'], archiveDelay=pm['archiveDelayDays'], deleteDelay=pm['deleteDelayDays']),
                    timeZone=pm['timeZone'], processNameExpr=pm['processNameExpr'])

    def details(self, u, edges, id2name, id_of):
        o, P = self.O[u], self.P
        k = o['kind']
        d = {'appianObjectType': k}
        if k == 'rule':
            fc = P['functionByObj'].get(u, {})
            d['systemFunctionsUsed'] = {x: c for x, c in sorted(fc.items(), key=lambda y: -y[1])[:12]}
            outs = sorted({e['to'] for e in edges if e['from'] == id_of[u] and e['kind'] != 'uses-type'})
            d['calls/uses'] = [id2name[x] for x in outs]
        elif k == 'constant':
            d['constantType'] = o.get('const_type')
            resolved = []
            for v in (o.get('const_values') or []):
                vv = v.split('@')[0]
                if v in self.uid2name:
                    resolved.append('%s (%s)' % (self.uid2name[v], v))
                elif vv in self.ENT:
                    resolved.append('entity %s' % self.ENT[vv]['name'])
                else:
                    resolved.append(v)
            m = re.search(r'id="([0-9a-f-]{36})@', o.get('const_value_xml') or '')
            if m and m.group(1) in self.ENT:
                resolved = ['entity %s' % self.ENT[m.group(1)]['name']]
            m = re.search(r'id="([0-9a-f-]{36})"', o.get('const_value_xml') or '')
            if not resolved and m and m.group(1) in self.uid2name:
                resolved = ['%s (%s)' % (self.uid2name[m.group(1)], m.group(1))]
            d['value'] = mask_secrets('; '.join(resolved), o.get('name')) if resolved else None
            d['isEnvironmentSpecificFlag'] = o.get('env_specific')
        elif k == 'datatype':
            d['table'] = o['extra']['table']
            d['fields'] = o['extra']['fields']
        elif k == 'processModel':
            d.update(self.pm_details(u))
        elif k == 'recordType':
            d.update({kk: vv for kk, vv in o['extra'].items() if kk != 'fields'})
            d['fields'] = [dict(name=f['name'], column=f['column'], sqlType=f['sqlType']) for f in o['extra']['fields']]
        elif k == 'site':
            d['pages'] = o['extra']['pages']
        elif k == 'dataStore':
            d['entities'] = [dict(name=e['name'], cdt=e['type'].split('}')[-1]) for e in o['extra']['entities']]
            d['dataSourceKey'] = o['extra']['dataSourceKey']
            d['autoUpdateSchema'] = o['extra']['autoUpdateSchema']
        elif k == 'group':
            d['memberPolicy'] = o['extra']['memberPolicy']
            d['viewingPolicy'] = o['extra']['viewingPolicy']
            d['memberGroups'] = [P['groups'].get(g, g) for g in o['extra']['memberGroups']]
            d['parentGroup'] = P['groups'].get(o.get('parent'), None)
        elif k == 'connectedSystem':
            d['integrationType'] = o['extra']['integrationType']
            d['authType'] = o['extra']['authType']
        elif k == 'outboundIntegration':
            d['integrationType'] = o['integrationType']
            d['connectedSystem'] = self.uid2name.get(o['connectedSystemUuid'])
            d['isWrite'] = o['isWrite']
            http, ex = o.get('http') or {}, o.get('extra') or {}
            props = ex.get('properties') or {}
            for key, val in (('httpMethod', http.get('method') or ex.get('httpMethod')), ('path', http.get('path') or ex.get('relativePath')),
                             ('timeout', http.get('timeout') or props.get('requestTimeout'))):
                if val not in (None, ''):
                    d[key] = str(val)
            if 'errorHandling' in props:                                  # MCP: null is evidence of "no error handling" (observed), a value is only noted
                d['errorHandling'] = 'none configured' if props['errorHandling'] in (None, '', {}, []) else 'configured (see source)'
        elif k == 'application':
            d.update(o['extra'])
        elif k in ('webApi', 'portal', 'aiSkill', 'dbTable'):
            d.update({kk: vv for kk, vv in (o.get('extra') or {}).items() if kk not in ('origin', 'appianVersion', 'mcpCall', 'versionId')})
        return d

    # ---------------------------------------------------------------- edges
    def edges(self, id_of):
        """id_of: uuid -> OBJ id.  Returns an EdgeList (parsed references with kinds, then type-usage edges)."""
        P, O, PMS, ENT = self.P, self.O, self.PMS, self.ENT
        el = EdgeList()
        data_stores = [u for u, o in O.items() if o['kind'] == 'dataStore']

        def const_kind(u):
            return O[u].get('const_type')
        for e in P['edges']:
            s, t = e['src'], e['tgt']
            if s not in O:
                continue
            so, sid = O[s], id_of[s]
            if t in ENT:
                if data_stores:
                    el.add(sid, id_of[data_stores[0]], 'other', 'entity: %s' % ENT[t]['name'])
                continue
            if t not in O:
                continue
            to, tid, loc = O[t], id_of[t], e['context']
            sk, tk = so['kind'], to['kind']
            kind = 'other'
            if sk == 'processModel':
                nid = e.get('node')
                cls = PMS[s]['nodes'][nid]['cls'] if nid not in (None, 'process-level', 'security') and nid in PMS[s]['nodes'] else ''
                if tk == 'group':
                    kind = 'security-group' if 'role' in loc else 'assigned-to-group'
                elif tk == 'constant':
                    ct = const_kind(t)
                    if 'alert' in loc:
                        kind = 'alert-group'
                    elif ct == 'DataStoreEntity':
                        kind = {'Write to Data Store Entity': 'writes-entity', 'Delete from Data Store Entities': 'deletes-entity'}.get(cls, 'queries-entity')
                    elif ct in ('CollaborationFolder', 'CollaborationDocument'):
                        kind = 'uses-document'
                    else:
                        kind = 'uses-constant'
                elif tk == 'rule':
                    kind = 'start-form' if loc == 'start form' else ('task-form' if 'task form' in loc else 'calls-rule')
                elif tk == 'outboundIntegration':
                    kind = 'calls-integration'
                elif tk == 'processModel':
                    kind = 'subprocess'
            elif sk == 'rule':
                if tk == 'constant':
                    ct = const_kind(t)
                    if ct in ('Group', 'Group?list'):
                        kind = 'security-group'
                    elif ct == 'DataStoreEntity':
                        kind = 'queries-entity'
                    elif ct == 'ProcessModel':
                        kind = 'starts-process'
                    elif ct in ('CollaborationDocument', 'CollaborationFolder'):
                        kind = 'uses-document'
                    else:
                        kind = 'uses-constant'
                elif tk == 'rule':
                    kind = 'calls-rule'
                elif tk == 'processModel':
                    kind = 'starts-process'
                elif tk == 'document':
                    kind = 'uses-document'
            elif sk == 'site':
                kind = 'site-page' if tk in ('rule', 'recordType') else ('security-group' if 'visibility' in loc and tk == 'constant' else 'uses-document')
            elif sk == 'outboundIntegration':
                kind = 'uses-connected-system' if tk == 'connectedSystem' else 'uses-constant'
            nid_ = e.get('node')
            node_name = PMS[s]['nodes'][nid_]['name'] if sk == 'processModel' and nid_ not in (None, 'process-level', 'security') and nid_ in PMS[s]['nodes'] else None
            ref = 'line %s' % e['line'] if e.get('line') else C.loc_ref(loc, node_name)
            el.add(sid, tid, e.get('kind') or kind, ref, e.get('occurrences') or 1)      # MCP-origin edges (inv_mcp_normalize.py) carry an explicit kind; export edges do not
        # type usage: data store entity -> datatype; typed rule inputs / process variables -> datatype
        cdt_by_name = {o['name']: u for u, o in O.items() if o['kind'] == 'datatype'}
        for en in ENT.values():
            if en['type'] in O and data_stores:
                el.add(id_of[data_stores[0]], id_of[en['type']], 'uses-type', 'entity: %s' % en['name'])
        for u, o in O.items():
            if o['kind'] == 'rule':
                for i in o.get('inputs', []):
                    if i['type'] in cdt_by_name:
                        el.add(id_of[u], id_of[cdt_by_name[i['type']]], 'uses-type', 'rule input: %s' % i['name'])
        for u, pm in PMS.items():
            for pv in pm['pvs']:
                tname = pv['type'].split(':')[-1].replace('?list', '')
                if tname in cdt_by_name:
                    el.add(id_of[u], id_of[cdt_by_name[tname]], 'uses-type', 'process variable: %s' % pv['name'])
        return el

    def function_usage(self):
        return [dict(function=f, count=c) for f, c in self.P['functionCounts']]
