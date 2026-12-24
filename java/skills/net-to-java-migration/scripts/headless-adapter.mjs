import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { context, noLinks, overlaps, prompt, readJson, relativePath, validate } from './stage-contract.mjs';

const script = fileURLToPath(import.meta.url);
const stages = JSON.parse(fs.readFileSync(new URL('../references/stages.json', import.meta.url))).stages;
const sha = value => createHash('sha256').update(value).digest('hex');
const check = (condition, message) => { if (!condition) throw new Error(message); };
const isHash = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);

export function treeDigest(root, excluded = []) {
  noLinks(root);
  const entries = [];
  function visit(directory) {
    for (const name of fs.readdirSync(directory).sort()) {
      const file = path.join(directory, name);
      if (excluded.some(directory => overlaps(directory, file))) continue;
      noLinks(file);
      const stat = fs.statSync(file);
      const relative = path.relative(root, file).split(path.sep).join('/');
      if (stat.isDirectory()) {
        entries.push([relative, 'directory']);
        visit(file);
      } else {
        check(stat.isFile(), `Unsupported file: ${file}`);
        entries.push([relative, sha(fs.readFileSync(file))]);
      }
    }
  }
  visit(root);
  return sha(JSON.stringify(entries));
}

function targetDigest(env) {
  return fs.existsSync(env.ctx.roots.target) ? treeDigest(env.ctx.roots.target) : sha('target-absent');
}

function absolute(value, label) {
  check(typeof value === 'string' && path.isAbsolute(value), `${label} must be absolute`);
  const resolved = path.resolve(value);
  noLinks(resolved);
  return resolved;
}

export function payloadBundle(payload) {
  const bundle = [
    ['agents', 'net-to-java-migration.agent.md'],
    ['skills', 'net-to-java-migration'],
    ['skills', 'java-best-practices']
  ].map(parts => ({
    // An installed project has the asset in .github/, a library checkout in java/.
    source: relativePath(payload, path.join(
      fs.existsSync(path.join(payload, '.github', ...parts)) ? '.github' : 'java', ...parts), 'payload asset'),
    relative: path.join('.github', ...parts)
  }));
  const assetDigest = asset => fs.statSync(asset).isDirectory() ? treeDigest(asset) : sha(fs.readFileSync(asset));
  const digest = sha(JSON.stringify(bundle.map(item => [item.relative.split(path.sep).join('/'),
    assetDigest(item.source)])));
  return { bundle, assetDigest, digest };
}

export function loadPolicy(policyFile, stage) {
  const file = absolute(policyFile, 'Policy');
  const policy = readJson(file);
  check(policy.version === 1, 'Unsupported headless policy version');
  const project = absolute(policy.project, 'Project');
  const config = absolute(policy.config, 'Configuration');
  const control = absolute(policy.controlRoot, 'Control root');
  const payload = absolute(policy.payloadRoot, 'Payload root');
  check(!overlaps(project, control) && !overlaps(control, project), 'Control root must be outside project');
  check(!overlaps(project, file), 'Policy must be outside worker project');
  check(!overlaps(project, payload) && !overlaps(control, payload)
    && !overlaps(payload, project) && !overlaps(payload, control), 'Payload must be separate from project/control');
  check(typeof policy.payloadRevision === 'string' && /^[a-f0-9]{40}$/.test(policy.payloadRevision),
    'Record a full pinned payload revision');
  check(isHash(policy.payloadDigest), 'Pin the payload SHA256 digest');
  check(Array.isArray(policy.approvers) && policy.approvers.length > 0
    && policy.approvers.every(item => typeof item === 'string' && item.trim()), 'Trusted approvers are required');
  check(Number.isInteger(policy.timeoutSeconds) && policy.timeoutSeconds >= 1
    && policy.timeoutSeconds <= 3600, 'Timeout must be 1..3600 seconds');
  check(Number.isInteger(policy.maxAttempts) && policy.maxAttempts >= 1 && policy.maxAttempts <= 3,
    'Maximum attempts must be 1..3');
  const executable = absolute(policy.copilotExecutable, 'Copilot executable');
  check(fs.statSync(executable).isFile(), 'Copilot executable is missing');
  check(!/\.(cmd|bat|ps1)$/i.test(executable),
    'Use a native executable or Node with a pinned Copilot JS entrypoint, not a shell launcher');
  const prefix = policy.copilotPrefixArgs ?? [];
  check(Array.isArray(prefix) && prefix.length <= 1, 'Only a pinned Copilot JS entrypoint is permitted as CLI prefix');
  if (prefix.length) {
    absolute(prefix[0], 'Copilot JS entrypoint');
    check(/\.(js|cjs|mjs)$/i.test(prefix[0]) && fs.statSync(prefix[0]).isFile(),
      'Copilot prefix must be an existing JS entrypoint, not permission flags');
  }
  const ctx = context(project, config, stage);
  const { bundle, assetDigest, digest } = payloadBundle(payload);
  check(digest === policy.payloadDigest, 'Pinned native payload digest mismatch');
  return { policy, file, ctx, config, control, executable, prefix, bundle, digest, assetDigest };
}

