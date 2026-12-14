"""Adapter for the MCP-primary input path: turns the raw Appian MCP responses saved on disk into parsed.json (same shape as inv_parse.py).

Usage: python -I inv_mcp_normalize.py <mcp work dir> <out parsed.json> [--app <application uuid>] [--app-code <APP>] [--manifest-out <file>]

<mcp work dir> is the capture folder (see tools/README.md, "Running on an MCP source"):
  manifest.json                  every MCP call: tool, args, output file (relative to this folder), ok/error, bytes
  listApplicationObjects.json    the object list of the application (names, short descriptions, constant values)
  raw/<kind>/<uuid>.json         get*/list* responses exactly as returned (an empty list comes back as a 0-byte file)
  expr/<name>.sail               SAIL bodies written by the MCP server through expressionFilePath
Nothing in this file names an application. The adapter reads only files the manifest lists, never calls anything, and never invents data:
what the MCP cannot supply is set to null and listed in parsed['mcpGaps'] = [{object, field, reason}].

What the adapter does (mapping rules, all deterministic)
  * object kinds are the export kinds the downstream tools already know: interface and expression rule -> 'rule' (extra.mcpType keeps INTERFACE / EXPRESSION_RULE),
    integration -> 'outboundIntegration', constant, connectedSystem, recordType, processModel, folder kinds (rulesFolder, folder, processModelFolder), application.
  * localized maps are collapsed to en_US (fallback: first non-empty text); extra.locales lists the locales that carry text.
  * process-model node cls is the MCP typeName (Start Node, XOR, AND, Complex, Call Integration, User Input Task, ...); extra typeCode keeps the type code (core.4, internal3.integration).
  * edges: SAIL references by name (rule!, cons!, recordType!{uuid}, type!, #"...") are resolved through the names in listApplicationObjects.json;
    uuids in process-model node inputs; node forms (interfaceUuid); record actions, views, relationships, security conditions; getObjectDependents rows.
    Edges carry an explicit `kind` (inv_mech.Mech.edges honours it). Targets outside the captured slice go to unresolvedUuids / edgesOutOfSlice.
  * system functions: a!x and bare functions (counted as fn!x), per object (functionByObj) and in total (functionCounts).
  * provenance on every object: extra.origin = 'mcp', extra.appianVersion (DevMCP plugin version), extra.mcpCall.
  * secrets: constant values of names that look like keys/secrets/passwords/tokens are masked in the output (raw stays in the capture folder).
"""
import sys, os, re, json, collections
sys.dont_write_bytecode = True

UUID = r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}'
ID_RE = re.compile(r'^(?:%s|_[ae]-[0-9a-f]{4}[0-9a-f]-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}_\d+|_[ae]-[0-9a-f-]+_\d+)$' % UUID)
SECRET_NAME = re.compile(r'(API_?KEY|SECRET|PASSWORD|PASSWD|TOKEN|PRIVATE_?KEY|CREDENTIAL)', re.I)
CONST_TYPE = {'FOLDER': 'CollaborationFolder', 'DOCUMENT': 'CollaborationDocument', 'PROCESS_MODEL': 'ProcessModel', 'CONNECTED_SYSTEM': 'ConnectedSystem',
              'GROUP': 'Group', 'INTEGER': 'Integer', 'TEXT': 'String', 'BOOLEAN': 'Boolean', 'DATE': 'Date', 'DECIMAL': 'Decimal', 'DATETIME': 'Datetime'}
FOLDER_KIND = {'RULES_FOLDER': 'rulesFolder', 'KNOWLEDGE_FOLDER': 'folder', 'PROCESS_MODEL_FOLDER': 'processModelFolder'}
FIELD_TYPE = {'INTEGER': 'Integer', 'TEXT': 'Text', 'BOOLEAN': 'Boolean', 'DATETIME': 'Datetime', 'DATE': 'Date', 'DECIMAL': 'Decimal', 'USER': 'User'}
LIST_KEYS = [('interfaces', 'INTERFACE'), ('expressionRules', 'EXPRESSION_RULE'), ('integrations', 'INTEGRATION'), ('constants', 'CONSTANT'), ('recordTypes', 'RECORD_TYPE'),
             ('processModels', 'PROCESS_MODEL'), ('folders', 'FOLDER'), ('documents', 'DOCUMENT'), ('roboticTasks', 'ROBOTIC_TASK'), ('connectedSystems', 'CONNECTED_SYSTEM'),
             ('groups', 'GROUP'), ('sites', 'SITE'), ('webApis', 'WEB_API'), ('portals', 'PORTAL'), ('agents', 'AGENT'), ('aiSkills', 'AI_SKILL'), ('processes', 'PROCESS')]


def loc(v):
    """localized map -> (text, locales carrying text). Plain values pass through."""
    if isinstance(v, dict) and '$same' in v:  # compact form written by inv_mcp_reduce.py
        return v['$same'], sorted(v.get('$locales') or [])
    if isinstance(v, dict):
        have = sorted(k for k, t in v.items() if isinstance(t, str) and t.strip())
        text = v.get('en_US') if isinstance(v.get('en_US'), str) and v.get('en_US').strip() else (v[have[0]] if have else '')
        return text, have
    return ('' if v is None else v), []


def blank(m):
    return re.sub(r'[^\n]', ' ', m.group(0))


def strip_comments(t):
    return re.sub(r'/\*.*?\*/', blank, t, flags=re.S)


def strip_strings(t):
    t = re.sub(r'"(?:[^"]|"")*"', blank, t)
    return re.sub(r"'[^'\n]*'", blank, t)


