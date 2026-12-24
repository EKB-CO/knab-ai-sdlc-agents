#!/usr/bin/env node
// Structure checks for the conversion kit inside the library. No dependencies.
//
//   node conversion-kit/scripts/verify-conv-kit.mjs [library root]
//
// Scope: the convert and java-spring-conversion skills, the conv- agents and instructions under .github, and everything under conversion-kit/.
// Other library assets are never checked or changed, only read to detect name collisions.
// Checks: Copilot format of the skills and agents; one SKILL.md each, no conv- skills next to them; every Markdown file of a
// skill is linked from its SKILL.md; every stage of stages.json has its file; size budgets; relative links and skill paths
// resolve; JSON files parse; every script has a test; every conv- agent that is mentioned exists; nothing that only
// works in another assistant; no obvious secrets. Exit code 0 when clean, 1 when there are problems.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const PREFIX = 'conv-'
const SKILL = 'convert'
// The Spring side of the kit, owned by the Java team. Installed next to the convert skill.
const SPRING_SKILL = 'java-spring-conversion'
// Limits of the Copilot formats: skill description 1024 characters, agent file 30,000 characters.
const MAX_DESCRIPTION = 1024
const MAX_AGENT_CHARS = 30000
const FOREIGN = /CLAUDE_[A-Z_]+|\.claude\/|\$ARGUMENTS|allowed-tools:|(?<![\w/.-])\/migrate\b/
const MAX_SKILL_LINES = 120
const MAX_AGENT_LINES = 60
const SECRET = [/ghp_[A-Za-z0-9]{20,}/, /AKIA[0-9A-Z]{16}/, /-----BEGIN [A-Z ]*PRIVATE KEY-----/, /sk-[A-Za-z0-9]{32,}/]

function frontmatter(text) {
  const normalized = text.replace(/\r\n/g, '\n')
  if (!normalized.startsWith('---\n')) return null
  const end = normalized.indexOf('\n---', 4)
  if (end === -1) return null
  const result = {}
  for (const line of normalized.slice(4, end).split('\n')) {
    const match = /^([A-Za-z_][\w-]*):\s*(.*)$/.exec(line)
    if (match) result[match[1]] = match[2].trim()
  }
  return result
}

function walk(dir, found = []) {
  if (!fs.existsSync(dir)) return found
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.name === 'node_modules' || entry.name === '.git') continue
    const full = path.join(dir, entry.name)
    if (entry.isDirectory()) walk(full, found)
    else found.push(full)
  }
  return found
}

function list(dir) {
  return fs.existsSync(dir) ? fs.readdirSync(dir).sort() : []
}

function lineCount(text) {
  return text.split(/\r?\n/).length - (text.endsWith('\n') ? 1 : 0)
}

