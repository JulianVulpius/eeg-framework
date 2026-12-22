import { arrowsAsIcons } from './iconText'

const ESCAPES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }
export const escapeHtml = (text) => String(text ?? '').replace(/[&<>"']/g, c => ESCAPES[c])

const HEADING = /^(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$/
const RULE = /^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$/
const QUOTE = /^ {0,3}>/
const ITEM = /^( *)([*+-]|\d{1,9}[.)])[ \t]+(.*)$/
const TABLE_SEPARATOR = /^ *\|?(?: *:?-{3,}:? *\|)+ *:?-{0,}:? *\|? *$/

export function plainText(markdown) {
  return String(markdown || '')
    .replace(/`([^`]*)`/g, '$1')
    .replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
    .replace(/\*\*([^*]+)\*\*/g, '$1')
    .replace(/(^|[^*\w])\*([^*\s][^*]*?)\*(?![*\w])/g, '$1$2')
    .trim()
}

export const EXPLICIT_ID = /[ \t]*\{#([a-z0-9-]+)\}[ \t]*$/

export function slugify(text) {
  const slug = String(text || '').toLowerCase().replace(/ß/g, 'ss')
    .normalize('NFKD').replace(/[̀-ͯ]/g, '')
    .replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '')
  return slug || 'abschnitt'
}

function link(label, target, options) {
  const url = target.trim()
  if (/^https?:\/\//i.test(url) || /^mailto:/i.test(url)) {
    return `<a href="${escapeHtml(url)}" target="_blank" rel="noopener noreferrer">${label}</a>`
  }
  if (url.startsWith('#')) return `<a href="${escapeHtml(url)}">${label}</a>`
  const file = url.startsWith('../') ? url.slice(3) : `docs/${url}`
  const title = options.fileTitle ? options.fileTitle(file) : file
  return `<span class="md-file" title="${escapeHtml(title)}">${label}</span>`
}

const IMAGE = /^(?:\.\.\/)?bilder\/(de|en)\/([a-z0-9-]+)\.png$/

function image(alt, target, options) {
  const match = IMAGE.exec(target.trim())
  const url = match && options.image ? options.image(`${match[1]}/${match[2]}.png`) : ''
  const label = escapeHtml(alt)
  return url ? `<img class="md-image" src="${escapeHtml(url)}" alt="${label}" width="1280" height="800" loading="lazy">`
    : `<span class="md-image-missing">${label}</span>`
}

const emphasis = (escaped) => escaped
  .replace(/\*\*([^*]+?)\*\*/g, '<strong>$1</strong>')
  .replace(/(^|[^*\w])\*([^*\s][^*]*?)\*(?![*\w])/g, '$1<em>$2</em>')

export function renderInline(text, options = {}) {
  const parts = []
  const keep = (html) => `\u0000${parts.push(html) - 1}\u0000`
  let source = String(text ?? '').replace(/\u0000/g, '')
  source = source.replace(/`([^`]+)`/g, (_, code) => keep(`<code>${escapeHtml(code)}</code>`))
  source = source.replace(/!\[([^\]]*)\]\(([^)\s]+)\)/g, (_, alt, target) => keep(image(alt, target, options)))
  source = source.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g,
    (_, label, target) => keep(link(arrowsAsIcons(emphasis(escapeHtml(label))), target, options)))
  const restore = (html) => html.replace(/\u0000(\d+)\u0000/g, (_, index) => restore(parts[Number(index)]))
  return restore(arrowsAsIcons(emphasis(escapeHtml(source))))
}

const cells = (row) => row.trim().replace(/\\\|/g, '\u0001').replace(/^\|/, '').replace(/\|$/, '')
  .split('|').map(cell => cell.trim().replace(/\u0001/g, '|'))

function alignments(separator) {
  return cells(separator).map(cell => {
    const left = cell.startsWith(':')
    const right = cell.endsWith(':')
    if (left && right) return 'center'
    return right ? 'right' : ''
  })
}

const isBlank = (line) => !line || !line.trim()
const startsBlock = (line) => HEADING.test(line) || RULE.test(line) || QUOTE.test(line) || /^[*+-][ \t]|^\d{1,9}[.)][ \t]/.test(line)
const indentOf = (line) => line.length - line.trimStart().length

function dedent(lines, width) {
  return lines.map(line => (indentOf(line) >= width ? line.slice(width) : line.trimStart()))
}

