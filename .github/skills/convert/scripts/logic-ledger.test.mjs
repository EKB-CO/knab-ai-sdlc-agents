import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'

import { checkLedger, extract, main, measure, refresh, summary, update } from './logic-ledger.mjs'

function repo(files) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'ledger-'))
  add(root, files)
  return root
}

function add(root, files) {
  for (const [rel, text] of Object.entries(files)) {
    const file = path.join(root, rel)
    fs.mkdirSync(path.dirname(file), { recursive: true })
    fs.writeFileSync(file, typeof text === 'string' ? text : JSON.stringify(text))
  }
}

const ids = (root, kind, type, scope) => extract(root, { kind, scope }).items.filter((i) => i.type === type).map((i) => i.id).sort()

// --- Node ---

const NODE = {
  'package.json': { dependencies: { express: '5' } },
  'src/app.js': `import express from 'express';
import items from './routes/items.js';
import { notFound } from './errors.js';
// app.use('/old', items);
export function createApp(db) {
  const app = express();
  app.use('/api/items', items(db));
  app.get('/health', (req, res) => res.json({ ok: true }));
  app.use((req, res, next) => next(notFound('Route not found')));
  return app;
}
setInterval(() => expireItems(), 60_000);
`,
  'src/routes/items.js': `import { Router } from 'express';
import { createItem, expireItems } from '../services/items.js';
export default function itemsRouter(db) {
  const r = Router();
  r.get('/', async (req, res) => res.json(await db.many('select 1')));
  r.post('/', async (req, res) => res.status(201).json(await createItem(db, req.body)));
  r.route('/:id').get((req, res) => res.json({})).delete((req, res) => res.end());
  return r;
}
`,
  'src/services/items.js': `import { badRequest, conflict } from '../errors.js';
const MESSAGES = { items_name_key: 'Item already exists' };
export const total = (a, b) => a * b;
export async function createItem(db, { name, quantity }) {
  if (!name) throw badRequest('name is required');
  if (quantity > 10) throw conflict(\`Too many of \${name}, at most \${10}\`);
  console.log('not a message');
}
export async function expireItems() {}
`,
  'src/errors.js': `export class HttpError extends Error { constructor(status, message) { super(message); this.status = status; } }
export const badRequest = (m) => new HttpError(400, m);
export const notFound = (m = 'Not found') => new HttpError(404, m);
export const conflict = (m) => new HttpError(409, m);
`,
  'src/schema.sql': 'create table if not exists items (id bigint);\nCREATE TABLE "orders" (id bigint);\n',
  'test/items.test.js': "test('x', () => { app.get('/only-in-test', () => {}) })",
  'node_modules/x/index.js': "app.get('/library', () => {})",
}

test('Node: finds routes with their mount prefix, also chained ones, and ignores comments, tests and libraries', () => {
  assert.deepEqual(ids(repo(NODE), 'node-spring', 'endpoint'), [
    'endpoint:DELETE /api/items/{}',
    'endpoint:GET /api/items',
    'endpoint:GET /api/items/{}',
    'endpoint:GET /health',
    'endpoint:POST /api/items',
  ])
})

test('Node: finds functions, messages, tables and timers', () => {
  const root = repo(NODE)
  assert.deepEqual(ids(root, 'node-spring', 'function'), [
    'function:src/app.js#createApp',
    'function:src/errors.js#HttpError.constructor',
    'function:src/errors.js#badRequest',
    'function:src/errors.js#conflict',
    'function:src/errors.js#notFound',
    'function:src/routes/items.js#itemsRouter',
    'function:src/services/items.js#createItem',
    'function:src/services/items.js#expireItems',
    'function:src/services/items.js#total',
  ])
  const messages = extract(root, { kind: 'node-spring' }).items.filter((i) => i.type === 'message').map((i) => i.name).sort()
  assert.deepEqual(messages, ['Item already exists', 'Not found', 'Route not found', 'Too many of {}, at most {}', 'name is required'])
  assert.deepEqual(ids(root, 'node-spring', 'table'), ['table:items', 'table:orders'])
  assert.equal(ids(root, 'node-spring', 'job').length, 1)
})

