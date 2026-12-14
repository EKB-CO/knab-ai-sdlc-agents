import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import test from 'node:test';
import { context, prompt, validate } from './stage-contract.mjs';

const script = fileURLToPath(new URL('./stage-contract.mjs', import.meta.url));
const seed = JSON.parse(fs.readFileSync(new URL('../templates/project.config.json', import.meta.url)));

const approvedCrap = { tool: 'gradle-crap-plugin', version: '1.0.0' };

function fixture(t, stage = '00', modify = () => {}) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'knab-migration-'));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  fs.mkdirSync(path.join(root, 'dotnet'));
  fs.writeFileSync(path.join(root, 'dotnet', 'source.cs'), 'protected source\n');
  const config = structuredClone(seed);
  modify(config);
  const configFile = path.join(root, 'migration.config.json');
  fs.writeFileSync(configFile, JSON.stringify(config));
  const ctx = context(root, configFile, stage);
  fs.mkdirSync(ctx.directory, { recursive: true });
  const result = { version: 1, stage,
    status: ctx.stage.approvalRequired ? 'awaiting-approval' : 'completed',
    summary: 'Stage evidence ready for independent review.', artifacts: [...ctx.stage.artifacts] };
  for (const name of result.artifacts) fs.writeFileSync(path.join(ctx.directory, name), 'evidence\n');
  const resultFile = path.join(ctx.directory, 'result.json');
  const save = () => fs.writeFileSync(resultFile, JSON.stringify(result));
  save();
  return { root, ctx, configFile, result, resultFile, save };
}

test('all stage entrypoints and optional requirements use the shared contract', t => {
  for (let i = 0; i <= 10; i++) {
    const stage = String(i).padStart(2, '0');
    const f = fixture(t, stage, config => { config.requirementsEnabled = true; config.quality.crap = approvedCrap; });
    if (stage === '07') f.result.taskId = 'T-001';
    if (stage === '09') {
      f.result.quality = { buildPassed: true, formatPassed: true, lineCoverage: 0.9,
        maximumMethodCrap: 8, evidence: {
          build: 'build.txt', format: 'format.txt', coverage: 'jacoco.xml', crap: 'crap.json' } };
      for (const name of Object.values(f.result.quality.evidence)) {
        f.result.artifacts.push(name);
        fs.writeFileSync(path.join(f.ctx.directory, name), 'measured evidence\n');
      }
    }
    f.save();
    assert.equal(validate(f.ctx, f.resultFile).status, f.result.status);
    const bridge = prompt(f.ctx);
    assert.deepEqual(Object.keys(bridge), ['params']);
    assert.equal(bridge.params.cliPrompts.length, 1);
    assert.ok(bridge.params.cliPrompts[0].includes(`stage ${stage}`));
    assert.ok(bridge.params.cliPrompts[0].includes('references/guardrails.md'));
    assert.match(bridge.params.cliPrompts[0], new RegExp(`references/stages/${stage}-[a-z-]+\\.md`));
    assert.ok(JSON.stringify(bridge).length < 3000);
  }
});

test('workers cannot complete human-gated stages or invent approvals', t => {
  for (const stage of ['00', '04', '06']) {
    const f = fixture(t, stage);
    f.result.status = 'completed';
    f.save();
    assert.throws(() => validate(f.ctx, f.resultFile), /human approval/);
    f.result.status = 'awaiting-approval';
    f.result.approved = true;
    f.save();
    assert.throws(() => validate(f.ctx, f.resultFile), /Unknown result field/);
  }
});

test('missing artifacts, stage mismatches, traversal and wrong result roots fail', t => {
  const f = fixture(t);
  fs.writeFileSync(path.join(f.ctx.directory, 'intake.md'), ' ');
  assert.throws(() => validate(f.ctx, f.resultFile), /Empty artifact/);
  fs.writeFileSync(path.join(f.ctx.directory, 'intake.md'), 'evidence');
  f.result.stage = '01'; f.save();
  assert.throws(() => validate(f.ctx, f.resultFile), /mismatch/);
  f.result.stage = '00'; f.result.artifacts = ['..\\..\\dotnet\\source.cs']; f.save();
  assert.throws(() => validate(f.ctx, f.resultFile), /safe relative/);
  f.result.artifacts = []; f.save();
  assert.throws(() => validate(f.ctx, f.resultFile), /Missing required artifact/);
  assert.throws(() => validate(f.ctx, path.join(f.root, 'result.json')), /requested stage/);
});