function markdownLinks(text) {
  const withoutFences = text.replace(/```[\s\S]*?```/g, '').replace(/`[^`\n]*`/g, '')
  return [...withoutFences.matchAll(/\[[^\]\n]*\]\(([^)\s]+)\)/g)].map((m) => m[1])
}

export function verifyConvKit(root) {
  const problems = []
  const add = (file, message) => problems.push(`${path.relative(root, file) || '.'}: ${message}`)
  const agentsDir = path.join(root, '.github', 'agents')
  const skillsDir = path.join(root, '.github', 'skills')
  const instructionsDir = path.join(root, '.github', 'instructions')
  const kitDir = path.join(root, 'conversion-kit')

  if (!fs.existsSync(kitDir)) add(kitDir, 'conversion-kit folder is missing')

  // Names of every agent and skill, existing ones included, so a future conv- clash is caught.
  // An agent and a skill may share a non-conv name on purpose (net-to-java-migration).
  const names = new Map()
  const register = (name, file) => {
    if (!names.has(name)) names.set(name, file)
    else if (name.startsWith(PREFIX)) add(file, `name ${name} is also used by ${path.relative(root, names.get(name))}`)
  }
  for (const name of list(agentsDir)) {
    if (name.endsWith('.agent.md')) register(name.replace(/\.agent\.md$/, ''), path.join(agentsDir, name))
  }
  for (const name of list(skillsDir)) {
    const dir = path.join(skillsDir, name)
    if (fs.existsSync(dir) && fs.statSync(dir).isDirectory()) register(name, path.join(dir, 'SKILL.md'))
  }

  const scope = []

  for (const name of list(agentsDir).filter((n) => n.startsWith(PREFIX))) {
    const file = path.join(agentsDir, name)
    if (!fs.statSync(file).isFile()) continue
    scope.push(file)
    if (!name.endsWith('.agent.md')) {
      add(file, 'agent files end with .agent.md')
      continue
    }
    const text = fs.readFileSync(file, 'utf8')
    const meta = frontmatter(text)
    const expected = name.replace(/\.agent\.md$/, '')
    if (!meta) add(file, 'frontmatter is missing')
    else {
      if (meta.name !== expected) add(file, `name must be ${expected}`)
      if (!meta.description) add(file, 'description is missing')
      if (!meta.tools) add(file, 'tools is missing')
    }
    if (text.length > MAX_AGENT_CHARS) add(file, `agent is longer than ${MAX_AGENT_CHARS} characters`)
    if (lineCount(text) > MAX_AGENT_LINES) add(file, `agent is longer than ${MAX_AGENT_LINES} lines`)
  }

  for (const name of list(skillsDir).filter((n) => n.startsWith(PREFIX))) {
    add(path.join(skillsDir, name), `the kit has no conv- skills: move this into ${SKILL}/ or ${SPRING_SKILL}/`)
  }

  const skillDir = path.join(skillsDir, SKILL)
  const springDir = path.join(skillsDir, SPRING_SKILL)
  const checkSkill = (skillName) => {
    const skillDir = path.join(skillsDir, skillName)
    const skillFile = path.join(skillDir, 'SKILL.md')
    if (!fs.existsSync(skillFile)) add(skillFile, 'SKILL.md is missing')
    else {
      const files = walk(skillDir)
      scope.push(...files)
      const text = fs.readFileSync(skillFile, 'utf8')
      const meta = frontmatter(text)
      if (!meta) add(skillFile, 'frontmatter is missing')
      else {
        if (meta.name !== skillName) add(skillFile, `name must be ${skillName}`)
        if (!meta.description) add(skillFile, 'description is missing')
        else if (meta.description.length > MAX_DESCRIPTION) add(skillFile, `description is longer than ${MAX_DESCRIPTION} characters`)
        if (/:\s/.test(meta.description ?? '') && !/^["']/.test(meta.description)) add(skillFile, 'description has an unquoted ": ", which is invalid YAML')
      }
      if (lineCount(text) > MAX_SKILL_LINES) add(skillFile, `SKILL.md is longer than ${MAX_SKILL_LINES} lines: move detail to references/`)
      const linked = new Set(markdownLinks(text).map((link) => path.resolve(skillDir, link.split('#')[0])))
      for (const file of files) {
        const base = path.basename(file)
        if (base === 'SKILL.md' && file !== skillFile) add(file, 'only one SKILL.md is allowed: name it overview.md')
        else if (base.endsWith('.md') && file !== skillFile && !linked.has(file)) add(file, 'is not linked from SKILL.md')
        if (path.dirname(file) !== path.join(skillDir, 'scripts') || base.startsWith('_')) continue
        const testName = base.endsWith('.mjs') && !base.endsWith('.test.mjs') ? base.replace(/\.mjs$/, '.test.mjs')
          : base.endsWith('.py') && !base.startsWith('test_') ? `test_${base}` : null
        if (testName && !fs.existsSync(path.join(path.dirname(file), testName))) add(file, 'script has no test next to it')
      }
    }
  }
  checkSkill(SKILL)
  checkSkill(SPRING_SKILL)

  if (fs.existsSync(path.join(skillDir, 'SKILL.md'))) {
    const contract = path.join(skillDir, 'references', 'stages.json')
    if (!fs.existsSync(contract)) add(contract, 'stage contract is missing')
    else {
      let stages = []
      try {
        stages = JSON.parse(fs.readFileSync(contract, 'utf8')).stages ?? []
      } catch {
        // reported below as invalid JSON
      }
      for (const stage of stages) {
        if (!stage.instructions || !fs.existsSync(path.join(skillDir, stage.instructions))) add(contract, `stage ${stage.id}: instructions file ${stage.instructions} is missing`)
      }
    }
  }

  for (const name of list(instructionsDir).filter((n) => n.startsWith(PREFIX) && n.endsWith('.instructions.md'))) {
    const file = path.join(instructionsDir, name)
    if (!fs.statSync(file).isFile()) continue
    scope.push(file)
    const meta = frontmatter(fs.readFileSync(file, 'utf8'))
    if (!meta?.applyTo) add(file, 'applyTo is missing')
  }

  if (fs.existsSync(kitDir)) scope.push(...walk(kitDir))

  const seen = new Set()
  for (const file of scope) {
    if (seen.has(file)) continue
    seen.add(file)
    const rel = path.relative(root, file)
    if (rel.endsWith('.json')) {
      try {
        JSON.parse(fs.readFileSync(file, 'utf8'))
      } catch (error) {
        add(file, `invalid JSON: ${error.message}`)
      }
    }
    const textual = /\.(md|json|ya?ml|mjs|sh|ps1|kts|xml|java|ts|py|properties|txt)$/.test(rel) || path.basename(file) === 'Dockerfile'
    if (!textual) continue
    const text = fs.readFileSync(file, 'utf8')
    for (const pattern of SECRET) if (pattern.test(text)) add(file, `looks like a secret (${pattern})`)
    if (/\.(md|json|ya?ml|mjs|py)$/.test(rel) && !path.basename(file).startsWith('verify-conv-kit') && FOREIGN.test(text)) add(file, `works only in another assistant: ${FOREIGN.exec(text)[0]}`)
    if (rel.endsWith('.md')) {
      // `stages/x.md` written as code is a path inside the file's own skill (convert for kit files);
      // `<skill>/x` is always inside convert and `<spring>/x` inside java-spring-conversion.
      const ownDir = file.startsWith(springDir + path.sep) ? springDir : skillDir
      for (const match of text.matchAll(/(?:<(skill|spring)>\/|(?<=`))((?:stages|sources|targets|references|scripts)\/[\w./-]+\.\w+)/g)) {
        const bases = match[1] === 'spring' ? [springDir] : match[1] === 'skill' ? [skillDir] : [ownDir, root]
        if (!bases.some((base) => fs.existsSync(path.join(base, match[2])))) add(file, `skill path ${match[2]} does not exist`)
      }
      for (const link of markdownLinks(text)) {
        if (/^(https?:|mailto:|#)/.test(link)) continue
        const target = path.resolve(path.dirname(file), decodeURIComponent(link.split('#')[0]))
        if (!fs.existsSync(target)) add(file, `broken link ${link}`)
      }
    }
    if (/\.(md|json)$/.test(rel) && path.basename(file) !== 'AGENTS.md') {
      for (const match of text.matchAll(/(?<![\w./-])conv-[a-z0-9]+(?:-[a-z0-9]+)*/g)) {
        const next = text.slice(match.index + match[0].length, match.index + match[0].length + 2)
        if (/^\.[A-Za-z0-9]/.test(next)) continue
        if (!names.has(match[0])) add(file, `mentions ${match[0]}, which is not an agent`)
      }
    }
  }
  return problems
}

export function main(argv) {
  const root = path.resolve(argv[0] ?? path.join(path.dirname(fileURLToPath(import.meta.url)), '../..'))
  const problems = verifyConvKit(root)
  for (const problem of problems) console.error(problem)
  console.log(problems.length === 0 ? 'conversion kit ok' : `${problems.length} problem(s)`)
  return problems.length === 0 ? 0 : 1
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exitCode = main(process.argv.slice(2))
}