test('Node: nested routers, CommonJS, Fastify prefixes and Nest controllers', () => {
  const root = repo({
    'server.js': `const express = require('express')
const api = express.Router()
api.use('/v1', require('./v1'))
const app = express()
app.use('/api', api)
`,
    'v1.js': `const router = require('express').Router()
router.put("/things/:id", save)
function save(req, res) {}
module.exports = router
`,
    'fast.js': "fastify.register(require('./plugin'), { prefix: '/fast' })\nconst fastify = require('fastify')()\n",
    'plugin.js': "module.exports = async function (fastify) { fastify.get('/ping', async () => 'pong'); fastify.route({ method: 'POST', url: '/pong', handler }) }\n",
    'cats.controller.ts': "@Controller('cats')\nexport class CatsController {\n  @Get(':id')\n  findOne(@Param('id') id: string): string { return id }\n  @Post()\n  create(@Body() dto: Dto) {}\n}\n",
  })
  assert.deepEqual(ids(root, 'node-spring', 'endpoint'), [
    'endpoint:GET /cats/{}',
    'endpoint:GET /fast/ping',
    'endpoint:POST /cats',
    'endpoint:POST /fast/pong',
    'endpoint:PUT /api/v1/things/{}',
  ])
  assert.ok(ids(root, 'node-spring', 'function').includes('function:cats.controller.ts#CatsController.findOne'))
})

test('Node: what cannot be read from the text is reported, not dropped', () => {
  const root = repo({
    'a.js': "const app = express()\nfor (const f of fs.readdirSync('routes')) app.use('/' + f, require('./routes/' + f))\napp.get(PATHS.home, home)\napp.get('port')\n",
    'data.js': 'export default [1, 2, 3]\n',
  })
  const found = extract(root, { kind: 'node-spring' })
  assert.equal(found.unclear.filter((u) => u.file === 'a.js').length, 2)
  assert.deepEqual(found.items.map((i) => i.id), ['file:data.js'])
})

test('a part of an application holds its files and only what they use from others', () => {
  const root = repo(NODE)
  const { items } = extract(root, { kind: 'node-spring', scope: ['src/services/items.js', 'a sentence about it'] })
  const names = items.map((i) => i.id)
  assert.ok(names.includes('function:src/services/items.js#createItem'))
  assert.ok(names.includes('function:src/errors.js#conflict'))
  assert.ok(!names.includes('function:src/errors.js#notFound'))
  assert.ok(!names.some((id) => id.startsWith('endpoint:')))
  assert.throws(() => extract(root, { kind: 'node-spring', scope: ['only words'] }), /scope/)
})

test('a routes file in scope keeps its mount prefix', () => {
  assert.deepEqual(ids(repo(NODE), 'node-spring', 'endpoint', ['src/routes/items.js']).length, 4)
})

// --- .NET ---

test('.NET: Minimal APIs, controllers, methods, messages, sets and hosted services', () => {
  const root = repo({
    'src/Api/Program.cs': 'var app = builder.Build();\nvar api = app.MapGroup("/api");\napi.MapOrders();\napp.MapGet("/health", () => "ok");\napp.Run();\n',
    'src/Api/OrdersEndpoints.cs': `namespace Api;
public static class OrdersEndpoints
{
    public static void MapOrders(this IEndpointRouteBuilder app)
    {
        var r = app.MapGroup("/orders");
        r.MapGet("/{id:long}", async (long id, Db db) => Ok(await Orders.Get(db, id)));
        r.MapPost("/", async (HttpContext ctx) => Created(1)); // "/" }
    }
}
`,
    'src/Api/UsersController.cs': `[ApiController]
[Route("api/[controller]")]
public class UsersController : ControllerBase
{
    public UsersController(IUsers users) { }
    [HttpGet("{id}")]
    public async Task<ActionResult<User>> Get(int id) => Ok(await users.Get(id));
    [HttpDelete, Route("{id}/token")]
    public IActionResult Revoke(int id) { return BadRequest("Token is not active"); }
}
`,
    'src/Api/Orders.cs': `public record Order(long Id);
public static class Orders
{
    // throw new Exception("comment");
    public static long Net(long a, long b) => a - b;
    private static async Task<Order?> Get(Db db, long id)
    {
        if (id < 0) throw Errors.NotFound($"Order {id} not found");
        throw new DomainException(@"Order has expired");
    }
}
public class StoreContext : DbContext { public DbSet<Order> Orders => Set<Order>(); }
public sealed class Expiry : BackgroundService { protected override async Task ExecuteAsync(CancellationToken t) { } }
public class V : AbstractValidator<Order> { public V() { RuleFor(x => x.Id).NotEmpty().WithMessage("Id is required"); } }
`,
    'tests/Api.Tests/OrdersTests.cs': 'public class OrdersTests { [Fact] public void Works() { client.MapGet("/never", 1); } }',
    'src/Api/obj/Generated.cs': 'public class G { public void Generated() { } }',
  })
  assert.deepEqual(ids(root, 'dotnet-spring', 'endpoint'), [
    'endpoint:DELETE /api/Users/{}/token',
    'endpoint:GET /api/Users/{}',
    'endpoint:GET /api/orders/{}',
    'endpoint:GET /health',
    'endpoint:POST /api/orders',
  ])
  assert.deepEqual(ids(root, 'dotnet-spring', 'function'), [
    'function:src/Api/Orders.cs#Expiry.ExecuteAsync',
    'function:src/Api/Orders.cs#Orders.Get',
    'function:src/Api/Orders.cs#Orders.Net',
    'function:src/Api/OrdersEndpoints.cs#OrdersEndpoints.MapOrders',
    'function:src/Api/UsersController.cs#UsersController.Get',
    'function:src/Api/UsersController.cs#UsersController.Revoke',
  ])
  const messages = extract(root, { kind: 'dotnet-spring' }).items.filter((i) => i.type === 'message').map((i) => i.name).sort()
  assert.deepEqual(messages, ['Id is required', 'Order has expired', 'Order {} not found', 'Token is not active'])
  assert.deepEqual(ids(root, 'dotnet-spring', 'table'), ['table:Orders'])
  assert.deepEqual(ids(root, 'dotnet-spring', 'job'), ['job:src/Api/Orders.cs#Expiry'])
})

