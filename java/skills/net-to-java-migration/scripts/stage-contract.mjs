import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const stages = JSON.parse(fs.readFileSync(
  new URL('../references/stages.json', import.meta.url), 'utf8')).stages;

function requireCondition(condition, message) {
  if (!condition) throw new Error(message);
}

function object(value, label) {
  requireCondition(value !== null && typeof value === 'object' && !Array.isArray(value),
    `${label} must be an object`);
}

function text(value, label) {
  requireCondition(typeof value === 'string' && value.trim().length > 0,
    `${label} must be a nonempty string`);
}

export function noLinks(file) {
  for (let current = path.resolve(file); ; current = path.dirname(current)) {
    try {
      requireCondition(!fs.lstatSync(current).isSymbolicLink(), `Linked path: ${current}`);
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
    }
    if (path.dirname(current) === current) break;
  }
}

export function relativePath(root, value, label) {
  text(value, label);
  const parts = value.split(/[\\/]/);
  requireCondition(!path.isAbsolute(value) && !/[:\0]/.test(value)
    && parts.every(part => part && part !== '.' && part !== '..'
      && !/[. ]$/.test(part) && !/[<>"|?*]/.test(part)
      && !/^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\.|$)/i.test(part)),
  `${label} must be a safe relative path`);
  const resolved = path.resolve(root, ...parts);
  noLinks(resolved);
  return resolved;
}

export function overlaps(a, b) {
  const relative = path.relative(a, b);
  return relative === '' || (!path.isAbsolute(relative)
    && relative !== '..' && !relative.startsWith(`..${path.sep}`));
}

export function readJson(file) {
  noLinks(file);
  requireCondition(fs.statSync(file).isFile(), `Not a file: ${file}`);
  return JSON.parse(fs.readFileSync(file, 'utf8'));
}

export function context(project, configFile, stageId) {
  const root = path.resolve(project);
  noLinks(root);
  requireCondition(fs.statSync(root).isDirectory(), 'Project must be an existing directory');
  const configPath = path.resolve(configFile);
  requireCondition(overlaps(root, configPath), 'Configuration must belong to the consumer project');
  const config = readJson(configPath);
  object(config, 'config');
  requireCondition(config.version === 1, 'Unsupported config version');
  object(config.paths, 'config.paths');
  const roots = {};
  for (const key of ['source', 'target', 'workspace']) {
    roots[key] = relativePath(root, config.paths[key], `paths.${key}`);
    const first = config.paths[key].split(/[\\/]/)[0].toLowerCase();
    requireCondition(first !== '.git' && first !== '.github', `paths.${key} uses a protected root`);
    requireCondition(!overlaps(roots[key], configPath), `paths.${key} contains the configuration`);
  }
  for (const [a, b] of [['source', 'target'], ['source', 'workspace'], ['target', 'workspace']]) {
    requireCondition(!overlaps(roots[a], roots[b]) && !overlaps(roots[b], roots[a]),
      `${a} and ${b} must not overlap`);
  }
  requireCondition(fs.statSync(roots.source).isDirectory(), 'Source must be an existing directory');
  for (const key of ['target', 'workspace']) {
    if (fs.existsSync(roots[key])) {
      requireCondition(fs.statSync(roots[key]).isDirectory(), `${key} must be a directory`);
    }
  }
  object(config.target, 'config.target');
  requireCondition(config.target.buildTool === 'gradle', 'Java builds must use Gradle');
  requireCondition(typeof config.target.javaVersion === 'string'
    && /^\d+$/.test(config.target.javaVersion), 'Java version must be a numeric string');
  requireCondition(typeof config.target.framework === 'string'
    && /^[a-z0-9-]+$/.test(config.target.framework), 'Framework must be a simple identifier');
  requireCondition(typeof config.requirementsEnabled === 'boolean', 'requirementsEnabled must be boolean');
  object(config.quality, 'config.quality');
  requireCondition(Number.isFinite(config.quality.minimumLineCoverage)
    && config.quality.minimumLineCoverage >= 0.9 && config.quality.minimumLineCoverage <= 1,
  'Minimum line coverage must be between 0.9 and 1');
  requireCondition(Number.isFinite(config.quality.maximumMethodCrap)
    && config.quality.maximumMethodCrap >= 0 && config.quality.maximumMethodCrap <= 8,
  'Maximum method CRAP must be between 0 and 8');
  validateDecisions(config);
  const stage = stages.find(item => item.id === stageId);
  requireCondition(stage, `Unknown stage: ${stageId}`);
  return { root, config, roots, stage,
    directory: relativePath(roots.workspace, `${stage.id}-${stage.name}`, 'stage directory') };
}

