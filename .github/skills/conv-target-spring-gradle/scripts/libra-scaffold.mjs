#!/usr/bin/env node
// Generates the Spring Boot skeleton with BAWAG's libra-gradle-archetypes and copies the result into the target.
// Behaviour follows references/libra-spec.md (summary: references/libra.md). No dependencies.
//
//   node libra-scaffold.mjs --name <domain>-<service> --domain <d> --service-type business|core \
//        --target <dir> [--include id,id] [--version v] [--group g] [--repo url] [--ref ref] [--gradle bin] [--keep]
//
// Prints one JSON object on stdout.
// Exit codes: 0 generated, verified and copied; 1 bad input or verification failure; 2 blocked (Gradle or mirror
// unavailable, generate failed: report it, do not fall back); 3 archetype repository not accessible (fall back).
import { spawnSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

export const DEFAULT_REPO = 'https://github.com/bawaggroup/libra-gradle-archetypes.git'
export const REVIEWED_COMMIT = 'f69a6b004df9a31fd8046d2d54a508f26c760cc7'
export const DEFAULT_GROUP = 'com.bawagpsk.msa'
export const EXTENSIONS = ['lucy', 'lucy-database', 'lucy-allegro', 'craftsmen-allegro', 'craftsmen-database']
export const SERVICE_TYPES = ['business', 'core']

const JAVA_KEYWORDS = new Set(
  ('abstract assert boolean break byte case catch char class const continue default do double else enum extends ' +
    'final finally float for goto if implements import instanceof int interface long native new package private ' +
    'protected public return short static strictfp super switch synchronized this throw throws transient try void ' +
    'volatile while true false null var record yield').split(' '),
)
const SEGMENT = /^[a-z][a-z0-9]*$/
const SKIP_DIRS = new Set(['.git', '.gradle', 'build', 'node_modules'])
const TOKEN = /@[A-Za-z][A-Za-z0-9_]*@/g
// A user or password key (name ends in user, username, pass, password, passwd) assigned a quoted literal without
// `$` interpolation and without an `?:` fallback, at the start of a line or after whitespace, `{`, `;` or `(`.
const CREDENTIAL = /(^|[\s{;(])([\w.]*(?:user(?:name)?|pass(?:word|wd)?))(\s*=\s*|\s+)(['"])[^'"$]+\4(?!\s*\?:)/gi

/** Package suffix the generator derives: everything after the first hyphen, hyphens removed. */
export function packageSuffix(name) {
  return name.slice(name.indexOf('-') + 1).replace(/-/g, '')
}

function segmentError(label, value) {
  if (!SEGMENT.test(value)) return `${label} "${value}" is not a lowercase Java package segment`
  if (JAVA_KEYWORDS.has(value)) return `${label} "${value}" is a Java keyword and cannot be a package segment`
  return null
}

/** Validates archetype inputs. Returns { errors, warnings, values }. */
export function validateInputs(input) {
  const errors = []
  const warnings = []
  const name = input.name ?? ''
  const domain = input.domain ?? ''
  const serviceType = input.serviceType ?? ''
  const group = input.group || DEFAULT_GROUP
  const version = input.version || '1.0-SNAPSHOT'
  const includeText = input.include ?? ''

  if (!/^[a-z][a-z0-9]*(-[a-z0-9]+)+$/.test(name)) {
    errors.push(`name "${name}" must be <domain>-<service>: lowercase words separated by hyphens`)
  } else {
    const suffixError = segmentError('package suffix derived from name', packageSuffix(name))
    if (suffixError) errors.push(suffixError)
    if (domain && !name.startsWith(`${domain}-`)) warnings.push(`name "${name}" does not start with "${domain}-"`)
  }
  if (!domain) errors.push('domain is required')
  else {
    const domainError = segmentError('domain', domain)
    if (domainError) errors.push(domainError)
  }
  if (!SERVICE_TYPES.includes(serviceType)) {
    errors.push(`serviceType "${serviceType}" must be exactly one of ${SERVICE_TYPES.join(', ')} (case-sensitive)`)
  }
  if (/\s/.test(version)) errors.push('version must not contain whitespace')
  if (!/^[a-z][a-z0-9]*(\.[a-z][a-z0-9]*)+$/.test(group)) errors.push(`group "${group}" is not a Java package name`)
  else if (group !== DEFAULT_GROUP) {
    warnings.push(`group is not ${DEFAULT_GROUP}; extension copy destinations are hard-coded to ${DEFAULT_GROUP}`)
  }

  let include = []
  if (/\s/.test(includeText)) errors.push('include must not contain whitespace (the generator does not trim)')
  else if (includeText !== '') {
    include = includeText.split(',')
    for (const id of include) {
      if (!EXTENSIONS.includes(id)) errors.push(`unknown extension "${id}"; known: ${EXTENSIONS.join(', ')}`)
    }
    for (const id of include) {
      if (['lucy-database', 'lucy-allegro'].includes(id) && !include.includes('lucy')) {
        warnings.push(`${id} should be selected together with lucy`)
      }
      if (id.startsWith('craftsmen-')) {
        warnings.push(`${id}: its Java templates are not under logic/main, so the generator does not copy them`)
      }
    }
  }
  return { errors, warnings, values: { name, domain, serviceType, group, version, include } }
}

/** Sets the six systemProp keys in a gradle.properties text, keeping every other line. */
export function renderProperties(existing, values) {
  const wanted = {
    group: values.group,
    domain: values.domain,
    name: values.name,
    version: values.version,
    serviceType: values.serviceType,
    include: values.include.join(','),
  }
  const eol = existing.includes('\r\n') ? '\r\n' : '\n'
  const lines = existing === '' ? [] : existing.split(/\r?\n/)
  if (lines.length && lines[lines.length - 1] === '') lines.pop()
  const done = new Set()
  const out = lines.map((line) => {
    const match = /^\s*systemProp\.(\w+)\s*[=:]/.exec(line)
    if (match && match[1] in wanted && !done.has(match[1])) {
      done.add(match[1])
      return `systemProp.${match[1]}=${wanted[match[1]]}`
    }
    return match && match[1] in wanted ? null : line
  })
  const kept = out.filter((line) => line !== null)
  for (const key of Object.keys(wanted)) if (!done.has(key)) kept.push(`systemProp.${key}=${wanted[key]}`)
  return kept.join(eol) + eol
}

function walk(dir, visit) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.isDirectory()) {
      if (!SKIP_DIRS.has(entry.name)) walk(path.join(dir, entry.name), visit)
    } else if (entry.isFile()) visit(path.join(dir, entry.name))
  }
}

function readText(file) {
  const buffer = fs.readFileSync(file)
  if (buffer.length > 2 * 1024 * 1024 || buffer.subarray(0, 8000).includes(0)) return null
  return buffer.toString('utf8')
}

/** Unresolved archetype tokens such as @serviceName@. Spring placeholders like ${...} are not tokens. */
export function findUnresolvedTokens(root) {
  const found = []
  walk(root, (file) => {
    const text = readText(file)
    if (text === null) return
    text.split(/\r?\n/).forEach((line, index) => {
      for (const token of line.match(TOKEN) ?? []) {
        found.push({ file: path.relative(root, file), line: index + 1, token })
      }
    })
  })
  return found
}

/** Replaces literal user and password values in a Gradle script with environment lookups. */
export function scrubGradle(text) {
  const changes = []
  const lines = text.split('\n').map((line, index) => {
    if (/^\s*(\/\/|\*|\/\*)/.test(line)) return line
    return line.replace(CREDENTIAL, (_match, lead, key, separator) => {
      const variable = /user/i.test(key) ? 'NEXUS_USER' : 'NEXUS_PASSWORD'
      const lookup = `System.getenv('${variable}') ?: ''`
      changes.push({ line: index + 1, key, env: variable })
      return separator.includes('=') ? `${lead}${key}${separator}${lookup}` : `${lead}${key}(${lookup})`
    })
  })
  return { text: lines.join('\n'), changes }
}

/** Replaces a literal spring.cloud.config.token with a placeholder. Tracks the YAML key path by indentation. */
export function scrubYamlToken(text) {
  const changes = []
  let stack = []
  const lines = text.split('\n').map((line, index) => {
    if (/^---/.test(line)) stack = []
    const match = /^(\s*)([A-Za-z0-9_.-]+):(\s*)(.*?)(\r?)$/.exec(line)
    if (!match) return line
    const [, indent, key, gap, value, cr] = match
    while (stack.length && stack[stack.length - 1].indent >= indent.length) stack.pop()
    stack.push({ indent: indent.length, key })
    const keyPath = stack.map((item) => item.key).join('.')
    if (!/(^|\.)cloud\.config\.token$/.test(keyPath)) return line
    const literal = value.replace(/\s+#.*$/, '').trim()
    if (literal === '' || literal.startsWith('${')) return line
    changes.push({ line: index + 1, key: keyPath, env: 'CONFIG_SERVER_TOKEN' })
    return `${indent}${key}:${gap || ' '}\${CONFIG_SERVER_TOKEN:}${cr}`
  })
  return { text: lines.join('\n'), changes }
}

/** Scrubs build.config.gradle and the config-server token. Review-only warnings for other Gradle files. */
export function scrubSecrets(root) {
  const changed = []
  const warnings = []
  const apply = (file, scrub) => {
    const result = scrub(fs.readFileSync(file, 'utf8'))
    if (result.changes.length) fs.writeFileSync(file, result.text)
    return result.changes.map((change) => ({ file: path.relative(root, file), ...change }))
  }
  const buildConfig = path.join(root, 'build.config.gradle')
  if (fs.existsSync(buildConfig)) changed.push(...apply(buildConfig, scrubGradle))
  for (const name of ['build.gradle', 'settings.gradle']) {
    const file = path.join(root, name)
    if (fs.existsSync(file) && scrubGradle(fs.readFileSync(file, 'utf8')).changes.length) {
      warnings.push(`${name} contains literal user or password values; review them before building`)
    }
  }
  const resources = path.join(root, 'src')
  if (fs.existsSync(resources)) {
    walk(resources, (file) => {
      if (/^(bootstrap|application)[\w-]*\.ya?ml$/.test(path.basename(file))) changed.push(...apply(file, scrubYamlToken))
    })
  }
  const residual = []
  if (fs.existsSync(buildConfig) && scrubGradle(fs.readFileSync(buildConfig, 'utf8')).changes.length) {
    residual.push('build.config.gradle')
  }
  return { changed, warnings, residual }
}

function listFiles(root, predicate) {
  const out = []
  if (fs.existsSync(root)) walk(root, (file) => predicate(file) && out.push(file))
  return out
}

/** Checks the generated application root. Returns { problems, warnings }. */
export function verifyGenerated(root, values) {
  const problems = []
  const warnings = []
  const { name, domain, group, include } = values
  const suffix = packageSuffix(name)
  const required = [
    `contract/${name}-contract.yaml`,
    'settings.gradle',
    'build.gradle',
    'build.config.gradle',
    'gradlew',
    'gradle/wrapper/gradle-wrapper.properties',
    'Dockerfile',
    'Jenkinsfile',
  ]
  for (const rel of required) if (!fs.existsSync(path.join(root, rel))) problems.push(`missing ${rel}`)
  const settings = path.join(root, 'settings.gradle')
  if (fs.existsSync(settings) && !fs.readFileSync(settings, 'utf8').includes(name)) {
    problems.push(`settings.gradle does not name the project "${name}"`)
  }
  if (!fs.existsSync(path.join(root, 'src/main/resources/bootstrap.yaml'))) warnings.push('missing src/main/resources/bootstrap.yaml')

  const packageDir = path.join(root, 'src/main/java', ...group.split('.'), domain, suffix)
  const javaFiles = listFiles(packageDir, (file) => file.endsWith('.java'))
  const entry = javaFiles.some((file) => fs.readFileSync(file, 'utf8').includes('@SpringBootApplication'))
  if (!entry) problems.push(`no @SpringBootApplication class under ${path.relative(root, packageDir)}`)

  const sources = listFiles(path.join(root, 'src'), () => true)
  for (const id of include) {
    if (id.startsWith('lucy') && javaFiles.length < 2) warnings.push(`${id}: no extension Java code found next to the entry point`)
    if (id.includes('database') && !sources.some((file) => file.endsWith('.sql'))) {
      warnings.push(`${id}: no migration (.sql) file found`)
    }
    if (id.includes('allegro')) {
      const mentioned = sources.some((file) => /allegro/i.test(readText(file) ?? '') || /allegro/i.test(file))
      if (!mentioned) warnings.push(`${id}: nothing under src mentions allegro`)
    }
  }
  for (const hit of findUnresolvedTokens(root).slice(0, 50)) {
    problems.push(`unresolved archetype token ${hit.token} at ${hit.file}:${hit.line}`)
  }
  return { problems, warnings }
}

/** git config passed through the environment so a GitHub token never appears in a URL, argument or log. */
export function gitAuthEnv(repo, env) {
  const token = env.GH_TOKEN || env.GITHUB_TOKEN
  if (!token || !/^https:\/\/github\.com\//.test(repo)) return {}
  const basic = Buffer.from(`x-access-token:${token}`).toString('base64')
  return {
    GIT_CONFIG_COUNT: '1',
    GIT_CONFIG_KEY_0: 'http.https://github.com/.extraheader',
    GIT_CONFIG_VALUE_0: `Authorization: basic ${basic}`,
  }
}

/** Hides credentials embedded in URLs and keeps the output short. */
export function sanitize(text, limit = 600) {
  const clean = String(text ?? '').replace(/(\w+:\/\/)[^/@\s]+@/g, '$1***@').trim()
  return clean.length > limit ? clean.slice(-limit) : clean
}

// A host that silently drops packets must end in "not accessible", not in a stalled stage.
export const CLONE_TIMEOUT_MS = Number(process.env.LIBRA_CLONE_TIMEOUT_MS) || 60_000
export const GENERATE_TIMEOUT_MS = Number(process.env.LIBRA_GENERATE_TIMEOUT_MS) || 15 * 60_000

export function defaultRunner(command, args, options = {}) {
  const result = spawnSync(command, args, {
    encoding: 'utf8',
    cwd: options.cwd,
    env: options.env ?? process.env,
    timeout: options.timeout,
    killSignal: 'SIGKILL',
  })
  return { status: result.status, stdout: result.stdout ?? '', stderr: result.stderr ?? '', error: result.error ?? null }
}

function failed(result) {
  return result.error !== null || result.status !== 0
}

/** Runs the whole flow. Returns { code, result }. `deps.run` and `deps.mkdtemp` are injectable for tests. */
export function execute(options, deps = {}) {
  const run = deps.run ?? defaultRunner
  const mkdtemp = deps.mkdtemp ?? (() => fs.mkdtempSync(path.join(os.tmpdir(), 'libra-archetype-')))
  const { errors, warnings, values } = validateInputs(options)
  if (!options.target) errors.push('target is required')
  if (errors.length) return { code: 1, result: { status: 'invalid', errors, warnings } }
  if (fs.existsSync(options.target) && fs.readdirSync(options.target).length > 0) {
    return { code: 1, result: { status: 'invalid', errors: [`target ${options.target} is not empty`], warnings } }
  }

  const repo = options.repo || DEFAULT_REPO
  const ref = options.ref || 'master'
  const workdir = mkdtemp()
  const checkout = path.join(workdir, 'archetype')
  const base = { name: values.name, warnings }
  const finish = (code, result) => {
    if (!options.keep) fs.rmSync(workdir, { recursive: true, force: true })
    else result.kept_at = checkout
    return { code, result: { ...base, ...result } }
  }

  const env = deps.env ?? process.env
  const noPrompt = { ...env, GIT_TERMINAL_PROMPT: '0', ...gitAuthEnv(repo, env) }
  const clone = run('git', ['clone', '--depth', '1', '--branch', ref, repo, checkout], {
    env: noPrompt,
    timeout: CLONE_TIMEOUT_MS,
  })
  if (failed(clone)) {
    const reason = sanitize(clone.error ? clone.error.message : clone.stderr)
    return finish(3, { status: 'repo_inaccessible', repo: sanitize(repo), reason })
  }
  const head = run('git', ['rev-parse', 'HEAD'], { cwd: checkout })
  const commit = head.stdout.trim()
  if (commit !== REVIEWED_COMMIT) warnings.push(`archetype commit ${commit.slice(0, 7)} differs from the reviewed ${REVIEWED_COMMIT.slice(0, 7)}`)

  const propertiesFile = path.join(checkout, 'gradle.properties')
  const existing = fs.existsSync(propertiesFile) ? fs.readFileSync(propertiesFile, 'utf8') : ''
  fs.writeFileSync(propertiesFile, renderProperties(existing, values))

  const gradle = options.gradle || process.env.GRADLE_BIN || 'gradle'
  const generate = run(gradle, ['--no-daemon', 'generate'], { cwd: checkout, timeout: GENERATE_TIMEOUT_MS })
  if (failed(generate)) {
    const reason = sanitize(generate.error ? generate.error.message : `${generate.stderr}\n${generate.stdout}`)
    return finish(2, { status: 'blocked', commit, reason })
  }

  const root = path.join(checkout, 'generated', values.name)
  if (!fs.existsSync(root)) {
    return finish(1, { status: 'verification_failed', commit, problems: [`generate did not produce generated/${values.name}`] })
  }
  const verification = verifyGenerated(root, values)
  warnings.push(...verification.warnings)
  if (verification.problems.length) return finish(1, { status: 'verification_failed', commit, problems: verification.problems })

  const scrub = scrubSecrets(root)
  warnings.push(...scrub.warnings)
  if (scrub.residual.length) {
    return finish(1, { status: 'verification_failed', commit, problems: scrub.residual.map((file) => `literal credentials remain in ${file}`) })
  }

  fs.mkdirSync(options.target, { recursive: true })
  fs.cpSync(root, options.target, { recursive: true })
  return finish(0, {
    status: 'generated',
    commit,
    package: `${values.group}.${values.domain}.${packageSuffix(values.name)}`,
    target: options.target,
    changed: scrub.changed,
  })
}

const FLAGS = {
  '--name': 'name',
  '--domain': 'domain',
  '--service-type': 'serviceType',
  '--version': 'version',
  '--include': 'include',
  '--group': 'group',
  '--target': 'target',
  '--repo': 'repo',
  '--ref': 'ref',
  '--gradle': 'gradle',
}

export function parseArgs(argv) {
  const options = {}
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i]
    if (arg === '--keep') options.keep = true
    else if (arg in FLAGS && i + 1 < argv.length) options[FLAGS[arg]] = argv[(i += 1)]
    else return { error: `unknown or incomplete argument ${arg}` }
  }
  return { options }
}

export function main(argv, deps = {}) {
  const parsed = parseArgs(argv)
  if (parsed.error) {
    console.error(parsed.error)
    return 1
  }
  const { code, result } = execute(parsed.options, deps)
  console.log(JSON.stringify(result, null, 2))
  return code
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exitCode = main(process.argv.slice(2))
}