class Norm:
    def __init__(self, work, app):
        self.W = work
        self.man = self.load('manifest.json')
        self.app = app or self.man.get('app')
        self.O, self.PM, self.edges, self.edge_seen = collections.OrderedDict(), {}, [], {}
        self.unres = collections.defaultdict(list)
        self.out_of_slice = []
        self.gaps, self.funcs, self.fbo = [], collections.Counter(), {}
        self.by_tool = collections.defaultdict(list)
        for c in self.man['calls']:
            self.by_tool[c['tool']].append(c)
        self.version = 'UNKNOWN'
        vi = self.first('getDevMcpVersionInfo')
        if vi:
            self.version = (vi.get('plugin') or {}).get('version') or 'UNKNOWN'
        self.listed = self.load('listApplicationObjects.json') if os.path.exists(os.path.join(work, 'listApplicationObjects.json')) else {}
        self.names, self.listed_by_uuid, self.pm_num = {}, {}, {}
        self.index_listed()

    # ------------------------------------------------------------------ io
    def path(self, rel):
        return os.path.join(self.W, rel.replace('/', os.sep))

    def load(self, rel):
        p = self.path(rel)
        if os.path.getsize(p) == 0:
            return []
        with open(p, encoding='utf-8') as f:
            return json.load(f)

    def calls(self, tool):
        return [c for c in self.by_tool.get(tool, []) if c['ok'] and c.get('file')]

    def first(self, tool):
        cs = self.calls(tool)
        return self.load(cs[0]['file']) if cs else None

    def call_str(self, c):
        a = ', '.join('%s=%s' % (k, v) for k, v in c['args'].items() if k != 'expressionFilePath')
        return '%s(%s)' % (c['tool'], a)

    def gap(self, obj, field, reason):
        self.gaps.append({'object': obj, 'field': field, 'reason': reason})

    # ------------------------------------------------------------------ names from the object list
    def index_listed(self):
        for key, typ in LIST_KEYS:
            for it in (self.listed.get(key) or {}).get('items', []):
                nm = loc(it.get('name'))[0]
                self.listed_by_uuid[it['uuid']] = (typ, nm)
                if typ in ('INTERFACE', 'EXPRESSION_RULE', 'INTEGRATION', 'CONSTANT', 'ROBOTIC_TASK'):
                    self.names.setdefault((typ in ('INTERFACE', 'EXPRESSION_RULE', 'INTEGRATION', 'ROBOTIC_TASK') and 'rule' or 'cons', nm), []).append(it['uuid'])

    def resolve_name(self, space, nm):
        us = self.names.get((space, nm), [])
        return us[0] if len(us) == 1 else None

    # ------------------------------------------------------------------ objects
    def prov(self, c, extra):
        extra.update(origin='mcp', appianVersion=self.version, mcpCall=self.call_str(c))
        return extra

    def add_obj(self, kind, uuid, name, desc, parent, file, c, extra=None, **more):
        o = dict(kind=kind, name=name, uuid=uuid, description=desc or '', parent=parent, file=file, roles=[], extra=self.prov(c, dict(extra or {})))
        o.update(more)
        self.O[uuid] = o
        self.gap(name, 'roles', 'MCP gives no usable security for this object: getObjectSecurity returned empty role lists even for objects with known security rules, '
                 'group names are not readable (HTTP 403), process models answer HTTP 500; roles left empty, do not read them as "no restrictions"')
        return o

    def build(self):
        app_uuid = self.app
        ac = next((c for c in self.calls('getApplication') if c['args'].get('appUuid') == app_uuid), None)
        a = self.load(ac['file'])
        self.defaults = a.get('defaultObjects') or {}
        self.add_obj('application', a['uuid'], loc(a['name'])[0], loc(a.get('description'))[0], None, ac['file'], ac,
                     dict(prefix=a.get('prefix'), urlIdentifier=a.get('urlIdentifier'), defaultObjects=self.defaults, published=None))
        self.gap(a['name'], 'details.published', 'getApplication does not report the published flag')
        for c in self.calls('getFolder'):
            f = self.load(c['file'])
            self.add_obj(FOLDER_KIND.get(f.get('folderType'), 'folder'), f['uuid'], f['name'], f.get('description'), f.get('parentFolderUuid'), c['file'], c,
                         dict(folderType=f.get('folderType'), createdAt=f.get('createdAt'), modifiedAt=f.get('modifiedAt')))
        have = {o['uuid'] for o in self.O.values()}
        pmf = self.defaults.get('processModelFolderUuid')
        if pmf and pmf not in have:
            it = next((i for i in (self.listed.get('folders') or {}).get('items', []) if i['uuid'] == pmf), None)
            fc = next((c for c in self.calls('listFolderContents') if c['args'].get('uuid') == pmf), None)
            if it:
                self.add_obj(FOLDER_KIND.get(it.get('folderType'), 'folder'), pmf, it['name'], it.get('description'), None, 'listApplicationObjects.json', fc or self.man['calls'][0],
                             dict(folderType=it.get('folderType'), fromList=True))
                self.gap(it['name'], 'extra.contents', 'listFolderContents on a process model folder returns neither process models nor sub-folders')
        for c in self.calls('getInterface'):
            self.add_rule(c, 'INTERFACE')
        for c in self.calls('getExpressionRule'):
            self.add_rule(c, 'EXPRESSION_RULE')
        for c in self.calls('getConstant'):
            self.add_constant(c)
        for c in self.calls('getIntegration'):
            self.add_integration(c)
        self.add_connected_system_stubs()
        for c in self.calls('getRecordType'):
            self.add_record_type(c)
        self.add_process_models()
        self.add_catalog_types()
        self.apply_security()
        self.derive_edges()

    # ------------------------------------------------------------------ V3 additions
    # Whitelist of what may be copied from getAiSkill / getPortal / getWebApi into the inventory (decision Q9 and the prompt rule: presence and purpose
    # only). Keys are compared case-insensitively without '_' and '-'. Everything else is dropped and named in a gap note, never copied.
    KEEP_KEYS = {
        'aiSkill': {'type', 'aiskilltype', 'skilltype', 'kind', 'published', 'status', 'operationmode', 'modelname', 'model', 'provider'},
        'portal': {'published', 'urlstub', 'displayname', 'status'},
        'webApi': {'httpmethod', 'methods', 'method', 'alias', 'urlalias', 'path', 'relativepath', 'requesttimeout', 'usage', 'status'}}
    KEEP_COUNTS = {'aiSkill': {'models': 'modelCount'}, 'portal': {'navigation': 'navigationItemCount', 'pages': 'pageCount'}, 'webApi': {'parameters': 'parameterCount'}}

    @staticmethod
    def _k(key):
        return re.sub(r'[_\-]', '', str(key)).lower()

    @staticmethod
    def whitelist(kind, r):
        """-> (kept, dropped keys). kept holds only whitelisted scalar fields, counts of list-valued fields and, for AI skills, the model name and
        operation mode of each model; prompts, expressions, content and every unknown key are dropped."""
        keep, counts = Norm.KEEP_KEYS.get(kind, set()), Norm.KEEP_COUNTS.get(kind, {})
        out, dropped = {}, []
        for key, v in (r or {}).items():
            nk = Norm._k(key)
            if key in ('uuid', 'name', 'description', 'versionId'):
                continue
            if nk in keep and isinstance(v, (str, int, float, bool)) or (nk in keep and isinstance(v, list) and all(isinstance(x, str) for x in v)):
                out[key] = v
            elif nk in counts and isinstance(v, list):
                out[counts[nk]] = len(v)
                if kind == 'aiSkill' and nk == 'models':
                    out['models'] = [{kk: vv for kk, vv in m.items() if Norm._k(kk) in ('name', 'modelname', 'model', 'operationmode')} for m in v if isinstance(m, dict)]
            else:
                dropped.append(str(key))
        return out, dropped

    @staticmethod
    def scrub(o):
        """legacy blacklist scrub for other callers; the catalog types use whitelist()"""
        if isinstance(o, dict):
            return {k: Norm.scrub(v) for k, v in o.items() if k not in ('prompt', 'promptText', 'systemPrompt', 'expression', 'content')}
        if isinstance(o, list):
            return [Norm.scrub(v) for v in o]
        return o

    def add_catalog_types(self):
        """webApi, portal, aiSkill (getWebApi / getPortal / getAiSkill) and live database tables (listDatabaseTables + listDatabaseTableColumns)."""
        for tool, kind, mt in (('getWebApi', 'webApi', 'WEB_API'), ('getPortal', 'portal', 'PORTAL'), ('getAiSkill', 'aiSkill', 'AI_SKILL')):
            for c in self.calls(tool):
                r = self.load(c['file'])
                if not isinstance(r, dict) or not r.get('uuid'):
                    continue
                ex, dropped = self.whitelist(kind, r)
                ex.update(mcpType=mt, versionId=r.get('versionId'))
                nm = loc(r.get('name'))[0] if r.get('name') is not None else r['uuid']
                if dropped:
                    self.gap(nm, 'extra', 'fields not copied into the inventory (whitelist: purpose, kind, model name, operation mode, counts): ' + ', '.join(sorted(dropped)))
                self.add_obj(kind, r['uuid'], nm, loc(r.get('description'))[0], self.defaults.get('rulesAndConstantsFolderUuid'), c['file'], c, ex)
        cols = {}
        for c in self.calls('listDatabaseTableColumns'):
            r = self.load(c['file'])
            lst = r.get('columns') if isinstance(r, dict) else r
            cols[(c['args'].get('dataSourceName'), c['args'].get('tableName'))] = [
                {'name': x.get('name') or x.get('columnName'), 'sqlType': x.get('sqlType') or x.get('type'), 'nullable': x.get('nullable'),
                 'primaryKey': x.get('primaryKey', x.get('isPrimaryKey'))} for x in (lst or []) if isinstance(x, dict)]
        for c in self.calls('listDatabaseTables'):
            r = self.load(c['file'])
            lst = (r.get('tables') or r.get('items')) if isinstance(r, dict) else r
            ds = c['args'].get('dataSourceName') or ''
            for t in lst or []:
                nm = t if isinstance(t, str) else (t.get('name') or t.get('tableName'))
                if not nm:
                    continue
                schema = c['args'].get('schema') or (t.get('schema') if isinstance(t, dict) else '') or ''
                key = 'dbtable:%s:%s.%s' % (ds, schema, nm)
                if key in self.O:
                    continue
                self.add_obj('dbTable', key, nm, '', None, c['file'], c,
                             dict(mcpType='DB_TABLE', dataSource=ds, schema=schema, tableKind=(t.get('type') if isinstance(t, dict) else None) or 'table',
                                  columns=cols.get((ds, nm), [])))

    def apply_security(self):
        """getObjectSecurity is called for every object (N-022): fill roles from it. The role list holds every valid role, unassigned ones with empty groupUuids."""
        got = set()
        for c in self.calls('getObjectSecurity'):
            u = c['args'].get('uuid')
            if u not in self.O:
                continue
            r = self.load(c['file'])
            lst = r.get('roles') or r.get('roleMap') or r.get('items') if isinstance(r, dict) else r
            roles = []
            for x in lst or []:
                if not isinstance(x, dict):
                    continue
                gs = [g for g in (x.get('groupUuids') or x.get('groups') or []) if isinstance(g, str)]
                us = [g for g in (x.get('userUuids') or x.get('users') or []) if isinstance(g, str)]
                if gs or us:
                    roles.append({'role': x.get('role') or x.get('name') or x.get('roleName'), 'inherit': None, 'groups': gs, 'users': us})
            if roles:
                self.O[u]['roles'] = roles
                got.add(self.O[u]['name'])
        self.gaps = [g for g in self.gaps if not (g.get('field') == 'roles' and g.get('object') in got)]

    def add_rule(self, c, mcpType):
        r = self.load(c['file'])
        nm = r['name']
        e = c.get('expr')
        file = c['file'] + (';' + e if e else '')
        inputs = [dict(name=i['name'], type=i['type'] + ('?list' if i.get('multiple') else '')) for i in r.get('inputs', [])]
        o = self.add_obj('rule', r['uuid'], nm, r.get('description'), self.defaults.get('rulesAndConstantsFolderUuid'), file, c,
                         dict(mcpType=mcpType, versionId=r.get('versionId'), expressionFile=e), inputs=inputs, definition=self.read_text(e))
        self.gap(nm, 'parent', 'get%s gives no folder; parent set to the application rules folder only because it is the default location (parent folder not verified)'
                 % ('Interface' if mcpType == 'INTERFACE' else 'ExpressionRule'))
        self.gap(nm, 'createdAt/modifiedAt/savedBy', 'not in the get response; listObjectVersions needed')
        if mcpType == 'INTERFACE':
            self.gap(nm, 'usedAs', 'getInterface has no "used as"; derived from edges (record views, process forms) by the agent')
        return o

    def read_text(self, rel):
        if not rel or not os.path.exists(self.path(rel)):
            return ''
        with open(self.path(rel), encoding='utf-8', errors='replace') as f:
            return f.read()

    def add_constant(self, c):
        r = self.load(c['file'])
        nm, typ, val = r['name'], r.get('type'), r.get('value')
        vals = val if isinstance(val, list) else ([] if val is None else [val])
        masked = bool(SECRET_NAME.search(nm)) and typ == 'TEXT'
        sv = ['***MASKED***'] if masked else [str(v) for v in vals]
        self.add_obj('constant', r['uuid'], nm, r.get('description'), self.defaults.get('rulesAndConstantsFolderUuid'), c['file'], c,
                     dict(mcpType='CONSTANT', mcpValueType=typ, multiple=r.get('multiple'), valueMasked=masked, versionId=r.get('versionId')),
                     inputs=[], const_type=CONST_TYPE.get(typ, typ), const_value_xml=None, const_values=sv, env_specific=None, _raw_values=[str(v) for v in vals])
        self.gap(nm, 'env_specific', 'isEnvironmentSpecific flag is not in getConstant')
        self.gap(nm, 'parent', 'getConstant gives no folder; default rules folder assumed (not verified)')
        if masked:
            self.gap(nm, 'const_values', 'value masked in parsed.json (name looks like a secret); the raw capture holds it in clear text and must be handled as a secret')

    def add_integration(self, c):
        r = self.load(c['file'])
        p = r.get('properties') or {}
        w = p.get('usage')
        self.add_obj('outboundIntegration', r['uuid'], r['name'], r.get('description'), self.defaults.get('rulesAndConstantsFolderUuid'), c['file'], c,
                     dict(mcpType='INTEGRATION', versionId=r.get('versionId'), httpMethod=p.get('httpMethod'), relativePath=p.get('relativePath'), usage=w,
                          properties={k: v for k, v in p.items() if k in ('chosenEndpoint', 'completions', 'httpMethod', 'relativePath', 'usage', 'queryParameters',
                                                                          'bodyType', 'responseBodyParsing', 'requestTimeout', 'errorHandling')}),
                     inputs=[dict(name=i['name'], type=i['type'] + ('?list' if i.get('multiple') else '')) for i in r.get('inputs', [])], definition='',
                     integrationType=r.get('operationId'), connectedSystemUuid=r.get('connectedSystemUuid'),
                     isWrite=('true' if w == 'MODIFY' else 'false') if w else None)
        if not w:
            self.gap(r['name'], 'isWrite', 'plugin integration: no usage property; read/write not determinable')
        self.gap(r['name'], 'schema', 'getIntegration returns the full property schema (boilerplate) next to the values; the adapter keeps values only')

    def add_connected_system_stubs(self):
        refs = collections.OrderedDict()
        for o in list(self.O.values()):
            if o['kind'] == 'outboundIntegration' and o.get('connectedSystemUuid'):
                refs.setdefault(o['connectedSystemUuid'], []).append(o)
        err = {c['args']['uuid']: c.get('error') for c in self.by_tool.get('getConnectedSystem', []) if not c['ok']}
        for u, ints in refs.items():
            nm = '(connected system %s)' % u
            c0 = next((c for c in self.by_tool.get('getConnectedSystem', []) if c['args'].get('uuid') == u), None)
            o = self.add_obj('connectedSystem', u, nm, '', None, ints[0]['file'], c0 or self.by_tool['getIntegration'][0],
                             dict(mcpType='CONNECTED_SYSTEM', stub=True, integrationType=ints[0].get('integrationType'), authType=None,
                                  referencedBy=[i['name'] for i in ints]))
            why = ('getConnectedSystem failed: ' + err[u]) if u in err else 'getConnectedSystem was not called for this uuid in the pilot; listApplicationObjects lists no connected systems'
            for f in ('name', 'description', 'authType', 'parent', 'details'):
                self.gap(nm, f, why)

    def add_record_type(self, c):
        r = self.load(c['file'])
        u = r['uuid']

        def side(tool):
            cc = next((x for x in self.calls(tool) if x['args'].get('uuid') == u), None)
            return (self.load(cc['file']), cc) if cc else (None, None)
        acts, ca = side('listRecordTypeActions')
        views, cv = side('listRecordTypeViews')
        filt, cf = side('listRecordTypeUserFilters')
        ev, ce = side('getRecordEventsConfig')
        files = [c['file']] + [x['file'] for x in (ca, cv, cf, ce) if x]
        if isinstance(views, dict):
            views = views.get('result', [])
        fields = [dict(uuid=f['uuid'], name=f['fieldName'], column=f.get('sourceFieldName') or None, sqlType=f.get('sourceFieldType') or None,
                       type=FIELD_TYPE.get(f.get('fieldType'), f.get('fieldType')), isRecordId=str(bool(f.get('isPrimaryKey'))).lower(),
                       isUnique=bool(f.get('isUnique')), custom=not f.get('sourceFieldName'), displayName=f.get('displayName'), description=f.get('description'))
                  for f in r.get('fields', [])]
        rels = []
        for x in r.get('relationships', []):
            tn = self.listed_by_uuid.get(x['targetRecordTypeUuid'], (None, None))[1]
            rels.append(dict(uuid=x['relationshipUuid'], name=x['relationshipName'], type=x['relationshipType'], target=x['targetRecordTypeUuid'], targetName=tn,
                             sourceField=x['sourceRecordTypeFieldUuid'], targetField=x['targetRecordTypeFieldUuid'], updateBehavior=x['updateBehavior']))
        acts = acts or []
        extra = dict(mcpType='RECORD_TYPE', sourceType=r.get('sourceType'), sourceName=r.get('tableName'), dataSource=r.get('dataSourceName'), sync=None,
                     typeReference=r.get('typeReference'), titleExpr=r.get('titleExpression'), hasRecordEvents=r.get('hasRecordEvents'), versionId=r.get('versionId'),
                     fields=fields, relationships=rels, securityRules=r.get('securityRules'),
                     recordActions=[a for a in acts if a.get('actionType') == 'LIST_ACTION'], relatedActions=[a for a in acts if a.get('actionType') != 'LIST_ACTION'],
                     views=views or [], userFilters=filt or [], events=ev,
                     detailView=(dict(name=views[0].get('nameExpr'), ui=views[0].get('uiExpr')) if views else None))
        o = self.add_obj('recordType', u, r['name'], r.get('description'), None, ';'.join(files), c, extra)
        self.gap(r['name'], 'extra.sync', 'record sync (replica vs direct) is not in getRecordType')
        self.gap(r['name'], 'parent', 'getRecordType gives no folder')
        if r.get('sourceType') == 'WEB_SERVICE':
            self.gap(r['name'], 'extra.sourceName', 'web-service backed: the backing rule/integration is not in getRecordType; found only through getObjectDependents (breadcrumb "Record Data Source")')
        self.gap(r['name'], 'extra.dataSource', 'dataSourceName is an object id that listDataSources does not return (listDataSources shows other names)')
        for f in fields:
            if f['custom']:
                self.gap(r['name'] + '.' + f['name'], 'extra.fields.column', 'custom (computed) record field: no source column; its expression is not exposed by getRecordType')
        if r.get('listColumns') == [] :
            pass

    # ------------------------------------------------------------------ process models
    def add_process_models(self):
        got = {}
        for c in self.calls('getProcessModel'):
            got[c['args']['uuid']] = ('full', c)
        for c in self.calls('listProcessModelNodes'):
            got.setdefault(c['args']['processModelUuid'], ('nodes', c))
        for u, (mode, c) in got.items():
            raw = self.load(c['file'])
            lst = next((i for i in (self.listed.get('processModels') or {}).get('items', []) if i['uuid'] == u), {})
            name, locs = loc(raw.get('name') if mode == 'full' else lst.get('name'))
            desc = loc(raw.get('description') if mode == 'full' else lst.get('description'))[0]
            nodes_raw = raw['nodes']
            lanes = [loc(x.get('label'))[0] for x in raw.get('lanes', [])] if mode == 'full' else []
            pvs = [dict(name=v['name'], type=v['type'] + ('?list' if v.get('multiple') else ''), parameter=bool(v.get('isParameter')), default='')
                   for v in raw.get('processVariables', [])] if mode == 'full' else []
            folder = raw.get('parentFolderUuid') if mode == 'full' else self.defaults.get('processModelFolderUuid')
            num = None
            m = re.search(r'idToOpen=(\d+)', (raw.get('_rest') or {}).get('url', '')) if mode == 'full' else None
            if m:
                num = m.group(1)
                self.pm_num[num] = u
            nodes = collections.OrderedDict()
            for nd in sorted(nodes_raw, key=lambda x: x['id']):
                nodes[str(nd['id'])] = self.node(u, name, nd)
            self.PM[u] = dict(uuid=u, name=name, desc=desc, file=c['file'], folder=folder, processNameExpr=None, alertRecipientsExpr=None, notifyInitiator=None, notifyOwner=None,
                              cleanup=None, archiveDelayDays=None, deleteDelayDays=None, timeZone=None, pvs=pvs, lanes=lanes, nodes=nodes, startForm=None, roles=[])
            extra = dict(mcpType='PROCESS_MODEL', creator=raw.get('creator') if mode == 'full' else None, versionId=raw.get('versionId') if mode == 'full' else None,
                         numericId=num, detail=mode, locales=locs, designUrl=(raw.get('_rest') or {}).get('url'))
            self.add_obj('processModel', u, name, desc, folder, c['file'], c, extra, roles=[])
            if mode == 'nodes':
                self.O[u]['extra']['fallback'] = 'getProcessModel failed (%s); listProcessModelNodes used' % next(
                    (x['error'] for x in self.by_tool['getProcessModel'] if not x['ok'] and x['args'].get('uuid') == u), 'error')
                for f in ('lanes', 'processVariables', 'parameters', 'description (list value used)', 'lane names'):
                    self.gap(name, 'pm.' + f, 'getProcessModel failed for this model; listProcessModelNodes returns nodes only (no lanes, variables, parameters)')
            for f in ('processNameExpr', 'alertRecipientsExpr', 'notifyInitiator', 'notifyOwner', 'cleanup/archive/delete delay', 'timeZone', 'startForm', 'start-node timers'):
                self.gap(name, 'pm.' + f, 'not in getProcessModel / listProcessModelNodes responses')

    def node(self, pu, pname, nd):
        nm, locs = loc(nd.get('name'))
        d = nd.get('data') or {}
        exprs, outs = [], []
        refs = []
        for i in d.get('inputs', []) + d.get('customInputs', []):
            pre = 'custom:' if i in d.get('customInputs', []) else ''
            ex = i.get('expression') or ''
            val = i.get('value')
            exprs.append(dict(param=pre + i['name'], expr=ex, value=('' if val in (None, [], '') else (val if isinstance(val, str) else json.dumps(val))), ref=''))
            if isinstance(val, str) and ID_RE.match(val):
                refs.append((i['name'], val))
        for o in d.get('customOutputs', []):
            exprs.append(dict(param='output', expr=o.get('expression') or '', value='', ref=''))
            outs.append('%s:%s' % (o.get('saveInto') or '', o.get('expression') or ''))
        dec = nd.get('decision')
        if dec:
            for cnd in dec.get('conditions', []):
                exprs.append(dict(param='expression', expr=cnd.get('expression') or '', value='', ref=''))
                exprs.append(dict(param='node', expr='', value=str(cnd.get('targetNodeId')), ref=''))
            exprs.append(dict(param='defaultNode', expr='', value=str(dec.get('defaultPath')), ref=''))
        asg = nd.get('assignment') or {}
        assignees = [dict(text=asg['assignTo'])] if asg.get('assignTo') else []
        form = None
        fm = nd.get('forms')
        if fm:
            first = next(iter(fm.values()))
            form = dict(name=None, uuid=first.get('interfaceUuid'), inputs=[[k, v] for k, v in (first.get('inputMap') or {}).items()], locales=sorted(fm))
        flows = [dict(to=str(cn['targetNodeId']), label=cn.get('label') or '', chained=str(bool(cn.get('activityChained'))).lower()) for cn in nd.get('connections', [])]
        return dict(id=str(nd['id']), name=nm, display=nm, cls=nd.get('typeName') or nd.get('type'), typeCode=nd.get('type'), lane=nd.get('lane', 0), exprs=exprs, outputs=outs,
                    flows=flows, assignees=assignees, form=form, timers=[], refs=refs, decision=dec, locales=locs, eventProducers=nd.get('eventProducers'),
                    assignment=asg or None, nodeUuid=nd.get('uuid'))

    # ------------------------------------------------------------------ edges
    def add_edge(self, src, tgt, kind, context, node=None, srcfile=None):
        if src not in self.O:
            return
        if tgt not in self.O:
            self.unres[tgt].append(srcfile or self.O[src]['file'].split(';')[0])
            self.out_of_slice.append(dict(src=src, tgt=tgt, kind=kind, context=context, node=node,
                                          tgtName=self.listed_by_uuid.get(tgt, (None, None))[1], srcName=self.O[src]['name']))
            return
        if src == tgt:
            return
        k = (src, tgt, kind, node)       # one edge per (source, target, kind, node); the first location is kept, later ones are counted
        if k in self.edge_seen:
            e = self.edge_seen[k]
            e['_n'] = e.get('_n', 1) + 1
            return
        e = dict(src=src, tgt=tgt, context=context, node=node, tgtName=self.O[tgt]['name'], srcName=self.O[src]['name'], kind=kind)
        self.edge_seen[k] = e
        self.edges.append(e)

    def kind_for(self, tgt_uuid, cls=None):
        t = self.O.get(tgt_uuid)
        listed = self.listed_by_uuid.get(tgt_uuid, (None, None))[0]
        k = t['kind'] if t else {'INTERFACE': 'rule', 'EXPRESSION_RULE': 'rule', 'INTEGRATION': 'outboundIntegration', 'CONSTANT': 'constant', 'RECORD_TYPE': 'recordType',
                                 'PROCESS_MODEL': 'processModel', 'DOCUMENT': 'document', 'FOLDER': 'folder'}.get(listed, 'other')
        if k == 'rule':
            return 'calls-rule'
        if k == 'outboundIntegration':
            return 'calls-integration'
        if k == 'connectedSystem':
            return 'uses-connected-system'
        if k == 'processModel':
            return 'starts-process'
        if k == 'recordType':
            return {'Write Records and Related Records': 'writes-entity', 'Delete Records and Related Records': 'deletes-entity'}.get(cls, 'queries-entity')
        if k == 'document':
            return 'uses-document'
        if k == 'constant':
            ct = (t or {}).get('const_type')
            return {'CollaborationFolder': 'uses-document', 'CollaborationDocument': 'uses-document', 'ProcessModel': 'starts-process', 'Group': 'security-group',
                    'ConnectedSystem': 'uses-connected-system'}.get(ct, 'uses-constant')
        return 'other'

    def scan_sail(self, src, text, ctx, node=None, cls=None, count_functions=True):
        if not text or src not in self.O:
            return
        t = strip_comments(text)
        line = lambda pos: t.count('\n', 0, pos) + 1
        for m in re.finditer(r'(?<![\w])rule!([A-Za-z_]\w*)', t):
            u = self.resolve_name('rule', m.group(1))
            if u:
                self.add_edge(src, u, self.kind_for(u, cls), '%s line %d: rule!%s' % (ctx, line(m.start()), m.group(1)), node)
            else:
                self.unres['name:rule!' + m.group(1)].append(self.O[src]['file'].split(';')[0])
        for m in re.finditer(r'(?<![\w])cons!([A-Za-z_]\w*)', t):
            u = self.resolve_name('cons', m.group(1))
            if u:
                self.add_edge(src, u, self.kind_for(u, cls), '%s line %d: cons!%s' % (ctx, line(m.start()), m.group(1)), node)
            else:
                self.unres['name:cons!' + m.group(1)].append(self.O[src]['file'].split(';')[0])
        for m in re.finditer(r'recordType!\{(%s)\}' % UUID, t):
            self.add_edge(src, m.group(1), self.kind_for(m.group(1), cls), '%s line %d: recordType!{%s}' % (ctx, line(m.start()), m.group(1)[:8]), node)
        for m in re.finditer(r'(?<![\w])type!([A-Za-z_]\w*)', t):
            self.unres['name:type!' + m.group(1)].append(self.O[src]['file'].split(';')[0])
        for m in re.finditer(r'#"([^"]+)"', t):
            if ID_RE.match(m.group(1)):
                self.add_edge(src, m.group(1), self.kind_for(m.group(1), cls), '%s line %d: #"%s"' % (ctx, line(m.start()), m.group(1)), node)
        if count_functions:
            code = strip_strings(t)
            cnt = collections.Counter()
            for m in re.finditer(r'(?<![\w!.])((?:a!|fn!)?[A-Za-z_]\w*)\s*\(', code):
                f = m.group(1)
                if f.startswith('a!') or f.startswith('fn!'):
                    cnt[f] += 1
                elif '!' not in f:
                    cnt['fn!' + f] += 1
            for f, n in cnt.items():
                self.fbo.setdefault(src, collections.Counter())[f] += n
                self.funcs[f] += n

    def derive_edges(self):
        for u, o in list(self.O.items()):
            k = o['kind']
            if k == 'rule':
                self.scan_sail(u, o.get('definition'), 'SAIL')
            elif k == 'outboundIntegration':
                if o.get('connectedSystemUuid'):
                    self.add_edge(u, o['connectedSystemUuid'], 'uses-connected-system', 'connected system')
                body = (o['extra'].get('properties') or {}).get('completions')
                if isinstance(body, str):
                    self.scan_sail(u, body, 'request body')
            elif k == 'constant':
                for v in o['_raw_values']:
                    if ID_RE.match(v):
                        self.add_edge(u, v, 'other', 'constant value')
                    elif o['extra'].get('mcpValueType') == 'PROCESS_MODEL' and v in self.pm_num:
                        self.add_edge(u, self.pm_num[v], 'other', 'constant value (process model numeric id %s)' % v)
                        o['const_values'] = [self.pm_num[v] if x == v else x for x in o['const_values']]
                    elif o['extra'].get('mcpValueType') in ('PROCESS_MODEL', 'CONNECTED_SYSTEM'):
                        self.unres['numeric-id:%s:%s' % (o['extra']['mcpValueType'], v)].append(o['file'])
            elif k == 'recordType':
                x = o['extra']
                for r in x['relationships']:
                    self.add_edge(u, r['target'], 'other', 'relationship %s (%s)' % (r['name'], r['type']))
                for a in x['recordActions'] + x['relatedActions']:
                    if a.get('processModelUuid'):
                        self.add_edge(u, a['processModelUuid'], 'record-action', 'record action "%s" (%s)' % (a['key'], a['actionType']))
                    self.scan_sail(u, a.get('contextExpr'), 'record action "%s" context' % a['key'], count_functions=False)
                    self.scan_conditions(u, a.get('securityRule'), 'record action "%s" security' % a['key'])
                for v in x['views']:
                    self.scan_sail(u, v.get('uiExpr'), 'record view "%s"' % v['urlStub'], count_functions=False)
                for fl in x['userFilters']:
                    self.scan_sail(u, fl.get('expression'), 'user filter "%s"' % fl['name'], count_functions=False)
                for s in x.get('securityRules') or []:
                    self.scan_conditions(u, s, 'record-level security')
        for u, pm in self.PM.items():
            o = self.O[u]
            for gid, nd in pm['nodes'].items():
                where = 'node %s "%s" (%s)' % (gid, nd['name'], nd['cls'])
                for e in nd['exprs']:
                    self.scan_sail(u, e['expr'], where, gid, nd['cls'], count_functions=True)
                    self.scan_sail(u, e['value'] if e['param'] == 'RecordType' else '', where, gid, nd['cls'], count_functions=False)
                for pn, ref in nd['refs']:
                    self.add_edge(u, ref, self.kind_for(ref, nd['cls']), '%s input %s' % (where, pn), gid)
                if nd['form'] and nd['form']['uuid']:
                    fu = nd['form']['uuid']
                    nd['form']['name'] = (self.O.get(fu) or {}).get('name') or self.listed_by_uuid.get(fu, (None, None))[1]
                    self.add_edge(u, fu, 'task-form', '%s task form' % where, gid)
                self.scan_sail(u, nd['assignees'][0]['text'] if nd['assignees'] else '', where + ' assignment', gid, count_functions=False)
        # reverse references (getObjectDependents)
        for c in self.calls('getObjectDependents'):
            d = self.load(c['file'])
            tgt = d['uuid']
            seen = set()
            for row in d.get('dependents', []):
                key = (row['uuid'], row['type'], row['breadcrumb'].split(' > ')[0])
                if key in seen:
                    continue
                seen.add(key)
                if row['type'] == 'APPLICATION':
                    if row['uuid'] != self.app:
                        self.out_of_slice.append(dict(src=row['uuid'], tgt=tgt, kind='other-application', context='object is also content of another application', node=None, tgtName=None, srcName=None))
                    continue
                if row['uuid'] in self.O and tgt in self.O:
                    if not any(e['src'] == row['uuid'] and e['tgt'] == tgt for e in self.edges):
                        self.add_edge(row['uuid'], tgt, self.kind_for(tgt), 'getObjectDependents: ' + row['breadcrumb'][:100])
                elif row['uuid'] not in self.O:
                    self.out_of_slice.append(dict(src=row['uuid'], tgt=tgt, kind='dependent-outside-slice', context=row['type'] + ': ' + row['breadcrumb'][:100], node=None, tgtName=None, srcName=None))

    def scan_conditions(self, src, rule, ctx):
        for cnd in (rule or {}).get('conditions', []) or []:
            if cnd.get('valueType') == 'CONSTANT' and cnd.get('value'):
                self.add_edge(src, cnd['value'], 'uses-constant', ctx + ' condition')

    # ------------------------------------------------------------------ output
    def result(self):
        order = {'application': 0, 'processModelFolder': 1, 'rulesFolder': 1, 'folder': 1, 'connectedSystem': 2, 'outboundIntegration': 3, 'constant': 4, 'rule': 5, 'recordType': 6, 'processModel': 7}
        objs = collections.OrderedDict(sorted(self.O.items(), key=lambda kv: (order.get(kv[1]['kind'], 9), kv[1]['name'].lower())))
        for o in objs.values():
            o.pop('_raw_values', None)
        pms = collections.OrderedDict((u, self.PM[u]) for u in objs if u in self.PM)
        for e in self.edges:
            e['occurrences'] = e.pop('_n', 1)       # V3: counted, not appended to the context text
        stats = collections.OrderedDict()
        for c in self.man['calls']:
            s = stats.setdefault(c['tool'], dict(calls=0, errors=0, bytes=0, exprBytes=0))
            s['calls'] += 1
            s['errors'] += 0 if c['ok'] else 1
            s['bytes'] += (c.get('bytes') or 0) if c['ok'] else 0
            s['exprBytes'] += c.get('exprBytes') or 0
        fl = sorted(self.funcs.items(), key=lambda x: (-x[1], x[0]))
        groups_seen = set()
        for o in objs.values():
            for r in (o['extra'].get('securityRules') or []):
                groups_seen.update(r.get('groupUuids') or [])
        return collections.OrderedDict([
            ('objects', objs), ('entities', {}), ('groups', {}), ('processModels', pms),
            ('edges', self.edges), ('secEdges', []), ('associated', {'group': sorted(groups_seen), 'dataSource': sorted({o['extra'].get('dataSource') for o in objs.values() if o['extra'].get('dataSource')})}),
            ('functionCounts', [list(x) for x in fl]), ('functionByObj', {u: dict(c) for u, c in self.fbo.items()}),
            ('unresolvedUuids', {k: sorted(set(v)) for k, v in self.unres.items()}), ('entityConstants', {}),
            ('mcpGaps', self.gaps), ('edgesOutOfSlice', self.out_of_slice), ('processModelNumericIds', self.pm_num),
            ('mcpRun', dict(application=self.app, appianVersion=self.version, versionNote='DevMCP plugin version; the platform version is not exposed by an approved tool',
                            calls=len(self.man['calls']), errors=sum(1 for c in self.man['calls'] if not c['ok']), stats=stats)),
        ])


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__)
        return 2
    app = a[a.index('--app') + 1] if '--app' in a else None
    n = Norm(a[0], app)
    n.build()
    res = n.result()
    os.makedirs(os.path.dirname(os.path.abspath(a[1])), exist_ok=True)
    with open(a[1], 'w', encoding='utf-8') as f:
        json.dump(res, f, indent=1, ensure_ascii=False)
    kinds = collections.Counter(o['kind'] for o in res['objects'].values())
    print('normalized %d objects %s, %d process models, %d edges, %d edges out of slice, %d unresolved, %d gaps -> %s' % (
        len(res['objects']), dict(kinds), len(res['processModels']), len(res['edges']), len(res['edgesOutOfSlice']), len(res['unresolvedUuids']), len(res['mcpGaps']), a[1]))
    # ---------------- source manifest (contract docs/V3-CONTRACT.md section 2.5): keyed by uuid, paths relative to roots.mcp
    import hashlib, datetime
    manifest_dir = os.path.dirname(os.path.abspath(a[1]))
    app_code = a[a.index('--app-code') + 1] if '--app-code' in a else ''
    manifest = {'schemaVersion': '1.0', 'application': app_code, 'appCode': app_code, 'source': 'mcp',
                'generatedAt': datetime.datetime.now().replace(microsecond=0).isoformat(),
                'roots': {'mcp': os.path.relpath(os.path.abspath(n.W), manifest_dir).replace(os.sep, '/')}, 'objects': {}, 'outOfPackage': []}
    calls_by_uuid = collections.defaultdict(list)
    for c in n.man['calls']:
        for v in (c.get('args') or {}).values():
            if isinstance(v, str):
                calls_by_uuid[v].append(c)
    for u, o in res['objects'].items():
        files = []
        for rel in str(o.get('file') or '').split(';'):
            rel = rel.strip()
            fp = os.path.join(n.W, rel.replace('/', os.sep))
            if rel and os.path.isfile(fp):
                files.append({'path': rel, 'kind': 'sail' if rel.endswith('.sail') else 'mcp-raw', 'sha256': hashlib.sha256(open(fp, 'rb').read()).hexdigest()})
        manifest['objects'][u] = {
            'id': '', 'name': o['name'], 'type': o['kind'], 'origin': 'mcp', 'appianVersion': res.get('mcpRun', {}).get('appianVersion', 'UNKNOWN'),
            'versionId': (o.get('extra') or {}).get('versionId') or '', 'files': files,
            'mcpCalls': [{'tool': c['tool'], 'args': c.get('args') or {}, 'file': c.get('file') or ''} for c in calls_by_uuid.get(u, []) if c.get('ok')]}
    manifest_path = a[a.index('--manifest-out') + 1] if '--manifest-out' in a else os.path.join(manifest_dir, 'sourceManifest.json')
    tmp_ = manifest_path + '.tmp'
    with open(tmp_, 'w', encoding='utf-8') as f_:
        json.dump(manifest, f_, indent=1, default=str)
        f_.flush()
    os.replace(tmp_, manifest_path)
    print('sourceManifest written: %d objects' % len(manifest['objects']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
