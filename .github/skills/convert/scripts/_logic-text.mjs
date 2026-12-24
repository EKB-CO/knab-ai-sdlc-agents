// Reading source text for logic-ledger.mjs: strings, comments, brackets. Not a parser.

/**
 * Splits text into parts that keep every offset: `code` has comments blanked, `bare` also has the contents of strings
 * blanked, `strings` lists the literals ({ start, end, value }, an interpolated expression is `{}` in value).
 * lang: js, cs or java.
 */
export function lex(text, lang) {
  const code = text.split('')
  const bare = text.split('')
  const strings = []
  const blank = (array, from, to) => {
    for (let i = from; i < to; i += 1) if (array[i] !== '\n') array[i] = ' '
  }
  const escapes = { n: '\n', t: '\t', r: '\r', 0: '\0' }

  function hole(i) {
    // i is just after the opening brace; returns the index after the closing one.
    return scan(i, true) + 1
  }

  function literal(start) {
    let i = start
    let verbatim = false
    let holes = null
    if (lang === 'cs') {
      while (text[i] === '$' || text[i] === '@') {
        if (text[i] === '@') verbatim = true
        else holes = '{'
        i += 1
      }
    }
    const quote = text[i]
    const raw = quote === '"' && lang !== 'js' && text.startsWith('"""', i)
    if (quote === '`') holes = '${'
    const end = raw ? /^"{3,}/.exec(text.slice(i))[0] : quote
    i += end.length
    let value = ''
    let from = i
    while (i < text.length) {
      if (text.startsWith(end, i)) {
        if (verbatim && !raw && text[i + 1] === '"') {
          value += '"'
          i += 2
          continue
        }
        break
      }
      if (text[i] === '\n' && !raw && !verbatim && quote !== '`') break
      if (holes === '{' && text.startsWith('{{', i)) {
        value += '{'
        i += 2
      } else if (holes && text.startsWith(holes, i)) {
        blank(bare, from, i)
        i = hole(i + holes.length)
        value += '{}'
        from = i
      } else if (text[i] === '\\' && !raw && !verbatim) {
        value += escapes[text[i + 1]] ?? text[i + 1] ?? ''
        i += 2
      } else {
        value += text[i]
        i += 1
      }
    }
    blank(bare, from, i)
    const stop = Math.min(text.length, text.startsWith(end, i) ? i + end.length : i)
    if (quote !== "'" || lang === 'js') strings.push({ start, end: stop, value })
    return stop
  }

  const regexAllowed = (i) => {
    const before = text.slice(Math.max(0, i - 40), i).trimEnd()
    return before === '' || /[([{,;=:!&|?+\-*%~^<>]$|\b(?:return|typeof|case|in|of)$/.test(before)
  }

  function scan(start, stopAtBrace) {
    let i = start
    let depth = 0
    while (i < text.length) {
      const c = text[i]
      const two = text.slice(i, i + 2)
      if (two === '//' || two === '/*') {
        const found = two === '//' ? text.indexOf('\n', i) : text.indexOf('*/', i + 2)
        const end = found === -1 ? text.length : two === '//' ? found : found + 2
        blank(code, i, end)
        blank(bare, i, end)
        i = end
      } else if (lang === 'js' && c === '/' && regexAllowed(i)) {
        const match = /^\/(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n[])+\//.exec(text.slice(i, i + 2000))
        if (match) blank(bare, i + 1, i + match[0].length - 1)
        i += match ? match[0].length : 1
      } else if (c === '"' || c === "'" || (c === '`' && lang === 'js') || (lang === 'cs' && /^[$@]+"/.test(text.slice(i, i + 6)))) {
        i = literal(i)
      } else {
        if (c === '{') depth += 1
        if (c === '}') {
          if (stopAtBrace && depth === 0) return i
          depth -= 1
        }
        i += 1
      }
    }
    return i
  }

  scan(0, false)
  strings.sort((a, b) => a.start - b.start)
  return { text, code: code.join(''), bare: bare.join(''), strings }
}

const CLOSING = { '(': ')', '[': ']', '{': '}' }

/** Index of the bracket that closes the one at `open` (bare text), or the end of the text. */
export function closing(bare, open) {
  let depth = 0
  for (let i = open; i < bare.length; i += 1) {
    if (bare[i] === bare[open]) depth += 1
    else if (bare[i] === CLOSING[bare[open]] && --depth === 0) return i
  }
  return bare.length
}

/** Index of the bracket that opens the one at `close`. */
export function opening(bare, close) {
  const open = Object.keys(CLOSING).find((key) => CLOSING[key] === bare[close])
  let depth = 0
  for (let i = close; i >= 0; i -= 1) {
    if (bare[i] === bare[close]) depth += 1
    else if (bare[i] === open && --depth === 0) return i
  }
  return -1
}

/** Offsets [start, end] of the comma separated parts between `from` and `to`. */
export function split(bare, from, to) {
  const parts = []
  let depth = 0
  let start = from
  for (let i = from; i < to; i += 1) {
    if ('([{'.includes(bare[i])) depth += 1
    else if (')]}'.includes(bare[i])) depth -= 1
    else if (bare[i] === ',' && depth === 0) {
      parts.push([start, i])
      start = i + 1
    }
  }
  if (bare.slice(start, to).trim() !== '') parts.push([start, to])
  return parts
}

/** Arguments of the call whose bracket is at `open`. */
export const argumentsAt = (lexed, open) => split(lexed.bare, open + 1, closing(lexed.bare, open))

/** The literal that is the whole of [start, end], or null. */
export function literalIn(lexed, [start, end]) {
  const only = lexed.strings.filter((s) => s.start >= start && s.end <= end)
  const first = only[0]
  return first && lexed.code.slice(start, first.start).trim() === '' && lexed.code.slice(first.end, end).trim() === '' ? first.value : null
}

/** Literals between `from` and `to` that are not inside a nested bracket. */
export function directStrings(lexed, from, to) {
  return lexed.strings.filter((s) => {
    if (s.start < from || s.end > to) return false
    let depth = 0
    for (let i = from; i < s.start; i += 1) {
      if ('([{'.includes(lexed.bare[i])) depth += 1
      else if (')]}'.includes(lexed.bare[i])) depth -= 1
    }
    return depth === 0
  })
}

export const lineAt = (text, offset) => text.slice(0, offset).split('\n').length

/** `/items/:id/` and `/items/{id:int}` both become `/items/{}`. */
export function canonicalPath(...parts) {
  const joined = `/${parts.join('/')}`
    .replace(/\{[^}]*\}/g, '{}')
    .replace(/:\w+(?:\([^)]*\))?[?*+]?/g, '{}')
    .replace(/\/+/g, '/')
  return joined.length > 1 ? joined.replace(/\/$/, '') : joined
}

/** Classes as { name, header, open, end }, innermost last when sorted by open. */
export function classes(lexed, keywords = 'class|struct|record|interface') {
  const found = []
  for (const match of lexed.bare.matchAll(new RegExp(`\\b(?:${keywords})\\s+(?:struct\\s+|class\\s+)?([A-Za-z_$][\\w$]*)`, 'g'))) {
    let open = match.index + match[0].length
    while (open < lexed.bare.length && !'{;'.includes(lexed.bare[open])) open = lexed.bare[open] === '(' ? closing(lexed.bare, open) + 1 : open + 1
    if (lexed.bare[open] !== '{') continue
    found.push({ name: match[1], index: match.index, header: lexed.code.slice(match.index, open), open, end: closing(lexed.bare, open) })
  }
  return found
}

export const enclosing = (ranges, offset) => ranges.filter((r) => r.open < offset && offset < r.end).pop() ?? null