// --- Appian ---

test('Appian: rules, constants, integrations, web APIs, process steps and data types; interfaces are the other side', () => {
  const root = repo({
    'export/content/r1.xml': '<contentHaul><rule><name>KYC_calculateRisk</name><definition>if(ri!a, 1, 2)</definition><preferredEditor>legacy</preferredEditor></rule></contentHaul>',
    'export/content/i1.xml': '<contentHaul><rule><name>KYC_form</name><preferredEditor>interface</preferredEditor></rule></contentHaul>',
    'export/content/c1.xml': '<contentHaul><constant><name>KYC_LIMIT</name><typedValue/></constant></contentHaul>',
    'export/content/o1.xml': '<contentHaul><outboundIntegration><name>KYC_getRegister</name></outboundIntegration></contentHaul>',
    'export/content/f1.xml': '<contentHaul><rulesFolder><name>Rules</name></rulesFolder></contentHaul>',
    'export/webApi/w1.xml': '<webApiHaul><webApi><name>Create review</name><urlAlias>kyc/reviews</urlAlias><httpMethod>POST</httpMethod></webApi></webApiHaul>',
    'export/processModel/p1.xml': `<processModelHaul><process_model_port><pm><meta><name><string-map><pair><locale lang="en" country="US"/><value>KYC Review</value></pair></string-map></name></meta>
<nodes><node uuid="1"><guiId>0</guiId><fname><string-map><pair><locale lang="en"/><value>Start Node</value></pair></string-map></fname><ac><local-id>core.0</local-id></ac></node>
<node uuid="2"><guiId>1</guiId><fname><string-map><pair><locale lang="en"/><value>Write Review</value></pair></string-map></fname><ac><local-id>appian.system.smart-services.write-to-data-store</local-id></ac></node></nodes></pm></process_model_port></processModelHaul>`,
    'export/datatype/%7Burn%3Acom%3Aappian%3Atypes%3AKYC%7DReview.xsd': '<xsd:schema><xsd:complexType name="KYC_Review"/></xsd:schema>',
    'export/mystery/x.xml': '<decisionHaul><decision><name>KYC_table</name></decision></decisionHaul>',
  })
  const found = extract(root, { kind: 'appian-spring' })
  assert.deepEqual(found.items.map((i) => i.id).sort(), [
    'constant:KYC_LIMIT',
    'datatype:KYC_Review',
    'endpoint:POST /suite/webapi/kyc/reviews',
    'function:KYC_calculateRisk',
    'integration:KYC_getRegister',
    'step:KYC Review/Write Review',
  ])
  assert.deepEqual(found.unclear.map((u) => u.file), ['export/mystery/x.xml'])
})

// --- ledger and checks ---

