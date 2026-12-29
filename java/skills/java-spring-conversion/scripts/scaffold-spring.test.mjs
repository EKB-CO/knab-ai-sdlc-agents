import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'
import { checkNames, curlArguments, extendBuild, main, readProfile, scaffold } from './scaffold-spring.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const PROFILE = path.join(HERE, '..', '..', 'convert', 'templates', 'conversion.profile.yaml') // the profile belongs to the convert skill
const NAMES = { group: 'com.example', artifact: 'garden-club', packageName: 'com.example.gardenclub', source: 'apps/garden "club" $x' }
const SETTINGS = { ...NAMES, boot: '4.2.0', java: '21', coverage: '0.90' }
const BUILD = `plugins {
\tjava
\tid("org.springframework.boot") version "4.2.0"
\tid("io.spring.dependency-management") version "1.1.7"
}

group = "com.example"

dependencies {
\timplementation("org.springframework.boot:spring-boot-starter-webmvc")
}
`

function tempDir(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'scaffold-test-'))
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }))
  return dir
}

/** A small copy of what Spring Initializr returns. */
function starterZip(dir, changes = {}) {
  const content = {
    'build.gradle.kts': BUILD,
    'settings.gradle.kts': 'rootProject.name = "garden-club"\n',
    'HELP.md': 'help',
    '.gitignore': 'HELP.md\n',
    gradlew: '#!/bin/sh\n',
    'gradle/wrapper/gradle-wrapper.jar': '__NOT_A_PLACEHOLDER__',
    'gradle/wrapper/gradle-wrapper.properties': 'distributionUrl=https\\://services.gradle.org/distributions/gradle-9.9.4-bin.zip\n',
    'src/main/java/com/example/gardenclub/Application.java': 'package com.example.gardenclub;\n',
    'src/main/resources/application.properties': 'spring.application.name=garden-club\n',
    'src/test/java/com/example/gardenclub/ApplicationTests.java': 'class ApplicationTests {}\n',
    ...changes,
  }
  const root = path.join(dir, 'starter')
  for (const [name, text] of Object.entries(content)) {
    if (text === null) continue
    fs.mkdirSync(path.dirname(path.join(root, name)), { recursive: true })
    fs.writeFileSync(path.join(root, name), text)
  }
  const zip = path.join(dir, 'starter.zip')
  const made = spawnSync('python3', ['-m', 'zipfile', '-c', zip, ...fs.readdirSync(root)], { cwd: root, encoding: 'utf8' })
  assert.equal(made.status, 0, made.stderr)
  return zip
}

function tree(dir) {
  return Object.fromEntries(
    fs.readdirSync(dir, { recursive: true, withFileTypes: true })
      .filter((entry) => entry.isFile())
      .map((entry) => path.join(entry.parentPath ?? entry.path, entry.name))
      .sort()
      .map((file) => [path.relative(dir, file), fs.readFileSync(file, 'utf8')]),
  )
}

test('the shipped profile selects an exact Spring Boot version', () => {
  assert.deepEqual(readProfile(fs.readFileSync(PROFILE, 'utf8')), { boot: '4.2.0', java: '21', coverage: '0.90' })
})

test('an old or vague profile is refused with the setting to add', () => {
  const text = fs.readFileSync(PROFILE, 'utf8')
  assert.throws(() => readProfile(text.replace('spring_boot_version: "4.2.0"', 'spring_boot_major: 3')), /spring_boot_version.*spring_boot_major/)
  assert.throws(() => readProfile(text.replace('"4.2.0"', 'latest')), /exact release/)
  assert.throws(() => readProfile(text.replace('min: 0.90', 'min: high')), /coverage/)
})

test('names that would break the project are refused', () => {
  checkNames(NAMES)
  for (const bad of [{ group: 'com example' }, { artifact: 'Garden Club' }, { packageName: 'com.example.new' }, { packageName: '../x' }, { packageName: 'com.example.service' }, { source: 'a\nb' }, { source: '' }]) {
    assert.throws(() => checkNames({ ...NAMES, ...bad }), Error)
  }
})

test('Spring Initializr is asked for Gradle, the profile versions and the fixed dependencies', () => {
  const args = curlArguments(SETTINGS, 'out.zip')
  for (const value of ['https://start.spring.io/starter.zip', 'type=gradle-project-kotlin', 'bootVersion=4.2.0', 'javaVersion=21', 'applicationName=Application', 'dependencies=web,data-jpa,validation,postgresql']) assert.ok(args.includes(value), value)
})

