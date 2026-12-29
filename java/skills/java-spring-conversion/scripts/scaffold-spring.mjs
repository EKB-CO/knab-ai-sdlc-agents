#!/usr/bin/env node
// Creates the empty Spring Boot project of a conversion: the project of Spring Initializr plus the quality checks of
// targets/spring/. No npm dependencies; needs `curl` and `unzip`, and access to https://start.spring.io.
//
//   node scaffold-spring.mjs <target dir> --group <id> --artifact <id> --package <name> --source <text>
//        [--profile conversion.profile.yaml] [--zip <file>]
//
// Spring Boot, Java and the coverage minimum come from the profile, the versions of the quality tools from
// targets/spring/versions.json. --zip uses a starter.zip that was downloaded before, with the same values.
// The target must be missing or empty. It is written only when every step succeeded. Prints the versions as JSON.
// Exit codes: 0 ok, 1 failed or wrong usage.
import { spawnSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

export const INITIALIZR = 'https://start.spring.io/starter.zip'
export const DEPENDENCIES = 'web,data-jpa,validation,postgresql'
const SPRING = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'targets', 'spring')
const PLACEHOLDER = /__[A-Z][A-Z_]*__/
/** Layer packages of targets/spring/layout.md that ArchitectureRules looks for anywhere in a package name. */
const LAYERS = new Set(['web', 'service', 'repository', 'entity', 'dto'])
const JAVA_WORDS = new Set(
  ('abstract assert boolean break byte case catch char class const continue default do double else enum extends false final ' +
    'finally float for goto if implements import instanceof int interface long native new null package private protected ' +
    'public return short static strictfp super switch synchronized this throw throws transient true try void volatile while').split(' '),
)

/** The values of conversion.profile.yaml that the scaffold needs. */
export function readProfile(text) {
  const scalar = (name) => new RegExp(`^\\s*${name}:\\s*["']?([^"'#\\s]+)`, 'm').exec(text)?.[1]
  const boot = scalar('spring_boot_version')
  if (!boot) throw new Error('the profile has no target.backend.spring_boot_version: add the exact version, for example "4.2.0" (it replaces spring_boot_major)')
  if (!/^\d+\.\d+\.\d+$/.test(boot)) throw new Error(`spring_boot_version must be an exact release such as 4.2.0, not ${boot}`)
  const java = scalar('java_version')
  if (!/^\d+$/.test(java ?? '')) throw new Error('the profile has no valid target.backend.java_version')
  const coverage = /^ {2}coverage:\s*(?:#.*)?\n(?: {4}.*\n)*? {4}min:\s*([\d.]+)/m.exec(text)?.[1]
  if (!(Number(coverage) > 0 && Number(coverage) <= 1)) throw new Error('the profile has no valid gates.coverage.min')
  return { boot, java, coverage }
}

export function checkNames({ group, artifact, packageName, source }) {
  const javaName = (value) => /^[a-z_][a-z0-9_]*(?:\.[a-z_][a-z0-9_]*)*$/.test(value ?? '') && !value.split('.').some((part) => JAVA_WORDS.has(part))
  if (!/^[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*$/.test(group ?? '')) throw new Error(`--group is not a valid group id: ${group}`)
  if (!/^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$/.test(artifact ?? '')) throw new Error(`--artifact must be lowercase kebab case: ${artifact}`)
  if (!javaName(packageName)) throw new Error(`--package is not a valid Java package: ${packageName}`)
  const layer = packageName.split('.').find((part) => LAYERS.has(part))
  if (layer) throw new Error(`--package must not contain "${layer}": the architecture rules use that name for a layer`)
  if (!source?.trim() || /[\r\n]/.test(source) || PLACEHOLDER.test(source)) throw new Error('--source must be one line that names the original application')
}

/** Arguments for curl. Values are passed as a list, so no shell ever reads them. */
export function curlArguments({ boot, java, group, artifact, packageName }, output) {
  const values = {
    type: 'gradle-project-kotlin',
    language: 'java',
    bootVersion: boot,
    javaVersion: java,
    groupId: group,
    artifactId: artifact,
    name: artifact,
    packageName,
    applicationName: 'Application',
    packaging: 'jar',
    dependencies: DEPENDENCIES,
  }
  return ['-sS', '--fail-with-body', '--max-time', '120', INITIALIZR, ...Object.entries(values).flatMap(([key, value]) => ['--data-urlencode', `${key}=${value}`]), '-o', output]
}

function run(command, args) {
  const result = spawnSync(command, args, { encoding: 'utf8' })
  if (result.error) throw new Error(`${command} could not be started: ${result.error.message}`)
  return result
}

function download(settings, output) {
  const result = run('curl', curlArguments(settings, output))
  if (result.status === 0) return
  const answer = fs.existsSync(output) ? fs.readFileSync(output, 'utf8').slice(0, 500) : ''
  throw new Error(`Spring Initializr did not create the project: ${result.stderr.trim()} ${answer}`.trim())
}

function replaceOnce(text, anchor, replacement) {
  if (text.split(anchor).length !== 2) throw new Error(`build.gradle.kts of Spring Initializr has changed: expected exactly one ${JSON.stringify(anchor)}`)
  return text.replace(anchor, () => replacement)
}

/** Adds the quality checks to the build file that Spring Initializr wrote. */
export function extendBuild(generated, parts, boot) {
  if (!generated.includes(`id("org.springframework.boot") version "${boot}"`)) throw new Error(`the generated project does not use Spring Boot ${boot}`)
  let text = replaceOnce(generated, 'plugins {\n\tjava\n', `plugins {\n\tjava\n${parts.plugins}`)
  text = replaceOnce(text, '\ndependencies {\n', `\ndependencies {\n${parts.dependencies}\n`)
  return `${parts.imports}${text.trimEnd()}\n${parts.quality}`
}

export function fill(text, values) {
  return text.replace(/__([A-Z][A-Z_]*)__/g, (match, name) => values[name] ?? match)
}

function files(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const full = path.join(dir, entry.name)
    return entry.isDirectory() ? files(full) : [full]
  })
}