function atomic(file, value) {
  noLinks(file);
  const temporary = `${file}.${process.pid}.tmp`;
  fs.writeFileSync(temporary, JSON.stringify(value, null, 2) + '\n', { flag: 'wx' });
  try {
    fs.renameSync(temporary, file);
  } finally {
    if (fs.existsSync(temporary)) fs.unlinkSync(temporary);
  }
}

function stageContext(env, id) {
  return context(env.ctx.root, env.config, id);
}

function resultBinding(env, id) {
  const ctx = stageContext(env, id);
  const file = path.join(ctx.directory, 'result.json');
  const verdict = validate(ctx, file);
  const result = readJson(file);
  const artifacts = result.artifacts.map(name => [name, sha(fs.readFileSync(
    relativePath(ctx.directory, name, 'stage artifact')))]);
  return { ...verdict, resultDigest: sha(fs.readFileSync(file)), artifactDigest: sha(JSON.stringify(artifacts)) };
}

function binding(env, state, id) {
  return { version: 1, stage: id, project: env.ctx.root,
    configDigest: state.configDigest, sourceDigest: state.sourceDigest,
    policyDigest: state.policyDigest,
    payloadDigest: env.digest, payloadRevision: env.policy.payloadRevision,
    resultDigest: state.stages[id].resultDigest, artifactDigest: state.stages[id].artifactDigest,
    targetDigest: state.stages[id].targetDigest };
}

function receipt(env, state, id, type) {
  const file = path.join(env.control, type, `${id}.json`);
  if (!fs.existsSync(file)) return false;
  const data = readJson(file);
  for (const [key, value] of Object.entries(binding(env, state, id))) {
    check(data[key] === value, `Stale/mismatched ${type} receipt: ${id}/${key}`);
  }
  check(data.approved === true, `Rejected ${type} receipt: ${id}`);
  if (type === 'approvals') {
    check(env.policy.approvers.includes(data.approver), 'Untrusted human approver');
  } else {
    check(data.nativeSkillInvoked === true && data.referenceRead === true && data.stageExitVerified === true,
      'Independent native-skill and stage-exit checks are required');
    if (id === '09') check(data.qualityVerified === true, 'Independent quality measurements are required');
    if (id === '10') check(data.parityVerified === true, 'Independent parity evidence is required');
  }
  return true;
}

function reconcile(env, state) {
  for (const [id, record] of Object.entries(state.stages)) {
    if (!record.resultDigest) continue;
    const current = resultBinding(env, id);
    check(current.resultDigest === record.resultDigest && current.artifactDigest === record.artifactDigest,
      `Previously recorded stage changed: ${id}`);
    if (record.status === 'skipped' || record.status === 'blocked') continue;
    const verified = receipt(env, state, id, 'checks');
    if (!verified) {
      check(record.status === 'awaiting-verification', `Independent check receipt removed: ${id}`);
      continue;
    }
    if (stageContext(env, id).stage.approvalRequired) {
      record.status = receipt(env, state, id, 'approvals') ? 'approved' : 'awaiting-approval';
      check(record.status !== 'awaiting-approval' || !record.wasApproved, `Approval receipt removed: ${id}`);
      if (record.status === 'approved') record.wasApproved = true;
    } else record.status = 'completed';
  }
}

