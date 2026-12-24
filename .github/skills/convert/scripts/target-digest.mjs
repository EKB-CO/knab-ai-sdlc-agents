#!/usr/bin/env node
// Digest of the converted code, so that evidence for older code can be told apart. No dependencies.
//
//   node target-digest.mjs <target dir>
//
// Build output, dependencies and tool caches are left out: rebuilding the same code keeps the digest.
import crypto from 'node:crypto'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const ALWAYS = new Set(['.git', '.idea', '.vscode', '.gradle', '.angular', '.conversion', 'node_modules'])

function files(dir, found = []) {
  const entries = fs.readdirSync(dir, { withFileTypes: true })
  const names = new Set(entries.map((entry) => entry.name))
  const skip = new Set(ALWAYS)
  if (['build.gradle', 'build.gradle.kts'].some((name) => names.has(name))) for (const name of ['build', 'bin']) skip.add(name)
  if (names.has('package.json')) for (const name of ['dist', 'coverage', 'test-results', 'playwright-report']) skip.add(name)
  for (const entry of entries) {
    const full = path.join(dir, entry.name)
    if (entry.isDirectory()) {
      if (!skip.has(entry.name)) files(full, found)
    } else if (entry.isFile() && entry.name !== '.DS_Store') found.push(full)
  }
  return found
}

/** SHA-256 over paths and contents, or null when the folder is missing or has no files. */
export function targetDigest(dir) {
  if (!fs.existsSync(dir) || !fs.statSync(dir).isDirectory()) return null
  const entries = files(dir).map((file) => [path.relative(dir, file).split(path.sep).join('/'), file])
  if (entries.length === 0) return null
  entries.sort(([a], [b]) => (a < b ? -1 : 1))
  const digest = crypto.createHash('sha256')
  for (const [rel, file] of entries) {
    digest.update(`${rel}\0`).update(crypto.createHash('sha256').update(fs.readFileSync(file)).digest())
  }
  return digest.digest('hex')
}

export function main(argv) {
  const digest = argv[0] ? targetDigest(argv[0]) : null
  if (!digest) {
    console.error(argv[0] ? `no files in ${argv[0]}` : 'usage: target-digest.mjs <target dir>')
    return 1
  }
  console.log(digest)
  return 0
}

if (process.argv[1] && fs.realpathSync(process.argv[1]) === fs.realpathSync(fileURLToPath(import.meta.url))) {
  process.exitCode = main(process.argv.slice(2))
}