function renderBlocks(lines, context) {
  const out = []
  let i = 0
  while (i < lines.length) {
    const line = lines[i]
    if (isBlank(line)) { i++; continue }

    const heading = HEADING.exec(line)
    if (heading) {
      const level = heading[1].length
      const named = EXPLICIT_ID.exec(heading[2])
      const title = named ? heading[2].slice(0, named.index) : heading[2]
      const text = plainText(title)
      let id = named ? named[1] : slugify(text)
      const seen = context.ids.get(id) || 0
      context.ids.set(id, seen + 1)
      if (seen) id = `${id}-${seen + 1}`
      if (level === 2) context.onSection(id, text)
      out.push(`<h${level} id="${id}">${renderInline(title, context.options)}</h${level}>`)
      i++
      continue
    }

    if (RULE.test(line)) { out.push('<hr>'); i++; continue }

    if (QUOTE.test(line)) {
      const inner = []
      while (i < lines.length && QUOTE.test(lines[i])) inner.push(lines[i++].replace(/^ {0,3}> ?/, ''))
      out.push(`<blockquote>${renderBlocks(inner, context)}</blockquote>`)
      continue
    }

    if (line.trim().startsWith('|') && i + 1 < lines.length && TABLE_SEPARATOR.test(lines[i + 1])) {
      const head = cells(line)
      const align = alignments(lines[i + 1])
      const style = (column) => (align[column] ? ` style="text-align: ${align[column]}"` : '')
      i += 2
      const rows = []
      while (i < lines.length && lines[i].trim().startsWith('|')) rows.push(cells(lines[i++]))
      const th = head.map((cell, c) => `<th${style(c)}>${renderInline(cell, context.options)}</th>`).join('')
      const body = rows.map(row => `<tr>${head.map((_, c) => `<td${style(c)}>${renderInline(row[c] || '', context.options)}</td>`).join('')}</tr>`).join('')
      out.push(`<div class="table-container"><table class="data-table"><thead><tr>${th}</tr></thead><tbody>${body}</tbody></table></div>`)
      continue
    }

    const first = ITEM.exec(line)
    if (first) {
      const ordered = /\d/.test(first[2])
      const baseIndent = first[1].length
      const items = []
      while (i < lines.length) {
        const match = ITEM.exec(lines[i])
        if (!match || match[1].length !== baseIndent || /\d/.test(match[2]) !== ordered) break
        const width = match[0].length - match[3].length
        const body = [match[3]]
        i++
        while (i < lines.length) {
          const next = lines[i]
          if (isBlank(next)) {
            const after = lines.slice(i + 1).find(l => !isBlank(l))
            if (after !== undefined && (indentOf(after) > baseIndent || ITEM.test(after))) {
              const nextItem = ITEM.exec(after)
              if (nextItem && nextItem[1].length === baseIndent) { i++; break }
              body.push('')
              i++
              continue
            }
            break
          }
          const nested = ITEM.exec(next)
          if (nested && nested[1].length <= baseIndent) break
          if (indentOf(next) <= baseIndent && (startsBlock(next.trimStart()) || next.trim().startsWith('|'))) break
          if (indentOf(next) <= baseIndent && !nested) { body.push(next.trim()); i++; continue }
          body.push(next)
          i++
        }
        const content = dedent(body, width)
        const simple = content.every(l => !isBlank(l) && !ITEM.test(l) && !startsBlock(l))
        items.push(simple ? renderInline(content.map(l => l.trim()).join(' '), context.options)
          : renderBlocks(content, context))
      }
      const start = ordered ? parseInt(first[2], 10) : 1
      const tag = ordered ? 'ol' : 'ul'
      out.push(`<${tag}${ordered && start !== 1 ? ` start="${start}"` : ''}>${items.map(item => `<li>${item}</li>`).join('')}</${tag}>`)
      continue
    }

    const paragraph = []
    while (i < lines.length && !isBlank(lines[i]) && !(paragraph.length && startsBlock(lines[i])) &&
           !(paragraph.length && lines[i].trim().startsWith('|') && TABLE_SEPARATOR.test(lines[i + 1] || ''))) {
      paragraph.push(lines[i++].trim())
    }
    out.push(`<p>${renderInline(paragraph.join(' '), context.options)}</p>`)
  }
  return out.join('\n')
}

export function renderMarkdown(source, options = {}) {
  const lines = String(source ?? '').replace(/\r\n?/g, '\n').split('\n')
  const sections = []
  let current = { id: 'start', title: '', lines: [] }
  for (const line of lines) {
    if (/^##[ \t]/.test(line)) {
      sections.push(current)
      current = { id: '', title: '', lines: [line] }
    } else {
      current.lines.push(line)
    }
  }
  sections.push(current)
  const context = { ids: new Map(), options, onSection: () => {} }
  return sections.filter(section => section.lines.some(l => !isBlank(l))).map(section => {
    context.onSection = (id, title) => {
      if (!section.id) Object.assign(section, { id, title })
    }
    const html = renderBlocks(section.lines, context)
    const text = plainText(section.lines.join('\n')).replace(/\{#[a-z0-9-]+\}/g, ' ').replace(/[|#>*]/g, ' ')
      .replace(/\s+/g, ' ').toLowerCase()
    return { id: section.id || 'start', title: section.title, html, text }
  })
}
