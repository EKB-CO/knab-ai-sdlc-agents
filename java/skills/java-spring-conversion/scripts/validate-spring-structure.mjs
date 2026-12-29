#!/usr/bin/env node
// Spring target structure checks. No dependencies.
//
//   node validate-spring-structure.mjs <target-root>
//
// Catches monolithic Application.java files, misplaced classes and code that is not idiomatic Spring
// (targets/spring/code-style.md) before a converted backend can be marked done.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import { styleProblems } from './_spring-style.mjs'

const STEREOTYPES = [
  ['@RestController', 'web'],
  ['@Controller', 'web'],
  ['@RestControllerAdvice', 'web'],
  ['@ControllerAdvice', 'web'],
  ['@Service', 'service'],
  ['@Repository', 'repository'],
  ['@Entity', 'entity'],
]

const FORBIDDEN_LAYER_DEPENDENCIES = {
  web: ['repository', 'entity'],
  service: ['web'],
  repository: ['web', 'service'],
}

function walk(dir, found = []) {
  if (!fs.existsSync(dir)) return found
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name)
    if (entry.isDirectory()) walk(full, found)
    else if (entry.name.endsWith('.java')) found.push(full)
  }
  return found
}

function packageName(text) {
  return /^\s*package\s+([A-Za-z_][\w.]*)\s*;/m.exec(text)?.[1] ?? null
}

function topLevelTypes(text) {
  const withoutComments = text.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '')
  return [...withoutComments.matchAll(/^(?:public\s+|abstract\s+|final\s+|sealed\s+|non-sealed\s+)*?(?:class|interface|enum|record|@interface)\s+([A-Za-z_]\w*)/gm)].map(
    (match) => match[1],
  )
}

function relativePackage(basePackage, pkg) {
  if (!basePackage || !pkg || pkg === basePackage) return ''
  return pkg.startsWith(`${basePackage}.`) ? pkg.slice(basePackage.length + 1) : null
}

function packageLayer(relPkg) {
  return relPkg === null ? null : relPkg.split('.')[0] || ''
}

function importsLayer(text, basePackage, layer) {
  if (!basePackage) return false
  const escaped = basePackage.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  return new RegExp(`^\\s*import\\s+(?:static\\s+)?${escaped}\\.${layer}\\.`, 'm').test(text)
}

function referencesLayer(text, basePackage, layer) {
  if (!basePackage) return false
  const escaped = basePackage.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  return new RegExp(`${escaped}\\.${layer}\\.`).test(text)
}

function annotationPattern(annotation) {
  const simple = annotation.slice(1)
  return new RegExp(`@(?:[A-Za-z_]\\w*\\.)*${simple}\\b`)
}

function basePackageFrom(files) {
  // A business type can have the same suffix, such as entity/JobApplication.java: the annotation decides, then the depth.
  const candidates = files
    .filter((file) => file.endsWith('Application.java'))
    .map((file) => fs.readFileSync(file, 'utf8'))
    .map((text) => ({ pkg: packageName(text), boot: annotationPattern('@SpringBootApplication').test(text) }))
    .filter(({ pkg }) => pkg)
    .sort((a, b) => b.boot - a.boot || a.pkg.split('.').length - b.pkg.split('.').length)
  return candidates[0]?.pkg ?? null
}

export function validateSpringStructure(root, options = {}) {
  const problems = []
  const add = (file, message) => problems.push(`${path.relative(root, file) || '.'}: ${message}`)
  const mainJava = path.join(root, 'src', 'main', 'java')
  if (!fs.existsSync(mainJava)) return [`${path.relative(root, mainJava) || mainJava}: src/main/java is missing`]

  const files = walk(mainJava)
  const basePackage = options.basePackage ?? basePackageFrom(files)
  if (!basePackage) problems.push('src/main/java: no *Application.java with a package declaration found to identify the base package')

  const sources = []
  for (const file of files) {
    const text = fs.readFileSync(file, 'utf8')
    const name = path.basename(file)
    const pkg = packageName(text)
    const types = topLevelTypes(text)
    const relPkg = relativePackage(basePackage, pkg)
    const layer = packageLayer(relPkg)
    sources.push({ file, name, layer, text })

    if (!pkg) add(file, 'package declaration is missing')
    if (types.length > 1) add(file, `contains multiple top-level types (${types.join(', ')})`)
    if (types.length === 1 && name !== 'package-info.java' && `${types[0]}.java` !== name) {
      add(file, `file name must match top-level type ${types[0]}`)
    }

    if (basePackage && relPkg === '' && name !== 'package-info.java' && !name.endsWith('Application.java')) {
      add(file, 'implementation classes must not live in the root package')
    }

    for (const forbidden of FORBIDDEN_LAYER_DEPENDENCIES[layer] ?? []) {
      if (importsLayer(text, basePackage, forbidden) || referencesLayer(text, basePackage, forbidden)) {
        add(file, `${layer} classes must not depend on the ${forbidden} package`)
      }
    }
    if (layer === 'web' && /import\s+org\.springframework\.jdbc\.|import\s+jakarta\.persistence\.|import\s+javax\.sql\./.test(text)) {
      add(file, 'web classes must not use JDBC, JPA or DataSource APIs directly; move persistence to repository/service units')
    }

    if (relPkg === '' && name.endsWith('Application.java')) {
      if (!annotationPattern('@SpringBootApplication').test(text)) add(file, 'Application.java must be only the Spring Boot bootstrap class')
      for (const [annotation] of STEREOTYPES) {
        if (annotation !== '@Controller' && annotationPattern(annotation).test(text)) {
          add(file, `Application.java must not contain ${annotation} implementation code`)
        }
      }
      if (/@(?:Get|Post|Put|Patch|Delete|Request)Mapping\b/.test(text)) {
        add(file, 'Application.java must not contain request mappings')
      }
    }

    for (const [annotation, expected] of STEREOTYPES) {
      if (!annotationPattern(annotation).test(text)) continue
      if (relPkg === null || relPkg.split('.')[0] !== expected) {
        add(file, `${annotation} classes must be under the ${expected} package`)
      }
    }

    if (/extends\s+JpaRepository\b/.test(text) && relPkg?.split('.')[0] !== 'repository') {
      add(file, 'JpaRepository interfaces must be under the repository package')
    }
  }

  styleProblems(sources, add)
  return problems
}

export function main(argv) {
  const root = path.resolve(argv[0] ?? '.')
  const problems = validateSpringStructure(root)
  for (const problem of problems) console.error(problem)
  console.log(problems.length === 0 ? 'spring structure ok' : `${problems.length} problem(s)`)
  return problems.length === 0 ? 0 : 3
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exitCode = main(process.argv.slice(2))
}