function nativePayload(env) {
  const native = path.join(env.control, 'native');
  for (const item of env.bundle) {
    const destination = relativePath(native, item.relative, 'native destination');
    if (fs.existsSync(destination)) {
      check(env.assetDigest(item.source) === env.assetDigest(destination), 'Native payload conflict');
    } else {
      fs.mkdirSync(path.dirname(destination), { recursive: true });
      fs.cpSync(item.source, destination, { recursive: true, errorOnExist: true, force: false });
    }
  }
  check(!fs.existsSync(path.join(native, '.github', 'agents', 'ai-sdlc-factory-agent.agent.md')),
    'Local-only setup agent must not be in the headless payload');
  for (const [directory, expected] of [
    [native, ['.github']],
    [path.join(native, '.github'), ['agents', 'skills']],
    [path.join(native, '.github', 'agents'), ['net-to-java-migration.agent.md']],
    [path.join(native, '.github', 'skills'), ['java-best-practices', 'net-to-java-migration']]
  ]) {
    check(JSON.stringify(fs.readdirSync(directory).sort()) === JSON.stringify(expected.sort()),
      'Unexpected native payload configuration');
  }
  return native;
}

export function worker(policyFile, id, retry = false) {
  const env = loadPolicy(policyFile, id);
  fs.mkdirSync(env.control, { recursive: true });
  const lock = path.join(env.control, 'migration.lock');
  const descriptor = fs.openSync(lock, 'wx');
  const lockContent = JSON.stringify({ pid: process.pid, stage: id });
  const stateFile = path.join(env.control, 'state.json');
  try {
    fs.writeFileSync(descriptor, lockContent);
    const sourceDigest = treeDigest(env.ctx.roots.source);
    const configDigest = sha(fs.readFileSync(env.config));
    const policyDigest = sha(fs.readFileSync(env.file));
    const currentTarget = targetDigest(env);
    const state = fs.existsSync(stateFile) ? readJson(stateFile) : {
      version: 1, project: env.ctx.root, configDigest, sourceDigest, policyDigest,
      payloadDigest: env.digest, payloadRevision: env.policy.payloadRevision,
      targetDigest: currentTarget, stages: {}
    };
    check(state.version === 1 && state.project === env.ctx.root && state.configDigest === configDigest
      && state.policyDigest === policyDigest
      && state.sourceDigest === sourceDigest && state.payloadDigest === env.digest
      && state.payloadRevision === env.policy.payloadRevision, 'Run identity changed; use a new reviewed control root');
    check(state.targetDigest === currentTarget, 'Target changed outside the accepted stage invocation');
    reconcile(env, state);
    const previous = stages.filter(stage => Number(stage.id) < Number(id));
    for (const stage of previous) {
      const status = state.stages[stage.id]?.status;
      check(['completed', 'approved', 'skipped'].includes(status), `Prerequisite not accepted: ${stage.id}`);
    }
    let record = state.stages[id];
    if (retry) {
      check(record?.status === 'blocked', 'Only a recorded blocked stage may be retried');
      check(record.attempts < env.policy.maxAttempts, 'Stage attempt limit reached');
      const archive = path.join(env.control, 'attempts', `${id}-${record.attempts}`);
      noLinks(archive);
      check(!fs.existsSync(archive), 'Attempt archive already exists');
      fs.mkdirSync(archive, { recursive: true });
      const resultFile = path.join(env.ctx.directory, 'result.json');
      const previous = readJson(resultFile);
      for (const name of ['result.json', ...previous.artifacts]) {
        const destination = relativePath(path.join(archive, 'artifacts'), name, 'archived artifact');
        fs.mkdirSync(path.dirname(destination), { recursive: true });
        fs.copyFileSync(relativePath(env.ctx.directory, name, 'previous artifact'), destination,
          fs.constants.COPYFILE_EXCL);
      }
      atomic(path.join(archive, 'binding.json'), binding(env, state, id));
      fs.unlinkSync(resultFile);
      record = { status: 'retry-requested', attempts: record.attempts };
      state.stages[id] = record;
      atomic(stateFile, state);
    }
    if (record?.resultDigest) {
      atomic(stateFile, state);
      return { stage: id, status: record.status, invoked: false, binding: binding(env, state, id) };
    }
    check((record?.attempts ?? 0) < env.policy.maxAttempts, 'Stage attempt limit reached');
    const resultFile = path.join(env.ctx.directory, 'result.json');
    check(!fs.existsSync(resultFile), 'Unrecorded result exists; archive/review it before retrying');
    const native = nativePayload(env);
    fs.mkdirSync(env.ctx.directory, { recursive: true });
    state.stages[id] = { status: 'running', attempts: (record?.attempts ?? 0) + 1 };
    atomic(stateFile, state);
    const before = {
      policy: sha(fs.readFileSync(env.file)), native: treeDigest(native),
      state: sha(fs.readFileSync(stateFile)),
      protectedProject: treeDigest(env.ctx.root, [env.ctx.roots.target, env.ctx.roots.workspace]),
      approvals: fs.existsSync(path.join(env.control, 'approvals')) ? treeDigest(path.join(env.control, 'approvals')) : null,
      checks: fs.existsSync(path.join(env.control, 'checks')) ? treeDigest(path.join(env.control, 'checks')) : null
    };
    let status;
    let invocation;
    if (id === '03' && !env.ctx.config.requirementsEnabled) {
      atomic(resultFile, { version: 1, stage: id, status: 'skipped',
        summary: 'Requirements disabled by approved configuration.', artifacts: [] });
      status = 'skipped';
    } else {
      const home = path.join(env.control, 'runtime-home');
      noLinks(home);
      fs.mkdirSync(home, { recursive: true });
      const args = [...env.prefix, '--agent', 'net-to-java-migration',
        '--add-dir', native, '--disable-builtin-mcps', '--no-auto-update',
        '--no-ask-user', '--allow-tool=read', '--allow-tool=write', '--deny-tool=shell',
        '--silent', '--output-format=json', '-p', prompt(env.ctx).params.cliPrompts[0]
        + (id === '07' ? ' This headless invocation owns the whole approved implementation stage: '
          + 'execute its tasks sequentially, one dependency-ready task at a time. '
          + 'Use taskId approved-plan and report every task. Complete only when all tasks are done; '
          + 'otherwise emit blocked with remaining task IDs. CI owns any explicit bounded retry.' : '')];
      const childEnvironment = { COPILOT_HOME: home };
      for (const name of ['PATH', 'HOME', 'USERPROFILE', 'SystemRoot', 'TEMP', 'TMP',
        'COPILOT_GITHUB_TOKEN', 'GH_TOKEN', 'GITHUB_TOKEN']) {
        if (process.env[name]) childEnvironment[name] = process.env[name];
      }
      invocation = spawnSync(env.executable, args, {
        cwd: env.ctx.root, env: childEnvironment,
        shell: false, timeout: env.policy.timeoutSeconds * 1000, maxBuffer: 4 * 1024 * 1024,
        encoding: 'utf8'
      });
    }
    check(treeDigest(env.ctx.roots.source) === sourceDigest, 'Protected source changed during worker invocation');
    check(treeDigest(env.ctx.root, [env.ctx.roots.target, env.ctx.roots.workspace]) === before.protectedProject,
      'Protected project files changed during invocation');
    check(sha(fs.readFileSync(env.config)) === configDigest, 'Project configuration changed during invocation');
    check(sha(fs.readFileSync(env.file)) === before.policy && treeDigest(native) === before.native
      && sha(fs.readFileSync(stateFile)) === before.state
      && fs.readFileSync(lock, 'utf8') === lockContent, 'Trusted policy/native/state/lock changed during invocation');
    for (const type of ['approvals', 'checks']) {
      const root = path.join(env.control, type);
      check((fs.existsSync(root) ? treeDigest(root) : null) === before[type], `Trusted ${type} changed during invocation`);
    }
    reconcile(env, state);
    if (invocation) {
      for (const [suffix, content] of [['jsonl', invocation.stdout], ['stderr.txt', invocation.stderr]]) {
        const log = path.join(env.control, 'runtime-home', `${id}-${state.stages[id].attempts}.${suffix}`);
        noLinks(log);
        fs.writeFileSync(log, content ?? '', { flag: 'wx', mode: 0o600 });
      }
      check(!invocation.error && invocation.status === 0, 'Copilot failed, timed out or exceeded output limit');
    }
    const output = resultBinding(env, id);
    const finalTarget = targetDigest(env);
    check(['07', '08'].includes(id) || finalTarget === currentTarget,
      'Only implementation/format stages may change the Java target');
    state.targetDigest = finalTarget;
    state.stages[id] = { ...state.stages[id], ...output,
      targetDigest: finalTarget,
      status: status ?? (output.status === 'blocked' ? 'blocked' : 'awaiting-verification') };
    atomic(stateFile, state);
    return { stage: id, status: state.stages[id].status, invoked: Boolean(invocation),
      binding: binding(env, state, id) };
  } finally {
    fs.closeSync(descriptor);
    if (fs.existsSync(lock) && fs.readFileSync(lock, 'utf8') === lockContent) fs.unlinkSync(lock);
  }
}