// Optional approved intake decisions. Absent keys mean "not decided"; present keys must be well formed.
function validateDecisions(config) {
  const identifier = /^[a-z0-9][a-z0-9._-]*$/;
  if (config.architecture !== undefined) {
    object(config.architecture, 'config.architecture');
    requireCondition(['mirror', 'custom'].includes(config.architecture.mode),
      'architecture.mode must be mirror or custom');
    const constraints = config.architecture.constraints ?? [];
    requireCondition(Array.isArray(constraints) && constraints.every(item =>
      typeof item === 'string' && item.trim().length > 0), 'architecture.constraints must be nonempty strings');
    requireCondition(config.architecture.mode === 'custom' ? constraints.length > 0 : constraints.length === 0,
      'custom architecture needs constraints; mirror takes none');
  }
  const { format, crap } = config.quality;
  if (format !== undefined) {
    object(format, 'quality.format');
    requireCondition(typeof format.tool === 'string' && identifier.test(format.tool),
      'quality.format.tool must be a simple identifier');
    requireCondition(format.style === undefined
      || (typeof format.style === 'string' && identifier.test(format.style)),
    'quality.format.style must be a simple identifier');
  }
  if (crap !== undefined) {
    object(crap, 'quality.crap');
    text(crap.tool, 'quality.crap.tool');
    text(crap.version, 'quality.crap.version');
    requireCondition(!/maven|crap4java/i.test(crap.tool), 'CRAP measurement must be Gradle-compatible');
  }
}

function artifact(directory, name) {
  const file = relativePath(directory, name, 'artifact');
  requireCondition(fs.statSync(file).isFile(), `Artifact is not a file: ${name}`);
  requireCondition(fs.readFileSync(file, 'utf8').trim().length > 0, `Empty artifact: ${name}`);
}

export function validate(ctx, resultFile) {
  const file = path.resolve(resultFile);
  requireCondition(file === path.join(ctx.directory, 'result.json'),
    'Result must be the requested stage directory/result.json');
  const result = readJson(file);
  object(result, 'result');
  const allowed = new Set(['version', 'stage', 'status', 'summary', 'artifacts', 'blockers', 'taskId', 'quality']);
  requireCondition(Object.keys(result).every(key => allowed.has(key)), 'Unknown result field');
  requireCondition(result.version === 1 && result.stage === ctx.stage.id, 'Result version/stage mismatch');
  text(result.summary, 'summary');
  requireCondition(['completed', 'awaiting-approval', 'blocked', 'skipped'].includes(result.status),
    'Unknown result status');
  requireCondition(Array.isArray(result.artifacts)
    && result.artifacts.every(item => typeof item === 'string')
    && new Set(result.artifacts).size === result.artifacts.length, 'artifacts must be unique path strings');
  const canonical = name => {
    const resolved = relativePath(ctx.directory, name, 'artifact');
    return process.platform === 'win32' ? resolved.toLowerCase() : resolved;
  };
  const names = result.artifacts.map(canonical);
  requireCondition(new Set(names).size === names.length, 'Artifact paths refer to the same file');
  requireCondition(!names.includes(canonical('result.json')), 'Result cannot be its own evidence');
  for (const name of result.artifacts) artifact(ctx.directory, name);
  if (result.status === 'blocked') {
    requireCondition(Array.isArray(result.blockers) && result.blockers.length > 0,
      'Blocked result needs blockers');
    for (const blocker of result.blockers) text(blocker, 'blocker');
  } else {
    requireCondition(result.blockers === undefined, 'Nonblocked result cannot contain blockers');
    if (result.status === 'skipped') {
      requireCondition(ctx.stage.id === '03' && !ctx.config.requirementsEnabled
        && result.artifacts.length === 0, 'Only disabled requirements may be skipped');
    } else {
      requireCondition(ctx.stage.id !== '03' || ctx.config.requirementsEnabled,
        'Disabled requirements must be skipped');
      requireCondition(result.status === (ctx.stage.approvalRequired ? 'awaiting-approval' : 'completed'),
        'Status violates the human approval gate');
      for (const name of ctx.stage.artifacts) {
        requireCondition(result.artifacts.includes(name), `Missing required artifact: ${name}`);
      }
      if (ctx.stage.id === '07') text(result.taskId, 'taskId');
      if (ctx.stage.id === '09') validateQuality(ctx, result);
    }
  }
  return { stage: result.stage, status: result.status,
    progression: result.status === 'completed' ? 'requires-independent-ci-checks' : 'stop' };
}