test('blocked and skipped are valid stops, not success', t => {
  const f = fixture(t, '03');
  f.result.status = 'skipped'; f.result.artifacts = []; f.save();
  assert.equal(validate(f.ctx, f.resultFile).progression, 'stop');
  f.result.status = 'blocked'; f.save();
  assert.throws(() => validate(f.ctx, f.resultFile), /needs blockers/);
  f.result.blockers = ['Missing approved CRAP tool']; f.save();
  assert.equal(validate(f.ctx, f.resultFile).progression, 'stop');
  const enabled = fixture(t, '03', config => { config.requirementsEnabled = true; });
  enabled.result.status = 'skipped'; enabled.result.artifacts = []; enabled.save();
  assert.throws(() => validate(enabled.ctx, enabled.resultFile), /Only disabled/);
});

test('source and output roots cannot overlap or use Maven/weakened gates', t => {
  const f = fixture(t);
  for (const modify of [
    c => { c.paths.target = 'dotnet\\java'; },
    c => { c.paths.workspace = '..\\outside'; },
    c => { c.paths.target = '.github'; },
    c => { c.paths.target = 'dotnet.\\java'; },
    c => { c.paths.workspace = 'CON'; },
    c => { c.paths.target = 'C:\\outside'; },
    c => { c.target.buildTool = 'maven'; },
    c => { c.quality.minimumLineCoverage = 0.89; },
    c => { c.quality.maximumMethodCrap = 8.01; }
  ]) {
    const config = structuredClone(seed);
    modify(config);
    fs.writeFileSync(f.configFile, JSON.stringify(config));
    assert.throws(() => context(f.root, f.configFile, '00'));
  }
});

test('quality cannot pass on missing evidence or failing boundary measurements', t => {
  const f = fixture(t, '09', config => { config.quality.crap = approvedCrap; });
  assert.throws(() => validate(f.ctx, f.resultFile), /quality/);
  f.result.quality = { buildPassed: true, formatPassed: true, lineCoverage: 0.9,
    maximumMethodCrap: 8, evidence: {
      build: 'build.txt', format: 'format.txt', coverage: 'jacoco.xml', crap: 'crap.json' } };
  for (const name of Object.values(f.result.quality.evidence)) {
    f.result.artifacts.push(name);
    fs.writeFileSync(path.join(f.ctx.directory, name), 'measured evidence');
  }
  for (const [key, value] of [
    ['lineCoverage', 0.8999], ['lineCoverage', 1.1], ['maximumMethodCrap', 8.0001],
    ['maximumMethodCrap', -1], ['buildPassed', false], ['formatPassed', false]
  ]) {
    const previous = f.result.quality[key];
    f.result.quality[key] = value; f.save();
    assert.throws(() => validate(f.ctx, f.resultFile));
    f.result.quality[key] = previous;
  }
  f.save();
  assert.equal(validate(f.ctx, f.resultFile).status, 'completed');
  f.result.quality.evidence.crap = 'missing.json'; f.save();
  assert.throws(() => validate(f.ctx, f.resultFile), /Evidence not in artifacts/);
});

test('implementation requires a selected task and unknown stages are rejected', t => {
  const f = fixture(t, '07');
  assert.throws(() => validate(f.ctx, f.resultFile), /taskId/);
  f.result.taskId = 'T-001'; f.save();
  assert.equal(validate(f.ctx, f.resultFile).status, 'completed');
  assert.throws(() => context(f.root, f.configFile, '11'), /Unknown stage/);
});

test('linked artifacts and linked output ancestors are refused', t => {
  const f = fixture(t);
  const linked = path.join(f.root, 'linked-output');
  fs.symlinkSync(path.join(f.root, 'dotnet'), linked, process.platform === 'win32' ? 'junction' : 'dir');
  const config = structuredClone(seed);
  config.paths.target = 'linked-output\\nested';
  fs.writeFileSync(f.configFile, JSON.stringify(config));
  assert.throws(() => context(f.root, f.configFile, '00'), /Linked path/);
  const directoryLink = path.join(f.ctx.directory, 'linked');
  fs.symlinkSync(path.join(f.root, 'dotnet'), directoryLink, process.platform === 'win32' ? 'junction' : 'dir');
  f.result.artifacts.push('linked/source.cs'); f.save();
  assert.throws(() => validate(f.ctx, f.resultFile), /Linked path/);
});

