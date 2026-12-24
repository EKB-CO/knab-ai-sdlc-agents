import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'

import { forEachDomain, javaFolder } from './_testing-domains.mjs'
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
  'src/schema.sql': 'create table if not exists items (id bigint);\nCREATE TABLE "owners" (id bigint);\n',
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
  assert.deepEqual(ids(root, 'node-spring', 'table'), ['table:items', 'table:owners'])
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
    'src/Api/Program.cs': 'var app = builder.Build();\nvar api = app.MapGroup("/api");\napi.MapRecords();\napp.MapGet("/health", () => "ok");\napp.Run();\n',
    'src/Api/RecordsEndpoints.cs': `namespace Api;
public static class RecordsEndpoints
{
    public static void MapRecords(this IEndpointRouteBuilder app)
    {
        var r = app.MapGroup("/records");
        r.MapGet("/{id:long}", async (long id, Db db) => Ok(await Records.Get(db, id)));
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
    'src/Api/Records.cs': `public record Record(long Id);
public static class Records
{
    // throw new Exception("comment");
    public static long Net(long a, long b) => a - b;
    private static async Task<Record?> Get(Db db, long id)
    {
        if (id < 0) throw Errors.NotFound($"Record {id} not found");
        throw new DomainException(@"Record has expired");
    }
}
public class AppDbContext : DbContext { public DbSet<Record> Records => Set<Record>(); }
public sealed class Expiry : BackgroundService { protected override async Task ExecuteAsync(CancellationToken t) { } }
public class V : AbstractValidator<Record> { public V() { RuleFor(x => x.Id).NotEmpty().WithMessage("Id is required"); } }
`,
    'tests/Api.Tests/RecordsTests.cs': 'public class RecordsTests { [Fact] public void Works() { client.MapGet("/never", 1); } }',
    'src/Api/obj/Generated.cs': 'public class G { public void Generated() { } }',
  })
  assert.deepEqual(ids(root, 'dotnet-spring', 'endpoint'), [
    'endpoint:DELETE /api/Users/{}/token',
    'endpoint:GET /api/Users/{}',
    'endpoint:GET /api/records/{}',
    'endpoint:GET /health',
    'endpoint:POST /api/records',
  ])
  assert.deepEqual(ids(root, 'dotnet-spring', 'function'), [
    'function:src/Api/Records.cs#Expiry.ExecuteAsync',
    'function:src/Api/Records.cs#Records.Get',
    'function:src/Api/Records.cs#Records.Net',
    'function:src/Api/RecordsEndpoints.cs#RecordsEndpoints.MapRecords',
    'function:src/Api/UsersController.cs#UsersController.Get',
    'function:src/Api/UsersController.cs#UsersController.Revoke',
  ])
  const messages = extract(root, { kind: 'dotnet-spring' }).items.filter((i) => i.type === 'message').map((i) => i.name).sort()
  assert.deepEqual(messages, ['Id is required', 'Record has expired', 'Record {} not found', 'Token is not active'])
  assert.deepEqual(ids(root, 'dotnet-spring', 'table'), ['table:Records'])
  assert.deepEqual(ids(root, 'dotnet-spring', 'job'), ['job:src/Api/Records.cs#Expiry'])
})

const names = (root, kind, type) => extract(root, { kind }).items.filter((i) => i.type === type).map((i) => i.name).sort()

test('.NET: routes from a base class, constants, AcceptVerbs and Route alone', () => {
  const root = repo({
    'Base.cs': '[ApiController]\n[Route("api/[controller]")]\npublic abstract class BaseApi : ControllerBase { }\n',
    'Paths.cs': 'public static class Paths { public const string Things = "v2/things"; public const string Close = "{id}/close"; public static readonly string Late = Load(); }\n',
    'RecordsController.cs': `public class RecordsController : BaseApi {
  [HttpGet] public IActionResult List() { return Ok(); }
  [HttpPost(Paths.Close)] public IActionResult Close(int id) { return Ok(); }
  [AcceptVerbs("PUT", "PATCH")] [Route("{id}")] public IActionResult Change(int id) { return Ok(); }
  [Route("legacy")] public IActionResult Legacy() { return Ok(); }
  [HttpGet(template: "x"), Authorize] public IActionResult X() => Ok();
  [HttpGet("a")] [HttpGet("b", Name = "second")] public ActionResult<List<O>> Both() => Ok();
  [HttpDelete(Name = "remove")] public IActionResult Remove() => Ok();
}`,
    'ThingsController.cs': '[Route(Paths.Things)]\npublic class ThingsController : ControllerBase { [HttpGet("{id:int}")] public IActionResult Get(int id) { return Ok(); } }',
  })
  assert.deepEqual(names(root, 'dotnet-spring', 'endpoint'), [
    'ANY /api/Records/legacy',
    'DELETE /api/Records',
    'GET /api/Records',
    'GET /api/Records/a',
    'GET /api/Records/b',
    'GET /api/Records/x',
    'GET /v2/things/{}',
    'PATCH /api/Records/{}',
    'POST /api/Records/{}/close',
    'PUT /api/Records/{}',
  ])
})

test('.NET: a path that cannot be resolved is unclear, never a wrong endpoint', () => {
  const root = repo({
    'A.cs': '[Route(Settings.Base)]\npublic class AController : ControllerBase {\n  [HttpGet("one")] public IActionResult One() => Ok();\n}\n',
    'B.cs': '[Route("b")]\npublic class BController : ControllerBase {\n  [HttpGet(Settings.Two)] public IActionResult Two() => Ok();\n  [HttpGet("three")] public IActionResult Three() => Ok();\n}\n',
    'Program.cs': 'app.MapGroup(Prefix).MapThings();\napp.MapGet($"{Prefix}/four", Four);\napp.MapFallback(() => 1);\n',
    'T.cs': 'public static class T { public static void MapThings(this IEndpointRouteBuilder g) { g.MapGet("/things", L); } }',
  })
  const found = extract(root, { kind: 'dotnet-spring' })
  assert.deepEqual(found.items.filter((i) => i.type === 'endpoint').map((i) => i.name), ['GET /b/three'])
  assert.deepEqual(found.unclear.map((u) => `${u.file}:${u.line}`).sort(), ['A.cs:3', 'B.cs:3', 'Program.cs:1', 'Program.cs:2', 'Program.cs:3'])
})

test('.NET: nested groups, and a local function that uses a group of its surroundings', () => {
  const root = repo({
    'P.cs': 'var api = app.MapGroup("/api").RequireAuthorization();\napi.MapGroup("/o").MapThings();\nvoid Extra() { api.MapGet("/extra", L); }\nExtra();\n',
    'O.cs': 'public static class O { public static RouteGroupBuilder MapThings(this RouteGroupBuilder g) { g.MapGet("/", L); g.MapPost("/{id:guid}/close", P); return g; } }',
  })
  assert.deepEqual(names(root, 'dotnet-spring', 'endpoint'), ['GET /api/extra', 'GET /api/o', 'POST /api/o/{}/close'])
})

test('.NET: FastEndpoints classes', () => {
  const root = repo({
    'One.cs': 'public class One : Endpoint<Req, Res> { public override void Configure() { Get("/one", "/uno"); AllowAnonymous(); } }',
    'Two.cs': 'public class Two : EndpointWithoutRequest { public override void Configure() { Verbs(Http.PUT, Http.PATCH); Routes("/two/{id}"); } }',
    'Three.cs': 'public class Three : Endpoint<Req> { public override void Configure() { Post("/three"); Group<Admin>(); } }',
  })
  assert.deepEqual(names(root, 'dotnet-spring', 'endpoint'), ['GET /one', 'GET /uno', 'PATCH /two/{}', 'PUT /two/{}'])
  assert.deepEqual(extract(root, { kind: 'dotnet-spring' }).unclear.map((u) => u.file), ['Three.cs'])
})

test('.NET: methods without modifiers, local functions and calculated properties', () => {
  const root = repo({
    'Program.cs': 'app.Run();\nIResult Quote(decimal total) { return Results.Ok(Fee(total)); }\ndecimal Fee(decimal t) => t * 0.21m;\n',
    'S.cs': `public class S(Db db) : IS {
  public S(int x) { }
  decimal Vat(decimal t) { return t * 0.21m; }
  Task<List<int>> Ids(int id) => db.Ids(id);
  void IS.Go() { }
  public decimal Total => Lines.Sum(l => l.Price * l.Quantity);
  public bool Late { get { return Due < Now; } }
  public decimal Plain { get; set; }
  public decimal Backed { get => _backed; set => _backed = value; }
  public DbSet<Line> Lines => Set<Line>();
  public void Run() {
    if (Late) { return; } else if (Total > 1) { Go(); }
    foreach (var x in Lines) { Go(); }
    await foreach (var x in Lines) { Go(); }
    var made = new Line(1) { Id = 2 };
    var f = async (int x) => x;
    lock (this) { Go(); }
  }
}`,
  })
  assert.deepEqual(names(root, 'dotnet-spring', 'function'), ['Fee', 'Quote', 'S.Go', 'S.Ids', 'S.Late', 'S.Run', 'S.Total', 'S.Vat'])
})

test('.NET: the ways to answer with a message', () => {
  const root = repo({
    'A.cs': `public class A { public void M() {
  ModelState.AddModelError("Name", "Name is bad"); Result.Fail("Nothing is left");
  throw new DomainException(code, "It is closed already"); throw new DomainException(cond ? "one of these" : "two of these");
  TypedResults.NotFound("Not here sir"); StatusCode(409, "Too late sir"); Results.Json(new { error = "In json here" }); } }`,
  })
  assert.deepEqual(names(root, 'dotnet-spring', 'message'), ['In json here', 'It is closed already', 'Name is bad', 'Not here sir', 'Nothing is left', 'Too late sir', 'one of these', 'two of these'])
})

test('.NET: a file is a test because of its content or folder, not because its name ends in Test', () => {
  const root = repo({
    'src/BloodTest.cs': 'public class BloodTest { public int Score() { return 1; } }',
    'src/ScoreTests.cs': 'using Xunit;\npublic class ScoreTests { [Fact] public void Works() { } }',
    'src/OldTest.cs': '[TestClass]\npublic class OldTest { [TestMethod] public void Works() { } }',
    'tests/HelperTest.cs': 'public class HelperTest { public void Help() { } }',
  })
  const found = extract(root, { kind: 'dotnet-spring' })
  assert.deepEqual(found.items.map((i) => i.id), ['function:src/BloodTest.cs#BloodTest.Score'])
  assert.deepEqual(found.ignored.map((i) => i.file), ['src/OldTest.cs', 'src/ScoreTests.cs', 'tests/HelperTest.cs'])
})

// --- Appian ---

test('Appian: tables of database scripts count, and expressions in other objects are not called logic-free', () => {
  const root = repo({
    'db/tables.sql': 'create table review (id int);',
    'recordType/r1.xml': '<recordTypeHaul><recordType name="Review"><a:expr>if(ri!x &gt; 5, true, false)</a:expr></recordType></recordTypeHaul>',
    'recordType/r2.xml': '<recordTypeHaul><recordType name="Plain"></recordType></recordTypeHaul>',
  })
  const found = extract(root, { kind: 'appian-spring' })
  assert.deepEqual(found.items.map((i) => i.id), ['table:review'])
  assert.deepEqual(found.unclear.map((u) => u.file), ['recordType/r1.xml'])
  assert.deepEqual(found.ignored.map((i) => i.file), ['recordType/r2.xml'])
})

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
  [`${J}/entity/Owner.java`]: '@Table(name = "owners") class Owner {}',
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
    [`${J}/entity/Owner.java`]: 'class Empty {}',
  })
  update(dir, { items: { 'function:src/services/items.js#total': { target: ['ItemService.java#gone'] }, 'function:src/services/items.js#createItem': { target: [] } } })
  const found = problems(dir, 'convert')
  assert.match(found, /endpoint:POST \/api\/items: no controller method maps it/)
  assert.match(found, /Item already exists: not in the Java code/)
  assert.match(found, /table:owners: not in the Java code/)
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

// --- any domain ---

forEachDomain('Node: finds everything whatever the application is about, and sees it arrive in Java', (d) => {
  const service = `src/services/${d.plural}.js`
  const java = `services/app/${javaFolder(d)}`
  const root = repo({
    'src/app.js': `import express from 'express'\nimport ${d.variable} from './routes/${d.plural}.js'\nconst app = express()\napp.use('/api/${d.plural}', ${d.variable})\n`,
    [`src/routes/${d.plural}.js`]: `import { Router } from 'express'\nimport { register${d.type} } from '../services/${d.plural}.js'\nconst r = Router()\nr.get('/:id', (req, res) => res.json({}))\nr.post('/', (req, res) => res.json(register${d.type}(req.body)))\nexport default r\n`,
    [service]: `export function register${d.type}(input) {\n  if (input.known) throw new Error('${d.message}')\n  return input\n}\n`,
    'src/schema.sql': `create table ${d.table} (id bigint);\n`,
    [`${java}/web/${d.type}Controller.java`]: `package ${d.basePackage}.web;\n@RestController\n@RequestMapping("/api/${d.plural}")\npublic class ${d.type}Controller {\n  @GetMapping("/{id}")\n  public X get() {}\n  @PostMapping\n  public X register() {}\n}\n`,
    [`${java}/service/${d.type}Service.java`]: `package ${d.basePackage}.service;\npublic class ${d.type}Service {\n  public X register() { throw new ConflictException("${d.message}"); }\n}\n`,
    [`${java}/entity/${d.type}.java`]: `package ${d.basePackage}.entity;\n@Table(name = "${d.table}")\npublic class ${d.type} {}\n`,
    '.conversion/demo/run.json': { slice: 'demo', kind: 'node-spring', source: { repo_root: '.', path: '', mode: 'app', scope: [] }, target: { path: 'services/app' } },
    '.conversion/demo/oracle/contract.json': { exchanges: [
      exchange('get', 'GET', `/api/${d.plural}/7`, 200, {}),
      exchange('known', 'POST', `/api/${d.plural}`, 409, { error: d.message }),
    ] },
    '.conversion/demo/plan.json': { units: [{ id: 'all', source_files: ['src/app.js', `src/routes/${d.plural}.js`, service, 'src/schema.sql'] }] },
  })
  const dir = path.join(root, '.conversion/demo')
  const { ledger } = refresh(dir)
  assert.deepEqual(ledger.items.map((i) => i.id).sort(), [
    `endpoint:GET /api/${d.plural}/{}`,
    `endpoint:POST /api/${d.plural}`,
    'file:src/app.js',
    `function:${service}#register${d.type}`,
    `message:${service}#${d.message}`,
    `table:${d.table}`,
  ])
  update(dir, {
    reviewed: Object.fromEntries(ledger.items.map((i) => [i.file, 'read'])),
    items: {
      'file:src/app.js': { excluded: { as: 'startup', reason: 'only mounts the routes' } },
      [`function:${service}#register${d.type}`]: { target: [`${d.type}Service.java#register`], proof: ['known'] },
    },
  })
  assert.equal(problems(dir, 'final-verify'), '')
  for (const [file, lost] of [
    [`web/${d.type}Controller.java`, `endpoint:POST /api/${d.plural}: no controller method maps it`],
    [`service/${d.type}Service.java`, `message:${service}#${d.message}: not in the Java code`],
    [`entity/${d.type}.java`, `table:${d.table}: not in the Java code`],
  ]) {
    add(root, { [`${java}/${file}`]: 'class Empty {}' })
    assert.ok(checkLedger(dir, 'convert').includes(lost), lost)
  }
})

