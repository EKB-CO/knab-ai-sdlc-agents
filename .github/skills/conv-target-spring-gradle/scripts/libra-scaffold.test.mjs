import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'

import {
  CLONE_TIMEOUT_MS,
  EXTENSIONS,
  GENERATE_TIMEOUT_MS,
  REVIEWED_COMMIT,
  execute,
  findUnresolvedTokens,
  gitAuthEnv,
  main,
  packageSuffix,
  parseArgs,
  renderProperties,
  sanitize,
  scrubGradle,
  scrubYamlToken,
  validateInputs,
} from './libra-scaffold.mjs'

const good = { name: 'lucy-payments', domain: 'lucy', serviceType: 'business', include: 'lucy', target: '' }

function tmp() {
  return fs.mkdtempSync(path.join(os.tmpdir(), 'libra-test-'))
}

function write(root, rel, text) {
  fs.mkdirSync(path.dirname(path.join(root, rel)), { recursive: true })
  fs.writeFileSync(path.join(root, rel), text)
}

/** Builds what the archetype would put under generated/<name>/. Options break one thing at a time. */
function generatedTree(root, name, domain, flaws = {}) {
  const suffix = packageSuffix(name)
  const pkg = `src/main/java/com/bawagpsk/msa/${domain}/${suffix}`
  write(root, `contract/${name}-contract.yaml`, 'openapi: 3.0.0\n')
  write(root, 'settings.gradle', flaws.settings ?? `rootProject.name = '${name}'\n`)
  write(root, 'build.gradle', 'apply plugin: "java"\n')
  write(
    root,
    'build.config.gradle',
    "ext {\n  nexusUser = 'sample-user'\n  nexusPassword = 'sample-secret'\n}\n// username 'commented'\n",
  )
  write(root, 'gradlew', '#!/bin/sh\n')
  write(root, 'gradle/wrapper/gradle-wrapper.properties', 'distributionUrl=https\\://x/gradle-6.0.1-bin.zip\n')
  write(root, 'Dockerfile', 'FROM x\n')
  write(root, 'Jenkinsfile', flaws.jenkins ?? 'pipeline {}\n')
  write(root, '.gitignore', 'build/\n')
  write(
    root,
    'src/main/resources/bootstrap.yaml',
    'spring:\n  cloud:\n    config:\n      uri: http://cfg\n      token: abc-123 # sample\n  application:\n    name: ${SERVICE:x}\n',
  )
  if (!flaws.noEntry) write(root, `${pkg}/Application.java`, '@SpringBootApplication\nclass Application {}\n')
  write(root, `${pkg}/web/Hello.java`, 'class Hello {}\n')
}

/** Fake git and Gradle: records calls, writes the generated tree from the written gradle.properties. */
function fakeRunner(options = {}) {
  const calls = []
  const run = (command, args, opts = {}) => {
    calls.push({ command, args, cwd: opts.cwd, timeout: opts.timeout, env: opts.env })
    if (command === 'git' && args[0] === 'clone') {
      if (options.cloneFails) return { status: 128, stdout: '', stderr: 'fatal: could not read Username for https://u:tok@github.com', error: null }
      write(args[args.length - 1], 'gradle.properties', 'org.gradle.jvmargs=-Xmx1g\nsystemProp.name=old\nsystemProp.name=dup\n')
      return { status: 0, stdout: '', stderr: '', error: null }
    }
    if (command === 'git') return { status: 0, stdout: `${options.commit ?? REVIEWED_COMMIT}\n`, stderr: '', error: null }
    if (options.noGradle) return { status: null, stdout: '', stderr: '', error: new Error('spawn gradle ENOENT') }
    if (options.generateFails) return { status: 1, stdout: '', stderr: 'Could not resolve com.orctom.archetype', error: null }
    const props = Object.fromEntries(
      fs.readFileSync(path.join(opts.cwd, 'gradle.properties'), 'utf8').split('\n').filter((l) => l.startsWith('systemProp.'))
        .map((l) => l.slice('systemProp.'.length).split('=')),
    )
    if (!options.noOutput) generatedTree(path.join(opts.cwd, 'generated', props.name), props.name, props.domain, options.flaws)
    return { status: 0, stdout: '', stderr: '', error: null }
  }
  return { run, calls }
}

function target() {
  return path.join(tmp(), 'services', 'payments-java')
}