test('real CLI emits runner fragment, refuses invalid input and never modifies source', t => {
  const f = fixture(t);
  const args = ['--project', f.root, '--config', f.configFile, '--stage', '00'];
  const before = fs.readFileSync(path.join(f.root, 'dotnet', 'source.cs'));
  const generated = spawnSync(process.execPath, [script, 'prompt', ...args], { encoding: 'utf8' });
  assert.equal(generated.status, 0, generated.stderr);
  assert.ok(JSON.parse(generated.stdout).params.cliPrompts[0].includes('awaiting-approval'));
  const checked = spawnSync(process.execPath,
    [script, 'validate', ...args, '--result', f.resultFile], { encoding: 'utf8' });
  assert.equal(checked.status, 0, checked.stderr);
  assert.equal(JSON.parse(checked.stdout).progression, 'stop');
  const invalid = spawnSync(process.execPath, [script, 'prompt', ...args, '--unknown', 'x'],
    { encoding: 'utf8' });
  assert.equal(invalid.status, 1);
  assert.match(invalid.stderr, /Migration contract error/);
  assert.deepEqual(fs.readFileSync(path.join(f.root, 'dotnet', 'source.cs')), before);
});

test('native skill references and script still work after complete bundle relocation', t => {
  const f = fixture(t);
  const source = fileURLToPath(new URL('..', import.meta.url));
  const installed = path.join(f.root, '.github', 'skills', 'net-to-java-migration');
  fs.cpSync(source, installed, { recursive: true });
  for (const name of ['SKILL.md', path.join('references', 'execution.md'),
    path.join('references', 'headless.md'), path.join('references', 'parity.md')]) {
    const file = path.join(installed, name);
    for (const match of fs.readFileSync(file, 'utf8').matchAll(/\]\(([^)]+)\)/g)) {
      if (/^https:\/\//.test(match[1])) continue;
      const linked = path.resolve(path.dirname(file), match[1]);
      assert.ok(linked.startsWith(installed + path.sep), `Dependency escapes skill: ${match[1]}`);
      assert.ok(fs.statSync(linked).isFile(), `Missing dependency: ${match[1]}`);
    }
  }
  const run = spawnSync(process.execPath, [path.join(installed, 'scripts', 'stage-contract.mjs'),
    'prompt', '--project', f.root, '--config', f.configFile, '--stage', '00'], { encoding: 'utf8' });
  assert.equal(run.status, 0, run.stderr);
  assert.ok(JSON.parse(run.stdout).params.cliPrompts[0].includes('net-to-java-migration'));
});

test('stage 09 completion requires an approved CRAP tool in the configuration', t => {
  const f = fixture(t, '09');
  f.result.quality = { buildPassed: true, formatPassed: true, lineCoverage: 0.9,
    maximumMethodCrap: 8, evidence: {
      build: 'build.txt', format: 'format.txt', coverage: 'jacoco.xml', crap: 'crap.json' } };
  for (const name of Object.values(f.result.quality.evidence)) {
    f.result.artifacts.push(name);
    fs.writeFileSync(path.join(f.ctx.directory, name), 'measured evidence');
  }
  f.save();
  assert.throws(() => validate(f.ctx, f.resultFile), /CRAP tool and version are not configured/);
});

test('optional intake decisions are validated when present', t => {
  const f = fixture(t);
  for (const modify of [
    c => { c.architecture = { mode: 'hybrid' }; },
    c => { c.architecture = { mode: 'custom', constraints: [] }; },
    c => { c.architecture = { mode: 'mirror', constraints: ['split services'] }; },
    c => { c.quality.format = { tool: 'Spotless Plugin' }; },
    c => { c.quality.format = { tool: 'spotless', style: '' }; },
    c => { c.quality.crap = { tool: 'crap4java', version: '0.1.0' }; },
    c => { c.quality.crap = { tool: 'gradle-crap-plugin' }; }
  ]) {
    const config = structuredClone(seed);
    modify(config);
    fs.writeFileSync(f.configFile, JSON.stringify(config));
    assert.throws(() => context(f.root, f.configFile, '00'));
  }
  const ok = structuredClone(seed);
  ok.architecture = { mode: 'custom', constraints: ['Split billing into its own service'] };
  ok.quality.crap = approvedCrap;
  fs.writeFileSync(f.configFile, JSON.stringify(ok));
  assert.equal(context(f.root, f.configFile, '00').stage.id, '00');
  const minimal = structuredClone(seed);
  delete minimal.architecture; delete minimal.quality.format;
  fs.writeFileSync(f.configFile, JSON.stringify(minimal));
  assert.equal(context(f.root, f.configFile, '00').stage.id, '00');
});