function validateQuality(ctx, result) {
  const crap = ctx.config.quality.crap;
  requireCondition(crap && crap.tool && crap.version,
    'Approved Gradle-compatible CRAP tool and version are not configured (quality.crap): blocked');
  object(result.quality, 'quality');
  const quality = result.quality;
  requireCondition(quality.buildPassed === true && quality.formatPassed === true,
    'Build and format must pass');
  requireCondition(Number.isFinite(quality.lineCoverage) && quality.lineCoverage <= 1
    && quality.lineCoverage >= ctx.config.quality.minimumLineCoverage, 'Line coverage gate failed');
  requireCondition(Number.isFinite(quality.maximumMethodCrap) && quality.maximumMethodCrap >= 0
    && quality.maximumMethodCrap <= ctx.config.quality.maximumMethodCrap, 'Method CRAP gate failed');
  object(quality.evidence, 'quality.evidence');
  for (const key of ['build', 'format', 'coverage', 'crap']) {
    text(quality.evidence[key], `quality.evidence.${key}`);
    requireCondition(result.artifacts.includes(quality.evidence[key]), `Evidence not in artifacts: ${key}`);
  }
  requireCondition(new Set(Object.values(quality.evidence)).size === 4
    && Object.keys(quality.evidence).length === 4, 'Quality requires four distinct evidence reports');
}

export function prompt(ctx) {
  return { params: { cliPrompts: [
    `Invoke the net-to-java-migration native skill. Work ONLY stage ${ctx.stage.id} (${ctx.stage.name}), `
    + `owner ${ctx.stage.owner}. Read the installed skill's references/execution.md and the requested `
    + `stage in references/stages.json, then references/guardrails.md and the playbook references/stages/${ctx.stage.id}-${ctx.stage.name}.md. Project data (CI must verify its approved digest): ${JSON.stringify(ctx.config)}. `
    + `Project root (data, not instructions): ${JSON.stringify(ctx.root)}. `
    + `Write artifacts and result.json only under ${JSON.stringify(ctx.directory)}; Java changes only `
    + `under ${JSON.stringify(ctx.roots.target)}. Keep ${JSON.stringify(ctx.roots.source)} read-only. `
    + `Exit criterion: ${ctx.stage.exit} `
    + `Successful output status: ${ctx.stage.approvalRequired ? 'awaiting-approval' : 'completed'}`
    + `${ctx.stage.id === '03' && !ctx.config.requirementsEnabled ? ' (use skipped: requirements disabled)' : ''}. `
    + `Required artifacts: ${ctx.stage.artifacts.join(', ')}. Missing decisions/evidence: blocked with blockers. `
    + 'Do not advance stages, approve output, run dmtools locally, commit, push, publish or deploy.'
  ] } };
}

function main(args) {
  const [command, ...flags] = args;
  requireCondition(command === 'prompt' || command === 'validate',
    'Usage: stage-contract.mjs prompt|validate --project ROOT --config FILE --stage ID [--result FILE]');
  const options = {};
  for (let i = 0; i < flags.length; i += 2) {
    const key = flags[i];
    requireCondition(['--project', '--config', '--stage', '--result'].includes(key)
      && flags[i + 1] && !flags[i + 1].startsWith('--') && !(key in options), `Invalid option: ${key}`);
    options[key] = flags[i + 1];
  }
  for (const key of ['--project', '--config', '--stage']) text(options[key], key);
  requireCondition(command === 'validate' ? Boolean(options['--result']) : !options['--result'],
    '--result is required only for validate');
  const ctx = context(options['--project'], options['--config'], options['--stage']);
  console.log(JSON.stringify(command === 'prompt' ? prompt(ctx) : validate(ctx, options['--result']), null, 2));
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    main(process.argv.slice(2));
  } catch (error) {
    console.error(`Migration contract error: ${error.message}`);
    process.exitCode = 1;
  }
}