function assemble(project, settings) {
  const packagePath = settings.packageName.split('.').join('/')
  for (const file of ['HELP.md', 'src/main/resources/application.properties', `src/test/java/${packagePath}/ApplicationTests.java`]) {
    fs.rmSync(path.join(project, file), { force: true })
  }
  if (!fs.existsSync(path.join(project, 'src/main/java', packagePath, 'Application.java'))) throw new Error('the generated project has no Application.java in the base package')

  const versions = JSON.parse(fs.readFileSync(path.join(SPRING, 'versions.json'), 'utf8')).versions
  const values = { ...versions, PACKAGE: settings.packageName, ARTIFACT_ID: settings.artifact, COVERAGE_MIN: settings.coverage }
  const assets = path.join(SPRING, 'assets')
  for (const asset of files(assets)) {
    const name = path.relative(assets, asset).split(path.sep).join('/').replace('__PACKAGE_PATH__', packagePath)
    const target = path.join(project, name === 'gitignore' ? '.gitignore' : name)
    fs.mkdirSync(path.dirname(target), { recursive: true })
    fs.writeFileSync(target, fill(fs.readFileSync(asset, 'utf8'), values))
  }

  const part = (name) => fs.readFileSync(path.join(SPRING, 'gradle-parts', `${name}.kts`), 'utf8')
  const build = path.join(project, 'build.gradle.kts')
  const parts = { imports: part('imports'), plugins: part('plugins'), dependencies: part('dependencies'), quality: part('quality') }
  const kotlinSource = settings.source.replace(/[\\"$]/g, '\\$&')
  fs.writeFileSync(build, fill(extendBuild(fs.readFileSync(build, 'utf8'), parts, settings.boot), { ...values, SOURCE: kotlinSource }))

  for (const file of files(project)) {
    if (file.endsWith('.jar')) continue
    const left = PLACEHOLDER.exec(fs.readFileSync(file, 'utf8'))
    if (left) throw new Error(`${left[0]} was not filled in: ${path.relative(project, file)}`)
  }
  const wrapper = fs.readFileSync(path.join(project, 'gradle/wrapper/gradle-wrapper.properties'), 'utf8')
  const gradle = /gradle-([\d.]+)-bin\.zip/.exec(wrapper)?.[1]
  if (!gradle) throw new Error('the generated project has no Gradle wrapper version')
  fs.chmodSync(path.join(project, 'gradlew'), 0o755)
  const tools = Object.fromEntries(Object.entries(versions).map(([name, version]) => [name.toLowerCase().replace(/_version$/, ''), version]))
  return { spring_boot: settings.boot, java: settings.java, gradle, ...tools }
}

/** Creates the project in `target` and returns the versions it uses. */
export function scaffold(target, settings, { zip } = {}) {
  checkNames(settings)
  if (fs.existsSync(target) && (!fs.statSync(target).isDirectory() || fs.readdirSync(target).length > 0)) throw new Error(`the target is not an empty folder: ${target}`)
  const work = fs.mkdtempSync(path.join(os.tmpdir(), 'conv-scaffold-'))
  let staging
  try {
    const archive = zip ?? path.join(work, 'starter.zip')
    if (!zip) download(settings, archive)
    const project = path.join(work, 'project')
    const unzip = run('unzip', ['-q', archive, '-d', project])
    if (unzip.status !== 0) throw new Error(`the project archive cannot be read: ${unzip.stderr.trim()}`)
    const versions = assemble(project, settings)
    fs.mkdirSync(path.dirname(target), { recursive: true })
    staging = fs.mkdtempSync(path.join(path.dirname(target), '.conv-scaffold-'))
    fs.cpSync(project, staging, { recursive: true })
    fs.chmodSync(staging, 0o755)
    if (fs.existsSync(target)) fs.rmdirSync(target)
    fs.renameSync(staging, target)
    return versions
  } finally {
    fs.rmSync(work, { recursive: true, force: true })
    if (staging) fs.rmSync(staging, { recursive: true, force: true })
  }
}

const OPTIONS = { '--group': 'group', '--artifact': 'artifact', '--package': 'packageName', '--source': 'source', '--profile': 'profile', '--zip': 'zip' }

export function main(argv) {
  try {
    const [target, ...rest] = argv
    const options = { profile: 'conversion.profile.yaml' }
    for (let i = 0; i < rest.length; i += 2) {
      if (!OPTIONS[rest[i]] || rest[i + 1] === undefined) throw new Error(`unknown option or missing value: ${rest[i]}`)
      options[OPTIONS[rest[i]]] = rest[i + 1]
    }
    if (!target || target.startsWith('--')) throw new Error('usage: scaffold-spring.mjs <target dir> --group <id> --artifact <id> --package <name> --source <text> [--profile <file>] [--zip <file>]')
    if (!fs.existsSync(options.profile)) throw new Error(`profile not found: ${options.profile}`)
    const settings = { ...options, ...readProfile(fs.readFileSync(options.profile, 'utf8')) }
    console.log(JSON.stringify(scaffold(path.resolve(target), settings, { zip: options.zip }), null, 2))
    return 0
  } catch (error) {
    console.error(`scaffold-spring: ${error.message}`)
    return 1
  }
}

if (process.argv[1] && fs.realpathSync(process.argv[1]) === fs.realpathSync(fileURLToPath(import.meta.url))) {
  process.exitCode = main(process.argv.slice(2))
}
