import { arrowsAsIcons } from '@/utils/ui/iconText'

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

const ANCHOR_BEFORE_HEADING = /^<a id="([a-z0-9-]+)"><\/a>\n+(#{1,6}[ \t].*)$/gm
export const namedHeadings = (source) => String(source ?? '').replace(/\r\n?/g, '\n').replace(ANCHOR_BEFORE_HEADING, '$2 {#$1}')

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
const startsBlock = (line) => HEADING.test(line) || RULE.test(line) || QUOTE.test(line) || /^ {0,3}([*+-]|\d{1,9}[.)])[ \t]/.test(line)
const indentOf = (line) => line.length - line.trimStart().length

const isTableRow = (line) => line.trim().startsWith('|')
const isTableHead = (lines, at) => isTableRow(lines[at]) && TABLE_SEPARATOR.test(lines[at + 1] || '')

function dedent(lines, width) {
  return lines.map(line => (indentOf(line) >= width ? line.slice(width) : line.trimStart()))
}

function uniqueId(id, ids) {
  const seen = ids.get(id) || 0
  ids.set(id, seen + 1)
  return seen ? `${id}-${seen + 1}` : id
}

function headingBlock(reader, context) {
  const heading = HEADING.exec(reader.lines[reader.at])
  if (!heading) return null
  reader.at++
  const level = heading[1].length
  const named = EXPLICIT_ID.exec(heading[2])
  const title = named ? heading[2].slice(0, named.index) : heading[2]
  const text = plainText(title)
  const id = uniqueId(named ? named[1] : slugify(text), context.ids)
  if (level === 2) context.onSection(id, text)
  return `<h${level} id="${id}">${renderInline(title, context.options)}</h${level}>`
}

function ruleBlock(reader) {
  if (!RULE.test(reader.lines[reader.at])) return null
  reader.at++
  return '<hr>'
}

function quoteBlock(reader, context) {
  const inner = []
  while (QUOTE.test(reader.lines[reader.at] ?? '')) inner.push(reader.lines[reader.at++].replace(/^ {0,3}> ?/, ''))
  return inner.length ? `<blockquote>${renderBlocks(inner, context)}</blockquote>` : null
}

function tableBlock(reader, context) {
  const { lines } = reader
  if (!isTableHead(lines, reader.at)) return null
  const head = cells(lines[reader.at])
  const align = alignments(lines[reader.at + 1])
  reader.at += 2
  const rows = []
  while (reader.at < lines.length && isTableRow(lines[reader.at])) rows.push(cells(lines[reader.at++]))
  const row = (tag, values) => head.map((_, column) => {
    const style = align[column] ? ` style="text-align: ${align[column]}"` : ''
    return `<${tag}${style}>${renderInline(values[column] || '', context.options)}</${tag}>`
  }).join('')
  const body = rows.map(values => `<tr>${row('td', values)}</tr>`).join('')
  return `<div class="table-container"><table class="data-table"><thead><tr>${row('th', head)}</tr></thead><tbody>${body}</tbody></table></div>`
}

function endsItem(line, indent) {
  const nested = ITEM.exec(line)
  if (nested) return nested[1].length <= indent
  return indentOf(line) <= indent && (startsBlock(line.trimStart()) || isTableRow(line))
}

function itemLines(reader, indent) {
  const { lines } = reader
  const body = []
  for (; reader.at < lines.length; reader.at++) {
    const line = lines[reader.at]
    if (!isBlank(line)) {
      if (endsItem(line, indent)) break
      body.push(indentOf(line) <= indent ? line.trim() : line)
      continue
    }
    const after = lines.slice(reader.at + 1).find(next => !isBlank(next)) ?? ''
    const item = ITEM.exec(after)
    if (!item && indentOf(after) <= indent) break
    if (item?.[1].length === indent) { reader.at++; break }
    body.push('')
  }
  return body
}

function listItem(reader, context, match) {
  const width = match[0].length - match[3].length
  reader.at++
  const content = dedent([match[3], ...itemLines(reader, match[1].length)], width)
  const isSimple = content.every(line => !isBlank(line) && !ITEM.test(line) && !startsBlock(line))
  return isSimple ? renderInline(content.map(line => line.trim()).join(' '), context.options) : renderBlocks(content, context)
}

function listBlock(reader, context) {
  const first = ITEM.exec(reader.lines[reader.at])
  if (!first) return null
  const isNumbered = (match) => /\d/.test(match[2])
  const belongs = (match) => match && match[1].length === first[1].length && isNumbered(match) === isNumbered(first)
  const items = []
  for (let match = first; belongs(match); match = ITEM.exec(reader.lines[reader.at] ?? '')) {
    items.push(`<li>${listItem(reader, context, match)}</li>`)
  }
  if (!isNumbered(first)) return `<ul>${items.join('')}</ul>`
  const start = parseInt(first[2], 10)
  return `<ol${start === 1 ? '' : ` start="${start}"`}>${items.join('')}</ol>`
}

function paragraphBlock(reader, context) {
  const { lines } = reader
  const paragraph = [lines[reader.at++].trim()]
  while (!isBlank(lines[reader.at]) && !startsBlock(lines[reader.at]) && !isTableHead(lines, reader.at)) {
    paragraph.push(lines[reader.at++].trim())
  }
  return `<p>${renderInline(paragraph.join(' '), context.options)}</p>`
}

const BLOCKS = [headingBlock, ruleBlock, quoteBlock, tableBlock, listBlock, paragraphBlock]

function nextBlock(reader, context) {
  for (const block of BLOCKS) {
    const html = block(reader, context)
    if (html !== null) return html
  }
  return ''
}

function renderBlocks(lines, context) {
  const reader = { lines, at: 0 }
  const out = []
  while (reader.at < lines.length) {
    if (isBlank(lines[reader.at])) reader.at++
    else out.push(nextBlock(reader, context))
  }
  return out.join('\n')
}

export function renderMarkdown(source, options = {}) {
  const lines = namedHeadings(source).split('\n')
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
  return sections.filter(section => section.lines.some(line => !isBlank(line))).map(section => {
    context.onSection = (id, title) => {
      if (!section.id) Object.assign(section, { id, title })
    }
    const html = renderBlocks(section.lines, context)
    const text = plainText(section.lines.join('\n')).replace(/\{#[a-z0-9-]+\}/g, ' ').replace(/[|#>*]/g, ' ')
      .replace(/\s+/g, ' ').toLowerCase()
    return { id: section.id || 'start', title: section.title, html, text }
  })
}