test('creates the project with the kit files and every value filled in', (t) => {
  const dir = tempDir(t)
  const target = path.join(dir, 'services', 'garden-java')
  const versions = scaffold(target, SETTINGS, { zip: starterZip(dir) })
  assert.equal(versions.spring_boot, '4.2.0')
  assert.equal(versions.gradle, '9.9.4')
  assert.match(versions.nullaway, /^\d/)
  const files = tree(target)
  for (const gone of ['HELP.md', 'src/main/resources/application.properties', 'src/test/java/com/example/gardenclub/ApplicationTests.java']) assert.ok(!(gone in files), gone)
  for (const kept of ['src/main/java/com/example/gardenclub/config/StrictJsonConfiguration.java', 'src/test/java/com/example/gardenclub/ArchitectureRules.java', 'src/integrationTest/java/com/example/gardenclub/ApplicationIT.java', 'config/checkstyle/checkstyle.xml', '.gitignore']) assert.ok(kept in files, kept)
  const build = files['build.gradle.kts']
  assert.ok(build.startsWith('import '))
  assert.ok(build.includes('description = "Converted from apps/garden \\"club\\" \\$x"'))
  assert.ok(build.includes('spring-boot-starter-webmvc') && build.includes('com.diffplug.spotless') && build.includes('minimum = "0.90"'))
  assert.ok(files['src/main/resources/application.yml'].includes('name: garden-club'))
  for (const [name, text] of Object.entries(files)) if (!name.endsWith('.jar')) assert.doesNotMatch(text, /__[A-Z][A-Z_]*__/, name)
  assert.ok(fs.statSync(path.join(target, 'gradlew')).mode & 0o100)
  assert.deepEqual(fs.readdirSync(path.dirname(target)), ['garden-java'])
})

test('the same input gives the same project', (t) => {
  const dir = tempDir(t)
  const zip = starterZip(dir)
  scaffold(path.join(dir, 'one'), SETTINGS, { zip })
  scaffold(path.join(dir, 'two'), SETTINGS, { zip })
  assert.deepEqual(tree(path.join(dir, 'one')), tree(path.join(dir, 'two')))
})

test('a folder with files is never touched, an empty one is used', (t) => {
  const dir = tempDir(t)
  const zip = starterZip(dir)
  const used = path.join(dir, 'used')
  fs.mkdirSync(used)
  scaffold(used, SETTINGS, { zip })
  const before = tree(used)
  assert.throws(() => scaffold(used, SETTINGS, { zip }), /not an empty folder/)
  assert.deepEqual(tree(used), before)
})

test('a changed answer of Spring Initializr stops the scaffold and leaves no target', (t) => {
  const dir = tempDir(t)
  const target = path.join(dir, 'target')
  const cases = [
    [{ 'build.gradle.kts': BUILD.replace('\ndependencies {\n', '\ndeps {\n') }, /has changed/],
    [{ 'build.gradle.kts': BUILD.replace('4.2.0', '4.2.1') }, /does not use Spring Boot 4\.2\.0/],
    [{ 'src/main/java/com/example/gardenclub/Application.java': null }, /Application\.java/],
    [{ 'settings.gradle.kts': '__ARTIFACT_NAME__' }, /was not filled in/],
  ]
  for (const [index, [changes, message]] of cases.entries()) {
    const own = path.join(dir, String(index))
    fs.mkdirSync(own)
    assert.throws(() => scaffold(target, SETTINGS, { zip: starterZip(own, changes) }), message)
    assert.ok(!fs.existsSync(target))
  }
  fs.writeFileSync(path.join(dir, 'broken.zip'), 'not a zip')
  assert.throws(() => scaffold(target, SETTINGS, { zip: path.join(dir, 'broken.zip') }), /cannot be read/)
  assert.throws(() => extendBuild(BUILD + BUILD, { imports: '', plugins: '', dependencies: '', quality: '' }, '4.2.0'), /exactly one/)
})

test('a failed download shows the answer and leaves no target', { skip: process.platform === 'win32' }, (t) => {
  const dir = tempDir(t)
  const curl = path.join(dir, 'curl')
  fs.writeFileSync(curl, '#!/bin/sh\nfor last; do :; done\necho "Invalid Spring Boot version" > "$last"\necho "curl: (22) error 400" >&2\nexit 22\n')
  fs.chmodSync(curl, 0o755)
  const before = process.env.PATH
  process.env.PATH = `${dir}${path.delimiter}${before}`
  t.after(() => { process.env.PATH = before })
  assert.throws(() => scaffold(path.join(dir, 'target'), SETTINGS), /error 400 Invalid Spring Boot version/)
  assert.ok(!fs.existsSync(path.join(dir, 'target')))
})

test('the command line reports wrong usage', (t) => {
  const errors = []
  t.mock.method(console, 'error', (line) => errors.push(line))
  assert.equal(main([]), 1)
  assert.equal(main(['x', '--what', 'y']), 1)
  assert.equal(main(['x', '--group']), 1)
  assert.equal(main(['x', '--profile', '/missing.yaml']), 1)
  assert.match(errors.join('\n'), /usage[\s\S]*--what[\s\S]*--group[\s\S]*profile not found/)
})