test('packageSuffix drops everything through the first hyphen and the remaining hyphens', () => {
  assert.equal(packageSuffix('lucy-pfm-analytics'), 'pfmanalytics')
  assert.equal(packageSuffix('lucy-payments'), 'payments')
})

test('validateInputs accepts the documented example and all extension ids', () => {
  const { errors, values } = validateInputs({ ...good, include: EXTENSIONS.join(',') })
  assert.deepEqual(errors, [])
  assert.equal(values.group, 'com.bawagpsk.msa')
  assert.equal(values.version, '1.0-SNAPSHOT')
})

test('validateInputs rejects bad service type, unknown ids, spaces, keywords and bad names', () => {
  assert.match(validateInputs({ ...good, serviceType: 'Business' }).errors.join(), /serviceType/)
  assert.match(validateInputs({ ...good, include: 'lucy,nope' }).errors.join(), /unknown extension "nope"/)
  assert.match(validateInputs({ ...good, include: 'lucy, lucy-database' }).errors.join(), /whitespace/)
  assert.match(validateInputs({ ...good, include: 'lucy,' }).errors.join(), /unknown extension ""/)
  assert.match(validateInputs({ ...good, domain: 'default', name: 'default-x' }).errors.join(), /keyword/)
  assert.match(validateInputs({ ...good, name: 'payments' }).errors.join(), /<domain>-<service>/)
  assert.match(validateInputs({ ...good, name: 'lucy-Payments' }).errors.join(), /<domain>-<service>/)
  assert.match(validateInputs({ ...good, name: 'lucy-1x' }).errors.join(), /package suffix/)
  assert.match(validateInputs({ ...good, domain: '' }).errors.join(), /domain is required/)
})

test('validateInputs warns about craftsmen ids, missing lucy, other groups and a mismatched domain prefix', () => {
  const w = validateInputs({ ...good, include: 'lucy-database,craftsmen-allegro', group: 'com.acme', domain: 'pay' }).warnings.join('\n')
  assert.match(w, /lucy-database should be selected together with lucy/)
  assert.match(w, /craftsmen-allegro: its Java templates/)
  assert.match(w, /group is not com\.bawagpsk\.msa/)
  assert.match(w, /does not start with "pay-"/)
})

test('renderProperties replaces existing keys once, keeps other lines and appends missing keys', () => {
  const { values } = validateInputs({ ...good, include: 'lucy,lucy-database', version: '2.0.0' })
  const text = renderProperties('a=1\nsystemProp.name=old\nsystemProp.name=dup\nsystemProp.include=\n', values)
  assert.equal(
    text,
    [
      'a=1',
      'systemProp.name=lucy-payments',
      'systemProp.include=lucy,lucy-database',
      'systemProp.group=com.bawagpsk.msa',
      'systemProp.domain=lucy',
      'systemProp.version=2.0.0',
      'systemProp.serviceType=business',
      '',
    ].join('\n'),
  )
  assert.match(renderProperties('', validateInputs({ ...good, include: '' }).values), /systemProp\.include=\n/)
})

test('findUnresolvedTokens flags @token@ but not Spring placeholders or binary files', () => {
  const root = tmp()
  write(root, 'a.txt', 'name: @serviceName@\nport: ${PORT:8080}\nmail a@b.com\n')
  fs.writeFileSync(path.join(root, 'b.bin'), Buffer.from([0, 64, 120, 64]))
  const hits = findUnresolvedTokens(root)
  assert.deepEqual(hits.map((h) => [h.file, h.line, h.token]), [['a.txt', 1, '@serviceName@']])
})

test('scrubGradle replaces literal credentials and leaves lookups and comments alone', () => {
  const input = [
    "ext { nexusUser = 'u' }",
    "credentials { username 'bob'",
    '  password "pw" // note',
    "  other = System.getenv('X')",
    "  userAgent = 'curl'",
    "  // password 'old'",
    "  password = System.getenv('P') ?: 'x'",
    '}',
  ].join('\n')
  const { text, changes } = scrubGradle(input)
  assert.deepEqual(changes.map((c) => [c.line, c.key, c.env]), [
    [1, 'nexusUser', 'NEXUS_USER'],
    [2, 'username', 'NEXUS_USER'],
    [3, 'password', 'NEXUS_PASSWORD'],
  ])
  assert.match(text, /nexusUser = System\.getenv\('NEXUS_USER'\) \?: ''/)
  assert.match(text, /username\(System\.getenv\('NEXUS_USER'\) \?: ''\)/)
  assert.match(text, /password\(System\.getenv\('NEXUS_PASSWORD'\) \?: ''\) \/\/ note/)
  assert.doesNotMatch(text, /'bob'|"pw"|'u'/)
  assert.match(text, /userAgent = 'curl'/)
  assert.match(text, /\/\/ password 'old'/)
})

