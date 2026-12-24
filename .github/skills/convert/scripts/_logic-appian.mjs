// Finds rules, constants, integrations, web APIs, process steps, data types and tables in an unpacked Appian export.
import { tablesIn } from './_logic-node.mjs'

const OTHER = new Set(['rulesFolder', 'folder', 'document', 'communityKnowledgeCenter', 'report', 'site', 'group', 'groupType', 'processModelFolder', 'application', 'recordType', 'dataStore', 'connectedSystem', 'translationSet', 'tempoReport', 'portal', 'feed'])
const decode = (text) => text.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&amp;/g, '&').trim()

/** Content of the first <tag>; for a text per locale the English one, else the first. */
function value(xml, tag) {
  const inner = new RegExp(`<(?:\\w+:)?${tag}(?:\\s[^>]*)?>([\\s\\S]*?)</(?:\\w+:)?${tag}>`).exec(xml)?.[1]
  if (inner === undefined) return null
  if (!/<value>/.test(inner)) return decode(inner.replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, '$1'))
  const english = /<locale[^>]*lang="en"[^>]*\/?>[\s\S]*?<value>([\s\S]*?)<\/value>/.exec(inner)
  return decode((english ?? /<value>([\s\S]*?)<\/value>/.exec(inner))[1])
}

/** An expression that decides something. */
const DECIDES = /\b(?:if|choose)\s*\(|\ba!match\s*\(/

export function extractAppian(files) {
  const items = []
  const unclear = []
  const ignored = []
  for (const { file, text } of files) {
    const push = (type, name, offset = 0) => items.push({ type, name, file, offset })
    const report = (why) => unclear.push({ file, line: 1, why })
    if (file.endsWith('.sql')) {
      for (const t of tablesIn(text.replace(/--[^\n]*/g, (c) => ' '.repeat(c.length)))) push('table', t.name, t.offset)
      continue
    }
    if (file.endsWith('.xsd')) {
      for (const m of text.matchAll(/<(?:\w+:)?complexType\s[^>]*name="([^"]+)"/g)) push('datatype', m[1], m.index)
      continue
    }
    if (/(?:^|\/)META-INF\//.test(file)) continue
    const tags = [...text.matchAll(/<(?!\?|!|\/)(?:\w+:)?(\w+)/g)].slice(0, 12).map((m) => m[1])
    const root = tags.filter((tag) => tag !== 'versionUuid').find((tag) => !/Haul$/.test(tag))
    const name = value(text, 'name') ?? /<\w+\s[^>]*\bname="([^"]+)"/.exec(text)?.[1]
    if (root === 'rule' || root === 'expressionRule') {
      if (value(text, 'preferredEditor') === 'interface') ignored.push({ file, why: 'interface: belongs to the UI slice' })
      else push('function', name)
    } else if (root === 'interface') ignored.push({ file, why: 'interface: belongs to the UI slice' })
    else if (root === 'constant') push('constant', name)
    else if (root === 'outboundIntegration' || root === 'integration') push('integration', name)
    else if (root === 'webApi') {
      const alias = value(text, 'urlAlias') ?? value(text, 'path')
      const method = value(text, 'httpMethod') ?? value(text, 'method')
      if (alias && method) push('endpoint', `${method.toUpperCase()} ${/suite\/webapi/.test(alias) ? `/${alias.replace(/^\//, '')}` : `/suite/webapi/${alias.replace(/^\//, '')}`}`)
      else report(`web API ${name}: its path or method was not found`)
    } else if (root === 'process_model_port' || root === 'processModel') {
      const model = value(/<meta>[\s\S]*?<\/meta>/.exec(text)?.[0] ?? text, 'name') ?? name
      for (const m of text.matchAll(/<node\s[^>]*>[\s\S]*?<\/node>/g)) {
        if (/<local-id>\s*core\.[01]\s*</.test(m[0])) continue // start and end events
        push('step', `${model}/${value(m[0], 'fname') ?? value(m[0], 'name') ?? 'node'}`, m.index)
      }
    } else if (OTHER.has(root) && DECIDES.test(text)) report(`${root} ${name}: holds expressions with conditions`)
    else if (OTHER.has(root)) ignored.push({ file, why: `${root}: holds no logic of its own` })
    else report(`unknown object ${root ?? '<none>'}`)
  }
  return { items, unclear, ignored, imports: null }
}
