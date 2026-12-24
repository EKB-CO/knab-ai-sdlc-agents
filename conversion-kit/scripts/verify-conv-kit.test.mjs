import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { test } from 'node:test'

import { main, verifyConvKit } from './verify-conv-kit.mjs'

function write(root, rel, text) {
  const file = path.join(root, rel)
  fs.mkdirSync(path.dirname(file), { recursive: true })
  fs.writeFileSync(file, text)
}

const SKILL = '---\nname: convert\ndescription: Demo.\n---\n\nSee [ref](references/a.md) and [one](stages/01-one.md).\n'

function miniKit() {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'verify-conv-kit-'))
  write(root, '.github/agents/conv-lead.agent.md', '---\nname: conv-lead\ndescription: Lead.\ntools: [read]\n---\n\nRead `stages/01-one.md`.\n')
  write(root, '.github/agents/java-developer.agent.md', '---\nname: java-developer\ndescription: Existing.\n---\n')
  write(root, '.github/skills/convert/SKILL.md', SKILL)
  write(root, '.github/skills/convert/references/a.md', '# A\n')
  write(root, '.github/skills/convert/stages/01-one.md', '# One\n')
  write(root, '.github/skills/convert/references/stages.json', '{"stages":[{"id":"one","instructions":"stages/01-one.md"}]}')
  write(root, '.github/skills/java-spring-conversion/SKILL.md', '---\nname: java-spring-conversion\ndescription: Spring.\n---\n\nSee [rules](targets/spring/rules.md).\n')
  write(root, '.github/skills/java-spring-conversion/targets/spring/rules.md', '# Rules\n\n`<skill>/references/a.md`\n')
  write(root, '.github/skills/net-to-java-migration/SKILL.md', '---\nname: net-to-java-migration\ndescription: Existing.\n---\n')
  write(root, '.github/agents/net-to-java-migration.agent.md', '---\nname: net-to-java-migration\ndescription: Existing agent.\n---\n')
  write(root, '.github/instructions/conv-demo.instructions.md', '---\napplyTo: "**"\n---\n\nText.\n')
  write(root, '.github/instructions/java.instructions.md', '---\ndescription: not a kit file\n---\n')
  write(root, 'conversion-kit/README.md', '# kit\n\n[workflow](docs/WORKFLOW.md)\n')
  write(root, 'conversion-kit/docs/WORKFLOW.md', '# W\n')
  return root
}

test('a minimal kit is clean and existing library names are not checked', () => {
  assert.deepEqual(verifyConvKit(miniKit()), [])
})

test('one SKILL.md per skill: old conv- skills, nested SKILL.md and unlinked files are reported', () => {
  const root = miniKit()
  write(root, '.github/skills/conv-old/SKILL.md', '---\nname: conv-old\ndescription: x\n---\n')
  write(root, '.github/skills/convert/sources/node/SKILL.md', '# nested\n')
  write(root, '.github/skills/convert/sources/node/lost.md', '# lost\n')
  const problems = verifyConvKit(root).join('\n')
  assert.match(problems, /conv-old: the kit has no conv- skills/)
  assert.match(problems, /only one SKILL\.md is allowed/)
  assert.match(problems, /lost\.md: is not linked from SKILL\.md/)
})

test('Copilot format limits, stage files, skill paths and foreign syntax are checked', () => {
  const root = miniKit()
  write(root, '.github/skills/convert/SKILL.md', SKILL.replace('Demo.', 'x'.repeat(1025)))
  write(root, '.github/skills/convert/references/stages.json', '{"stages":[{"id":"two","instructions":"stages/02-two.md"}]}')
  write(root, '.github/agents/conv-long.agent.md', '---\nname: conv-long\ndescription: x\ntools: [read]\n---\n' + 'x'.repeat(30001))
  write(root, '.github/skills/convert/references/a.md', 'Run `node <skill>/scripts/gone.mjs` in ${CLAUDE_' + 'SKILL_DIR}.\n')
  const problems = verifyConvKit(root).join('\n')
  assert.match(problems, /description is longer than 1024/)
  assert.match(problems, /stage two: instructions file stages\/02-two\.md is missing/)
  assert.match(problems, /agent is longer than 30000 characters/)
  assert.match(problems, /skill path scripts\/gone\.mjs does not exist/)
  assert.match(problems, /works only in another assistant: CLAUDE_SKILL_DIR/)
})