test('scrubYamlToken replaces only cloud.config.token literals', () => {
  const input = 'spring:\n  cloud:\n    config:\n      token: abc # c\n  other:\n    token: keep\nsecurity:\n  token: keep2\n'
  const { text, changes } = scrubYamlToken(input)
  assert.equal(changes.length, 1)
  assert.match(text, /token: \$\{CONFIG_SERVER_TOKEN:\}/)
  assert.match(text, /other:\n {4}token: keep\n/)
  assert.match(text, /security:\n {2}token: keep2/)
  assert.equal(scrubYamlToken('spring.cloud.config.token: ${T:x}\n').changes.length, 0)
  assert.equal(scrubYamlToken('spring.cloud.config.token: raw\n').changes.length, 1)
})

test('sanitize hides URL credentials and truncates', () => {
  assert.equal(sanitize('see https://user:tok@github.com/x'), 'see https://***@github.com/x')
  assert.equal(sanitize('x'.repeat(2000)).length, 600)
})

test('parseArgs maps flags and rejects unknown ones', () => {
  const parsed = parseArgs(['--name', 'a-b', '--service-type', 'core', '--include', '', '--keep'])
  assert.deepEqual(parsed.options, { name: 'a-b', serviceType: 'core', include: '', keep: true })
  assert.match(parseArgs(['--bogus']).error, /--bogus/)
  assert.match(parseArgs(['--name']).error, /--name/)
})

test('execute generates, verifies, scrubs and copies dotfiles into the target', () => {
  const { run, calls } = fakeRunner()
  const dest = target()
  const { code, result } = execute({ ...good, version: '1.0.0-SNAPSHOT', target: dest }, { run })
  assert.equal(code, 0, JSON.stringify(result))
  assert.equal(result.status, 'generated')
  assert.equal(result.package, 'com.bawagpsk.msa.lucy.payments')
  assert.equal(result.commit, REVIEWED_COMMIT)
  assert.deepEqual(result.changed.map((c) => [c.file, c.env]).sort(), [
    ['build.config.gradle', 'NEXUS_PASSWORD'],
    ['build.config.gradle', 'NEXUS_USER'],
    ['src/main/resources/bootstrap.yaml', 'CONFIG_SERVER_TOKEN'],
  ])
  assert.ok(fs.existsSync(path.join(dest, '.gitignore')))
  assert.ok(fs.existsSync(path.join(dest, 'contract/lucy-payments-contract.yaml')))
  const config = fs.readFileSync(path.join(dest, 'build.config.gradle'), 'utf8')
  assert.doesNotMatch(config, /sample-secret|sample-user/)
  assert.doesNotMatch(fs.readFileSync(path.join(dest, 'src/main/resources/bootstrap.yaml'), 'utf8'), /abc-123/)
  assert.doesNotMatch(JSON.stringify(result), /sample-secret|abc-123/)
  const gradleCall = calls.find((c) => c.command === 'gradle')
  assert.deepEqual(gradleCall.args, ['--no-daemon', 'generate'])
  assert.deepEqual(calls[0].args.slice(0, 5), ['clone', '--depth', '1', '--branch', 'master'])
  assert.equal(calls[0].timeout, CLONE_TIMEOUT_MS)
  assert.equal(gradleCall.timeout, GENERATE_TIMEOUT_MS)
})

test('execute writes the requested systemProp values into the generator checkout', () => {
  const { run } = fakeRunner()
  const result = execute({ ...good, include: 'lucy,lucy-database', target: target(), keep: true }, { run })
  assert.equal(result.code, 0)
  const props = fs.readFileSync(path.join(result.result.kept_at, 'gradle.properties'), 'utf8')
  assert.match(props, /^org\.gradle\.jvmargs=-Xmx1g$/m)
  assert.match(props, /^systemProp\.include=lucy,lucy-database$/m)
  assert.equal((props.match(/systemProp\.name=/g) ?? []).length, 1)
  fs.rmSync(path.dirname(result.result.kept_at), { recursive: true, force: true })
})

test('execute removes the temp checkout unless asked to keep it', () => {
  const dir = tmp()
  execute({ ...good, target: target() }, { run: fakeRunner().run, mkdtemp: () => dir })
  assert.equal(fs.existsSync(dir), false)
})