const J = 'services/items-java/src/main/java/com/example/items'
const JAVA = {
  [`${J}/web/ItemController.java`]: 'package com.example.items.web;\n@RestController\n@RequestMapping("/api/items")\npublic class ItemController {\n  @GetMapping\n  public List<X> list() {}\n  @PostMapping\n  public X create() {}\n  @GetMapping("/{id}")\n  public X get() {}\n  @DeleteMapping(path = "/{itemId}")\n  public void delete() {}\n}\n',
  [`${J}/web/HealthController.java`]: 'package com.example.items.web;\n@RestController\npublic class HealthController {\n  @GetMapping("/health")\n  public X health() {}\n}\n',
  [`${J}/service/ItemService.java`]: 'package com.example.items.service;\npublic class ItemService {\n  public X create() { throw new ConflictException("Too many of " + name + ", at most 10"); }\n  @Scheduled(fixedRate = 60_000) public void expire() {}\n  long total() {}\n}\n',
  [`${J}/web/GlobalExceptionHandler.java`]: '"Item already exists" "Not found" "Route not found" "name is required"',
  [`${J}/entity/Item.java`]: '@Table(name = "items") class Item {}',
  [`${J}/entity/Order.java`]: '@Table(name = "orders") class Order {}',
  'services/items-java/src/test/java/com/example/items/service/ItemServiceTest.java': 'class ItemServiceTest {\n  @Test void createsItem() {}\n  @Test void expiresItems() {}\n}\n',
}

const exchange = (id, method, url, status, body) => ({ id, request: { method, path: url }, response: { status, body } })
const CONTRACT = {
  schema: 1,
  exchanges: [
    exchange('list', 'GET', '/api/items?x=1', 200, []),
    exchange('create', 'POST', '/api/items', 201, {}),
    exchange('get', 'GET', '/api/items/7', 200, {}),
    exchange('delete', 'DELETE', '/api/items/7', 204, null),
    exchange('health', 'GET', '/health', 200, { ok: true }),
    exchange('m1', 'POST', '/api/items', 400, { error: 'name is required' }),
    exchange('m2', 'POST', '/api/items', 409, { error: 'Too many of pen, at most 10' }),
    exchange('m3', 'POST', '/api/items', 409, { error: 'Item already exists' }),
    exchange('m4', 'GET', '/api/items/9', 404, { error: 'Not found' }),
    exchange('m5', 'GET', '/x', 404, { error: 'Route not found' }),
  ],
}

const FILES = ['src/app.js', 'src/errors.js', 'src/routes/items.js', 'src/services/items.js', 'src/schema.sql']

/** A slice that satisfies every stage. */
function slice() {
  const root = repo({
    ...NODE,
    ...JAVA,
    '.conversion/demo/run.json': { slice: 'demo', kind: 'node-spring', source: { repo_root: '.', path: '', mode: 'app', scope: [] }, target: { path: 'services/items-java' } },
    '.conversion/demo/oracle/contract.json': CONTRACT,
    '.conversion/demo/plan.json': { kind: 'node-spring', units: [{ id: 'items', source_files: FILES }], skipped: [] },
  })
  const dir = path.join(root, '.conversion/demo')
  refresh(dir)
  const as = (kind) => ({ excluded: { as: kind, reason: 'explained' } })
  update(dir, {
    reviewed: Object.fromEntries(FILES.map((f) => [f, 'read'])),
    rules: [{ file: 'src/services/items.js', line: 6, name: 'at most 10 items', target: ['ItemService.java#create'], proof: ['ItemServiceTest#createsItem'] }],
    items: {
      'function:src/services/items.js#createItem': { target: ['service/ItemService.java#create'], proof: ['create'] },
      'function:src/services/items.js#expireItems': { target: ['ItemService.java#expire'], proof: ['ItemServiceTest#expiresItems'] },
      'function:src/services/items.js#total': { target: ['ItemService.java#total'], proof: ['create', 'm1'] },
      'job:src/app.js#expireItems': { target: ['ItemService.java#expire'], proof: ['ItemServiceTest#expiresItems'] },
      'function:src/app.js#createApp': as('startup'),
      'function:src/routes/items.js#itemsRouter': as('framework'),
      'function:src/errors.js#HttpError.constructor': as('framework'),
      'function:src/errors.js#badRequest': as('framework'),
      'function:src/errors.js#conflict': as('framework'),
      'function:src/errors.js#notFound': as('framework'),
    },
  })
  return { root, dir }
}

const problems = (dir, stage) => checkLedger(dir, stage).join('\n')
const change = (dir, name, edit) => {
  const file = path.join(dir, name)
  const data = JSON.parse(fs.readFileSync(file, 'utf8'))
  edit(data)
  fs.writeFileSync(file, JSON.stringify(data))
}