test('the java-spring-conversion skill is required and checked like the convert skill', () => {
  const root = miniKit()
  const spring = '.github/skills/java-spring-conversion'
  write(root, `${spring}/lost.md`, '# lost\n')
  write(root, `${spring}/scripts/tool.mjs`, 'export {}\n')
  write(root, `${spring}/targets/spring/rules.md`, '[gone](missing.md) `<skill>/targets/spring/rules.md` `references/a.md`\n')
  write(root, '.github/skills/convert/references/a.md', '`<spring>/targets/spring/rules.md` `<spring>/references/a.md` `targets/spring/rules.md`\n')
  const problems = verifyConvKit(root).map((p) => p.replaceAll('\\', '/'))
  assert.deepEqual(problems.sort(), [
    '.github/skills/convert/references/a.md: skill path references/a.md does not exist',
    '.github/skills/convert/references/a.md: skill path targets/spring/rules.md does not exist',
    `${spring}/lost.md: is not linked from SKILL.md`,
    `${spring}/scripts/tool.mjs: script has no test next to it`,
    `${spring}/targets/spring/rules.md: broken link missing.md`,
    `${spring}/targets/spring/rules.md: skill path references/a.md does not exist`,
    `${spring}/targets/spring/rules.md: skill path targets/spring/rules.md does not exist`,
  ])
  fs.rmSync(path.join(root, spring), { recursive: true })
  assert.match(verifyConvKit(root).join('\n'), /java-spring-conversion.SKILL\.md: SKILL\.md is missing/)
})

test('a missing conversion-kit folder is a problem', () => {
  const root = miniKit()
  fs.rmSync(path.join(root, 'conversion-kit'), { recursive: true })
  const problems = verifyConvKit(root).join('\n')
  assert.match(problems, /conversion-kit folder is missing/)
})

test('frontmatter, links, json, tests, mentions and secrets are checked on kit files only', () => {
  const root = miniKit()
  write(root, '.github/agents/other.agent.md', '---\nname: wrong\ndescription: x\n---\n')
  write(root, '.github/skills/convert/SKILL.md', SKILL.replace('name: convert', 'name: other') + '\n[gone](missing.md) and conv-ghost.\n')
  write(root, '.github/skills/convert/scripts/tool.mjs', 'export {}\n')
  write(root, '.github/skills/convert/scripts/tool.py', 'pass\n')
  write(root, '.github/skills/convert/templates/x.json', '{ nope')
  write(root, '.github/instructions/conv-no-apply.instructions.md', '---\ndescription: x\n---\n')
  const fakeToken = 'ghp_' + 'a1'.repeat(15)
  write(root, 'conversion-kit/docs/note.md', `token ${fakeToken} and \`conv-state.mjs\` and [ok](../README.md)\n`)
  const problems = verifyConvKit(root).join('\n')
  assert.doesNotMatch(problems, /other\.agent\.md/)
  assert.match(problems, /convert[\\/]SKILL\.md: name must be convert/)
  assert.match(problems, /broken link missing\.md/)
  assert.match(problems, /mentions conv-ghost/)
  assert.match(problems, /tool\.mjs: script has no test/)
  assert.match(problems, /tool\.py: script has no test/)
  assert.match(problems, /x\.json: invalid JSON/)
  assert.match(problems, /conv-no-apply\.instructions\.md: applyTo is missing/)
  assert.match(problems, /docs[\\/]note\.md: looks like a secret/)
  assert.doesNotMatch(problems, /note\.md: broken link/)
  assert.doesNotMatch(problems, /note\.md: mentions/)
})

test('kit skills and agents respect the size budgets', () => {
  const root = miniKit()
  write(root, '.github/skills/convert/SKILL.md', SKILL + 'line\n'.repeat(130))
  write(root, '.github/agents/conv-lead.agent.md', '---\nname: conv-lead\ndescription: Lead.\ntools: [read]\n---\n' + 'line\n'.repeat(70))
  const problems = verifyConvKit(root).join('\n')
  assert.match(problems, /SKILL\.md is longer than 120 lines/)
  assert.match(problems, /agent is longer than 60 lines/)
})

test('the kit in this library passes', () => {
  const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')
  assert.deepEqual(verifyConvKit(root), [])
})

test('main prints a verdict and returns the exit code', () => {
  const log = console.log
  const error = console.error
  console.log = () => {}
  console.error = () => {}
  try {
    assert.equal(main([miniKit()]), 0)
    const root = miniKit()
    write(root, 'conversion-kit/x.json', '{')
    assert.equal(main([root]), 1)
  } finally {
    console.log = log
    console.error = error
  }
})