test('execute returns 3 when the repository cannot be cloned, without leaking credentials', () => {
  const { code, result } = execute({ ...good, target: target(), repo: 'https://u:tok@github.com/x/y.git' }, { run: fakeRunner({ cloneFails: true }).run })
  assert.equal(code, 3)
  assert.equal(result.status, 'repo_inaccessible')
  assert.doesNotMatch(JSON.stringify(result), /tok@/)
})

test('gitAuthEnv passes a GitHub token only through git config environment variables', () => {
  const repo = 'https://github.com/bawaggroup/libra-gradle-archetypes.git'
  assert.deepEqual(gitAuthEnv(repo, {}), {})
  assert.deepEqual(gitAuthEnv('https://example.com/x.git', { GH_TOKEN: 't' }), {})
  const env = gitAuthEnv(repo, { GITHUB_TOKEN: 'tok123' })
  assert.equal(env.GIT_CONFIG_KEY_0, 'http.https://github.com/.extraheader')
  assert.equal(Buffer.from(env.GIT_CONFIG_VALUE_0.split(' ')[2], 'base64').toString(), 'x-access-token:tok123')

  const { run, calls } = fakeRunner()
  const { result } = execute({ ...good, target: target(), repo }, { run, env: { GH_TOKEN: 'tok123' } })
  assert.equal(calls[0].env.GIT_TERMINAL_PROMPT, '0')
  assert.match(calls[0].env.GIT_CONFIG_VALUE_0, /^Authorization: basic /)
  assert.doesNotMatch(JSON.stringify([calls[0].args, result]), /tok123|eC1hY2Nlc3M/)
})

test('execute returns 3 when git itself is missing', () => {
  const run = () => ({ status: null, stdout: '', stderr: '', error: new Error('spawn git ENOENT') })
  assert.equal(execute({ ...good, target: target() }, { run }).code, 3)
})

test('execute returns 2 (blocked) when Gradle is missing or generate fails, and does not copy', () => {
  for (const flag of [{ noGradle: true }, { generateFails: true }]) {
    const dest = target()
    const { code, result } = execute({ ...good, target: dest }, { run: fakeRunner(flag).run })
    assert.equal(code, 2)
    assert.equal(result.status, 'blocked')
    assert.equal(fs.existsSync(dest), false)
  }
})

test('execute returns 1 when generation produced nothing or verification fails, and does not copy', () => {
  const cases = [
    [{ noOutput: true }, /did not produce/],
    [{ flaws: { noEntry: true } }, /@SpringBootApplication/],
    [{ flaws: { jenkins: 'name: @serviceName@\n' } }, /unresolved archetype token @serviceName@ at Jenkinsfile:1/],
    [{ flaws: { settings: "rootProject.name = 'other'\n" } }, /settings\.gradle does not name/],
  ]
  for (const [flag, pattern] of cases) {
    const dest = target()
    const { code, result } = execute({ ...good, target: dest }, { run: fakeRunner(flag).run })
    assert.equal(code, 1, JSON.stringify(result))
    assert.match(JSON.stringify(result.problems), pattern)
    assert.equal(fs.existsSync(dest), false)
  }
})

test('execute warns when the archetype commit differs from the reviewed one', () => {
  const { result } = execute({ ...good, target: target() }, { run: fakeRunner({ commit: 'a'.repeat(40) }).run })
  assert.match(result.warnings.join(), /differs from the reviewed f69a6b0/)
})

test('execute rejects invalid input and a non-empty target before any command runs', () => {
  const { run, calls } = fakeRunner()
  assert.equal(execute({ ...good, serviceType: 'x', target: target() }, { run }).code, 1)
  assert.equal(execute({ ...good }, { run }).code, 1)
  const dest = tmp()
  write(dest, 'keep.txt', 'x')
  const result = execute({ ...good, target: dest }, { run })
  assert.equal(result.code, 1)
  assert.match(result.result.errors.join(), /not empty/)
  assert.equal(calls.length, 0)
})

test('main prints JSON and returns the exit code', () => {
  const lines = []
  const original = console.log
  console.log = (line) => lines.push(line)
  try {
    assert.equal(main(['--name', 'lucy-x', '--domain', 'lucy', '--service-type', 'bad', '--target', target()]), 1)
  } finally {
    console.log = original
  }
  assert.equal(JSON.parse(lines[0]).status, 'invalid')
  assert.equal(main(['--bogus']), 1)
})