test('a complete ledger passes every stage', () => {
  const { dir } = slice()
  for (const stage of ['discovery', 'oracle', 'plan', 'convert', 'final-verify']) assert.equal(problems(dir, stage), '', stage)
})

test('refresh keeps what was filled in and drops nothing silently', () => {
  const { root, dir } = slice()
  add(root, { 'src/routes/new.js': "import { Router } from 'express'\nconst r = Router()\nr.get('/new', () => {})\nexport default r\n" })
  assert.match(problems(dir, 'discovery'), /endpoint:GET \/new is in the source but not in ledger\.json/)
  refresh(dir)
  const { items } = JSON.parse(fs.readFileSync(path.join(dir, 'ledger.json'), 'utf8'))
  assert.deepEqual(items.find((i) => i.name === 'createItem').proof, ['create'])
  assert.match(problems(dir, 'convert'), /endpoint:GET \/new/)
})

test('discovery: an item removed by hand, an unread file and a missing ledger are found', () => {
  const { dir } = slice()
  change(dir, 'ledger.json', (l) => {
    l.items = l.items.filter((i) => i.id !== 'endpoint:POST /api/items')
    delete l.reviewed['src/services/items.js']
  })
  assert.match(problems(dir, 'discovery'), /endpoint:POST \/api\/items is in the source/)
  assert.match(problems(dir, 'discovery'), /src\/services\/items\.js has not been read for business rules/)
  fs.rmSync(path.join(dir, 'ledger.json'))
  assert.match(problems(dir, 'discovery'), /ledger\.json is missing/)
})

test('oracle: every endpoint is recorded and every message seen, or a reason is given', () => {
  const { dir } = slice()
  change(dir, 'oracle/contract.json', (c) => {
    c.exchanges = c.exchanges.filter((e) => !['delete', 'm2'].includes(e.id))
  })
  const found = problems(dir, 'oracle')
  assert.match(found, /endpoint:DELETE \/api\/items\/\{\}: no recorded request/)
  assert.match(found, /Too many of \{\}, at most \{\}: not seen in any recorded answer/)
  update(dir, { items: { [found.match(/(message:.*Too many of \{\}, at most \{\})/)[1]]: { not_recorded: 'needs 11 items at once' } } })
  assert.doesNotMatch(problems(dir, 'oracle'), /Too many/)
})

