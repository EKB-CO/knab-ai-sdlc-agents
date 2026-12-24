#!/usr/bin/env node
// GitHub Copilot preToolUse hook: denies file edits inside the source of an unfinished conversion slice.
//
// It reads .conversion/*/run.json. Copilot sends the call on stdin; a deny is one JSON object on stdout, {} means
// "no decision". Copilot denies the call when this script crashes and lets it through when it times out.
// It cannot see what a shell command writes: source-integrity.mjs finds such changes afterwards.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const EDITS = /edit|create|write|replace|patch|insert|delete|remove|rename|move/i
const PATH_KEY = /path|file|uri/i

/** The real path, also for a file that does not exist yet. */
function real(file) {
  if (fs.existsSync(file)) return fs.realpathSync(file)
  const parent = path.dirname(file)
  return parent === file ? file : path.join(real(parent), path.basename(file))
}

function inside(file, dir) {
  const rel = path.relative(dir, file)
  return rel === '' || (rel !== '..' && !rel.startsWith(`..${path.sep}`) && !path.isAbsolute(rel))
}

function repository(start) {
  for (let dir = path.resolve(start); ; dir = path.dirname(dir)) {
    if (fs.existsSync(path.join(dir, '.conversion'))) return dir
    if (path.dirname(dir) === dir) return null
  }
}

function slices(root) {
  const base = path.join(root, '.conversion')
  const result = []
  for (const name of fs.readdirSync(base)) {
    const file = path.join(base, name, 'run.json')
    if (!fs.existsSync(file)) continue
    const run = JSON.parse(fs.readFileSync(file, 'utf8'))
    if (!run.source?.path || ['passed', 'warned'].includes(run.stages?.report?.status)) continue
    result.push({
      name,
      source: real(path.resolve(root, run.source.repo_root ?? '.', run.source.path)),
      target: run.target?.path ? real(path.resolve(root, run.target.path)) : null,
    })
  }
  return result
}

/** Every path in the arguments, whatever the tool calls it. */
function paths(value, key = '') {
  if (typeof value === 'string') {
    const patched = [...value.matchAll(/^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+)$/gm)].map((m) => m[1].trim())
    if (patched.length > 0) return patched
    if (!PATH_KEY.test(key) || value.includes('\n')) return []
    return [value.startsWith('file://') ? fileURLToPath(value) : value]
  }
  if (Array.isArray(value)) return value.flatMap((item) => paths(item, key))
  if (value && typeof value === 'object') return Object.entries(value).flatMap(([k, v]) => paths(v, k))
  return []
}

export function decide(event) {
  const tool = event.toolName ?? event.tool_name ?? ''
  let args = event.toolArgs ?? event.tool_input ?? {}
  if (typeof args === 'string') {
    try {
      args = JSON.parse(args)
    } catch {
      // a patch is plain text
    }
  }
  if (!EDITS.test(tool) || args?.command === 'view') return {}
  const cwd = event.cwd ?? process.cwd()
  const root = repository(cwd)
  if (!root) return {}
  const realRoot = real(root)
  for (const name of paths(args)) {
    const file = real(path.resolve(cwd, name))
    for (const slice of slices(root)) {
      if (!inside(file, slice.source) || inside(file, path.join(realRoot, '.conversion'))) continue
      if (slice.target && slice.target !== slice.source && inside(file, slice.target)) continue
      // The source is the whole repository: only files that are already there are evidence.
      if (slice.source === realRoot && (!fs.existsSync(file) || path.basename(file) === 'conversion.profile.yaml')) continue
      return {
        permissionDecision: 'deny',
        permissionDecisionReason: `${name} is in the read-only source of conversion slice ${slice.name}. Write converted code to the target folder in .conversion/${slice.name}/run.json.`,
      }
    }
  }
  return {}
}

if (process.argv[1] && fs.realpathSync(process.argv[1]) === fs.realpathSync(fileURLToPath(import.meta.url))) {
  console.log(JSON.stringify(decide(JSON.parse(fs.readFileSync(0, 'utf8')))))
}