forEachDomain('.NET: finds everything whatever the application is about', (d) => {
  const root = repo({
    [`src/Api/${d.type}Controller.cs`]: `[ApiController]\n[Route("api/${d.plural}")]\npublic class ${d.type}Controller : ControllerBase\n{\n    [HttpGet("{id}")]\n    public IActionResult Get(int id) => Ok(id);\n}\n`,
    [`src/Api/${d.type}Service.cs`]: `public class ${d.type}Service\n{\n    public void Register(bool known) { if (known) throw new DomainException("${d.message}"); }\n}\n`,
    'src/Api/AppDbContext.cs': `public class AppDbContext : DbContext { public DbSet<${d.type}> ${d.set} => Set<${d.type}>(); }\n`,
  })
  assert.deepEqual(extract(root, { kind: 'dotnet-spring' }).items.map((i) => i.id).sort(), [
    `endpoint:GET /api/${d.plural}/{}`,
    `function:src/Api/${d.type}Controller.cs#${d.type}Controller.Get`,
    `function:src/Api/${d.type}Service.cs#${d.type}Service.Register`,
    `message:src/Api/${d.type}Service.cs#${d.message}`,
    `table:${d.set}`,
  ])
})

test('a coverage folder is a report of a tool, but below src it is part of the application', () => {
  const route = (url) => `const app = express()\napp.get('${url}', (req, res) => res.end())\n`
  const root = repo({ 'src/coverage/routes.js': route('/coverage'), 'coverage/report.js': route('/report'), 'apps/api/coverage/report.js': route('/report'), 'src/web/package.json': {}, 'src/web/coverage/report.js': route('/report') })
  assert.deepEqual(ids(root, 'node-spring', 'endpoint'), ['endpoint:GET /coverage'])
  assert.deepEqual(ids(path.join(root, 'src'), 'node-spring', 'endpoint'), ['endpoint:GET /coverage'])
})

test('convert: Java packages named coverage are read', () => {
  const { dir, root } = slice()
  const file = `${J}/web/HealthController.java`
  add(root, { [file]: 'class Empty {}', [`${J}/coverage/web/HealthController.java`]: JAVA[file] })
  assert.equal(problems(dir, 'convert'), '')
})

test('messages written next to a status code count, and tool folders do not', () => {
  const names = (root, kind) => extract(root, { kind }).items.filter((i) => i.type === 'message').map((i) => i.name).sort()
  assert.deepEqual(names(repo({
    'a.js': "function f(res) { res.status(404).send('No such pen'); res.status(200).send('all fine') }\n",
    '.tool/config.js': "throw new Error('tool')\n",
  }), 'node-spring'), ['No such pen'])
  assert.deepEqual(names(repo({ 'A.cs': 'class A { static object F(E e) => e switch { X => (409, "Pen is taken"), _ => (500, "Broken pen") }; int G() => Add(200, "fine"); }' }), 'dotnet-spring'), ['Broken pen', 'Pen is taken'])
})