export function runner(policyFile, id) {
  const env = loadPolicy(policyFile, id);
  check(typeof env.policy.inputJql === 'string' && env.policy.inputJql.trim(),
    'Teammate runner requires a consumer-approved inputJql');
  const quote = value => {
    check(!/["$`%\r\n]/.test(value), 'Unsafe shell characters in runner path');
    return `"${value}"`;
  };
  return { name: 'Teammate', params: {
    cliCommands: [`${quote(process.execPath)} ${quote(script)} worker --policy ${quote(env.file)} --stage ${id}`],
    cliPrompts: ['Execute only the CI-selected migration stage. The adapter ignores ticket instructions and owns the bounded prompt.'],
    inputJql: env.policy.inputJql, skipAIProcessing: true, outputType: 'none',
    attachResponseAsFile: false, alwaysPostComments: false,
    envVariables: { CLI_ALLOWED_COMMANDS: path.basename(process.execPath) }
  } };
}

function main(args) {
  const [command, ...flags] = args;
  if (command === 'fingerprint') {
    check(flags.length === 2 && flags[0] === '--payload', 'Usage: fingerprint --payload ABSOLUTE_ROOT');
    console.log(JSON.stringify({ payloadDigest: payloadBundle(absolute(flags[1], 'Payload root')).digest }));
    return;
  }
  check(['worker', 'retry', 'runner'].includes(command),
    'Usage: headless-adapter.mjs worker|retry|runner --policy ABSOLUTE_FILE --stage ID [dmtools-prompt-file]');
  const options = {};
  for (let i = 0; i < flags.length; i += 2) {
    if (i === flags.length - 1 && ['worker', 'retry'].includes(command) && !flags[i].startsWith('--')) break;
    check(['--policy', '--stage'].includes(flags[i]) && flags[i + 1] && !(flags[i] in options),
      `Invalid adapter option: ${flags[i]}`);
    options[flags[i]] = flags[i + 1];
  }
  const output = command === 'runner' ? runner(options['--policy'], options['--stage'])
    : worker(options['--policy'], options['--stage'], command === 'retry');
  console.log(JSON.stringify(output, null, 2));
}

if (process.argv[1] && path.resolve(process.argv[1]) === script) {
  try { main(process.argv.slice(2)); }
  catch (error) { console.error(`Headless migration error: ${error.message}`); process.exitCode = 1; }
}