test('oracle: scenario steps and their recordings count too', () => {
  const { dir, root } = slice()
  fs.rmSync(path.join(dir, 'oracle/contract.json'))
  assert.match(problems(dir, 'oracle'), /endpoint:GET \/health: no recorded request/)
  add(root, {
    '.conversion/demo/oracle/scenarios/all.json': { steps: [{ method: 'GET', path: '/health', note: 'name is required' }] },
    '.conversion/demo/oracle/baseline/all/002.json': { request: 'DELETE /api/items/7', status: 404, body: { error: 'Not found' } },
  })
  const found = problems(dir, 'oracle')
  assert.doesNotMatch(found, /GET \/health/)
  assert.doesNotMatch(found, /DELETE/)
  assert.doesNotMatch(found, /: Not found|#Not found/)
  assert.match(found, /name is required/, 'a note is not an answer')
})

test('plan: items without a unit are named, also when the plan skips their file', () => {
  const { dir } = slice()
  change(dir, 'plan.json', (p) => {
    p.units[0].source_files = FILES.filter((f) => f !== 'src/services/items.js')
    p.skipped = [{ path: 'src/services/items.js', reason: 'later' }]
  })
  assert.match(problems(dir, 'plan'), /function:src\/services\/items\.js#createItem: no unit converts it/)
})

test('a whole-app run cannot leave out endpoints, jobs or rules', () => {
  const { dir } = slice()
  update(dir, { items: { 'endpoint:GET /health': { excluded: { as: 'unused', reason: 'nobody calls it' } } } })
  assert.match(problems(dir, 'plan'), /endpoint:GET \/health: a whole-app conversion cannot leave out an endpoint/)
  update(dir, { items: { 'function:src/services/items.js#total': { excluded: { as: 'later', reason: 'x' } } } })
  assert.match(problems(dir, 'plan'), /excluded\.as must be one of/)
  change(dir, 'run.json', (r) => {
    r.source.mode = 'part'
    r.source.scope = ['src/app.js']
  })
  update(dir, { items: { 'function:src/services/items.js#total': { excluded: { as: 'out-of-scope', reason: 'x' } } } })
  assert.doesNotMatch(problems(dir, 'plan'), /cannot leave out|excluded\.as/)
})

test('convert: missing Java mappings, messages, tables and invented targets are found', () => {
  const { dir, root } = slice()
  add(root, {
    [`${J}/web/ItemController.java`]: JAVA[`${J}/web/ItemController.java`].replace('@PostMapping', ''),
    [`${J}/web/GlobalExceptionHandler.java`]: '"Not found" "Route not found" "name is required"',
    [`${J}/entity/Order.java`]: 'class Empty {}',
  })
  update(dir, { items: { 'function:src/services/items.js#total': { target: ['ItemService.java#gone'] }, 'function:src/services/items.js#createItem': { target: [] } } })
  const found = problems(dir, 'convert')
  assert.match(found, /endpoint:POST \/api\/items: no controller method maps it/)
  assert.match(found, /Item already exists: not in the Java code/)
  assert.match(found, /table:orders: not in the Java code/)
  assert.match(found, /#total: target ItemService\.java#gone does not exist/)
  assert.match(found, /#createItem: no target/)
})

test('final-verify: functions, jobs and rules need a scenario or test that exists', () => {
  const { dir } = slice()
  update(dir, {
    items: {
      'function:src/services/items.js#total': { proof: [] },
      'function:src/services/items.js#createItem': { proof: ['ItemServiceTest#missing'] },
      'job:src/app.js#expireItems': { proof: ['no-such-scenario'] },
    },
  })
  const found = problems(dir, 'final-verify')
  assert.match(found, /#total: no proof/)
  assert.match(found, /#createItem: proof ItemServiceTest#missing does not exist/)
  assert.match(found, /proof no-such-scenario does not exist/)
})

test('update rejects unknown items, fields and rules without a place', () => {
  const { dir } = slice()
  assert.throws(() => update(dir, { items: { 'function:nope': { unit: 'x' } } }), /unknown item function:nope/)
  assert.throws(() => update(dir, { items: { 'table:items': { done: true } } }), /unknown field done/)
  assert.throws(() => update(dir, { rules: [{ name: 'x', file: 'src/none.js', line: 1 }] }), /src\/none\.js/)
})

test('summary counts per type and lists every exclusion', () => {
  const { dir } = slice()
  const result = summary(dir)
  assert.deepEqual(result.endpoint, { total: 5, converted: 5, excluded: 0, open: 0 })
  assert.deepEqual(result.function, { total: 9, converted: 3, excluded: 6, open: 0 })
  assert.equal(result.exclusions.length, 6)
  change(dir, 'ledger.json', (l) => {
    l.items.find((i) => i.name === 'total').target = []
  })
  assert.equal(summary(dir).function.open, 1)
})

test('measure says whether the application fits one run', () => {
  const root = repo(NODE)
  const small = measure(root, { kind: 'node-spring' })
  assert.equal(small.endpoints, 5)
  assert.equal(small.mode, 'app')
  add(root, { 'conversion.profile.yaml': 'scope:\n  whole_app_max_endpoints: 4   # small\n  whole_app_max_source_lines: 8000\n' })
  assert.equal(measure(root, { kind: 'node-spring', profile: path.join(root, 'conversion.profile.yaml') }).mode, 'queue')
})

test('main: exit codes', () => {
  const { dir } = slice()
  const [log, error] = [console.log, console.error]
  console.log = console.error = () => {}
  try {
    assert.equal(main(['check', dir, '--stage', 'final-verify']), 0)
    update(dir, { items: { 'function:src/services/items.js#total': { proof: [] } } })
    assert.equal(main(['check', dir, '--stage', 'final-verify']), 3)
    assert.equal(main(['check', dir]), 1)
    assert.equal(main(['nonsense']), 1)
  } finally {
    ;[console.log, console.error] = [log, error]
  }
})

test('messages written next to a status code count, and tool folders do not', () => {
  const names = (root, kind) => extract(root, { kind }).items.filter((i) => i.type === 'message').map((i) => i.name).sort()
  assert.deepEqual(names(repo({
    'a.js': "function f(res) { res.status(404).send('No such pen'); res.status(200).send('all fine') }\n",
    '.tool/config.js': "throw new Error('tool')\n",
  }), 'node-spring'), ['No such pen'])
  assert.deepEqual(names(repo({ 'A.cs': 'class A { static object F(E e) => e switch { X => (409, "Pen is taken"), _ => (500, "Broken pen") }; int G() => Add(200, "fine"); }' }), 'dotnet-spring'), ['Broken pen', 'Pen is taken'])
})
