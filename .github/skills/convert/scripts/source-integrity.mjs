#!/usr/bin/env node
// Source fingerprint helper for conversion slices. No dependencies.
//
//   node source-integrity.mjs write <slice dir> --source <source path>
//   node source-integrity.mjs check <slice dir> --source <source path>
//   node source-integrity.mjs status <slice dir>
//
// The artifact is written under the slice, never into the source tree.
import crypto from 'node:crypto'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import { isBusinessFolder } from './_source-folders.mjs'

export const DEFAULT_IGNORES = new Set([
  '.angular',
  '.conversion',
  '.git',
  '.gradle',
  '.next',
  '.nuxt',
  '.turbo',
  '.venv',
  'build',
  'coverage',
  'dist',
  'node_modules',
  'out',
  'target',
])

// These are also ordinary words, so below `src` they can be business folders.
const AMBIGUOUS = new Set(['build', 'coverage', 'out', 'target'])

const DEFAULT_ARTIFACT = 'source-fingerprint.json'

function sha256(buffer) {
  return crypto.createHash('sha256').update(buffer).digest('hex')
}

function normalizeRel(file) {
  return file.split(path.sep).join('/')
}

function sortByPath(files) {
  return files.sort((a, b) => a.path.localeCompare(b.path))
}

function artifactPath(sliceDir, out = DEFAULT_ARTIFACT) {
  return path.isAbsolute(out) ? out : path.join(sliceDir, out)
}

function option(args, name) {
  const index = args.indexOf(name)
  return index === -1 ? undefined : args[index + 1]
}

export function collectFiles(sourcePath, { ignores = DEFAULT_IGNORES } = {}) {
  const root = path.resolve(sourcePath)
  if (!fs.existsSync(root)) throw new Error(`source path not found: ${sourcePath}`)
  const stat = fs.statSync(root)
  if (!stat.isDirectory()) throw new Error(`source path is not a directory: ${sourcePath}`)

  const files = []
  function walk(dir) {
    const entries = fs.readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))
    const business = isBusinessFolder(root, path.relative(root, dir), entries.map((entry) => entry.name))
    for (const entry of entries) {
      if (entry.isDirectory() && ignores.has(entry.name) && !(business && AMBIGUOUS.has(entry.name))) continue
      const absolute = path.join(dir, entry.name)
      if (entry.isDirectory()) {
        walk(absolute)
        continue
      }
      if (!entry.isFile()) continue
      const rel = normalizeRel(path.relative(root, absolute))
      const content = fs.readFileSync(absolute)
      files.push({ path: rel, size: content.length, sha256: sha256(content) })
    }
  }
  walk(root)
  return sortByPath(files)
}

export function fingerprint(sourcePath, { sourceLabel = sourcePath, ignores = DEFAULT_IGNORES } = {}) {
  const files = collectFiles(sourcePath, { ignores })
  const rootHash = sha256(Buffer.from(files.map((file) => `${file.path}\0${file.size}\0${file.sha256}`).join('\n')))
  return {
    schema: 1,
    generated_at: new Date().toISOString(),
    source: { path: sourceLabel },
    ignored_directories: Array.from(ignores).sort(),
    summary: {
      files: files.length,
      bytes: files.reduce((sum, file) => sum + file.size, 0),
      root_sha256: rootHash,
    },
    files,
  }
}

export function writeFingerprint(sliceDir, sourcePath, { out = DEFAULT_ARTIFACT } = {}) {
  const artifact = artifactPath(sliceDir, out)
  fs.mkdirSync(path.dirname(artifact), { recursive: true })
  const data = fingerprint(sourcePath)
  fs.writeFileSync(artifact, JSON.stringify(data, null, 2) + '\n')
  return { artifact, ...data.summary }
}

function mapByPath(files) {
  return new Map(files.map((file) => [file.path, file]))
}

export function compareFingerprints(baseline, current) {
  const before = mapByPath(baseline.files ?? [])
  const after = mapByPath(current.files ?? [])
  const added = []
  const removed = []
  const changed = []

  for (const [file, now] of after.entries()) {
    const old = before.get(file)
    if (!old) {
      added.push(file)
    } else if (old.sha256 !== now.sha256 || old.size !== now.size) {
      changed.push(file)
    }
  }
  for (const file of before.keys()) {
    if (!after.has(file)) removed.push(file)
  }

  return {
    clean: added.length === 0 && removed.length === 0 && changed.length === 0,
    added: added.sort(),
    removed: removed.sort(),
    changed: changed.sort(),
    baseline: baseline.summary ?? {},
    current: current.summary ?? {},
  }
}

export function checkFingerprint(sliceDir, sourcePath, { out = DEFAULT_ARTIFACT } = {}) {
  const artifact = artifactPath(sliceDir, out)
  if (!fs.existsSync(artifact)) throw new Error(`fingerprint artifact not found: ${artifact}`)
  const baseline = JSON.parse(fs.readFileSync(artifact, 'utf8'))
  const current = fingerprint(sourcePath)
  return { artifact, ...compareFingerprints(baseline, current) }
}

export function readStatus(sliceDir, { out = DEFAULT_ARTIFACT } = {}) {
  const artifact = artifactPath(sliceDir, out)
  if (!fs.existsSync(artifact)) throw new Error(`fingerprint artifact not found: ${artifact}`)
  const data = JSON.parse(fs.readFileSync(artifact, 'utf8'))
  return { artifact, generated_at: data.generated_at, source: data.source, summary: data.summary }
}

function usage() {
  console.error('usage: source-integrity.mjs write|check <slice dir> --source <source path> [--out file] | status <slice dir> [--out file]')
  return 1
}

export function main(argv) {
  const [command, sliceDir, ...rest] = argv
  if (!command || !sliceDir) return usage()
  try {
    const out = option(rest, '--out') ?? DEFAULT_ARTIFACT
    if (command === 'write') {
      const source = option(rest, '--source')
      if (!source) return usage()
      console.log(JSON.stringify(writeFingerprint(sliceDir, source, { out }), null, 2))
      return 0
    }
    if (command === 'check') {
      const source = option(rest, '--source')
      if (!source) return usage()
      const result = checkFingerprint(sliceDir, source, { out })
      console.log(JSON.stringify(result, null, 2))
      return result.clean ? 0 : 2
    }
    if (command === 'status') {
      console.log(JSON.stringify(readStatus(sliceDir, { out }), null, 2))
      return 0
    }
  } catch (error) {
    console.error(String(error.message ?? error))
    return 1
  }
  return usage()
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exitCode = main(process.argv.slice(2))
}
