import { escapeHtml } from '@/utils/help/markdown'
import { formatCell } from '@/utils/analysis'
import { FILE_STYLE, guideLanguage } from '@/utils/help/guides'

export const REPORT_PREVIEW_ROWS = 8
export const REPORT_RESULT_ROWS = 300

const REPORT_STYLE = `
  body { max-width: 60rem; }
  .meta { color: #5b6570; margin: -0.6rem 0 1.2rem; }
  .step { margin: 0 0 1.6rem; padding-top: .8rem; border-top: 1px solid #d8dde3; break-inside: auto; }
  .step h2 { border: 0; margin: 0 0 .3rem; padding: 0; }
  .step .number { display: inline-block; min-width: 1.7rem; height: 1.7rem; line-height: 1.7rem; text-align: center; border-radius: 1rem;
                  background: #2f6fde; color: #fff; font-size: .9rem; margin-right: .4rem; }
  .settings { margin: .2rem 0 .6rem; padding-left: 1.2rem; color: #333a42; }
  .settings li { margin: 0 0 .15rem; }
  .count, .more, .hints { color: #5b6570; font-size: .88rem; margin: .2rem 0; }
  .hints { padding-left: 1.2rem; }
  .hints .wrong-p { color: #b45309; }
  .problem { color: #a61b1b; border-left: 3px solid #a61b1b; padding-left: 8px; }
  .sentence { margin: .5rem 0 .2rem; }
  .scroll { overflow-x: auto; }
  table { font-size: .9rem; width: auto; min-width: 40%; }
  td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; }
  figure { margin: .8rem 0; }
  figure img { max-width: 100%; height: auto; border: 1px solid #d8dde3; border-radius: 4px; }
  figcaption { color: #5b6570; font-size: .88rem; }
  @media print { .scroll { overflow: visible; } figure { break-inside: avoid; } table { font-size: 9pt; } }
`

const cellTag = (tag, column, content) => `<${tag}${column.type === 'number' ? ' class="num"' : ''}>${escapeHtml(content)}</${tag}>`

export function reportTable (table, { labelOf = (column) => column.label, limit = REPORT_PREVIEW_ROWS, texts = {} } = {}) {
  if (!table || !table.columns?.length) return ''
  if (!table.rows.length) return texts.empty ? `<p class="count">${escapeHtml(texts.empty)}</p>` : ''
  const rows = table.rows.slice(0, limit)
  const rowHtml = (cells) => `<tr>${cells.join('')}</tr>`
  const head = rowHtml(table.columns.map(column => cellTag('th', column, labelOf(column))))
  const body = rows.map(row => (
    rowHtml(table.columns.map(column => cellTag('td', column, formatCell(row[column.key], column.type, column)))))).join('\n')
  const more = table.rows.length > rows.length && texts.more ? `<p class="more">${escapeHtml(texts.more(table.rows.length - rows.length))}</p>` : ''
  return `<div class="scroll"><table><thead>${head}</thead><tbody>\n${body}\n</tbody></table></div>${more}`
}

const tagged = (tag, name, content) => (content ? `<${tag} class="${name}">${escapeHtml(content)}</${tag}>` : '')
const listHtml = (name, entries) => (entries?.length ? `<ul class="${name}">${entries.map(entry => `<li>${escapeHtml(entry)}</li>`).join('')}</ul>` : '')
const hintHtml = ({ text, isWrongP }) => `<li${isWrongP ? ' class="wrong-p"' : ''}>${escapeHtml(text)}</li>`
const hintsHtml = (hints) => (hints?.length ? `<ul class="hints">${hints.map(hintHtml).join('')}</ul>` : '')
const figureHtml = ({ src, alt }) => {
  const caption = alt ? `<figcaption>${escapeHtml(alt)}</figcaption>` : ''
  return `<figure><img src="${escapeHtml(src)}" alt="${escapeHtml(alt || '')}">${caption}</figure>`
}

export function buildReportHtml ({
  title, description = '', language = 'de', meta = '', intro = '', steps = [], result = null, footer = '', texts = {}
}) {
  const block = (step) => `<section class="step">
<h2><span class="number">${escapeHtml(step.number)}</span>${escapeHtml(step.title)}</h2>
${listHtml('settings', step.settings)}
${tagged('p', 'problem', step.error)}
${step.skipped ? `<p class="count">${escapeHtml(texts.skipped || '')}</p>` : ''}
${(step.sentences || []).map(text => `<p class="sentence">${escapeHtml(text)}</p>`).join('\n')}
${(step.images || []).map(figureHtml).join('\n')}
${(step.tables || []).map(table => `${tagged('p', 'count', table.caption)}${table.html}`).join('\n')}
${hintsHtml(step.hints)}
</section>`
  const resultBlock = result ? `<section class="step"><h2>${escapeHtml(result.title)}</h2>${tagged('p', 'count', result.caption)}${result.html}</section>` : ''
  return `<!DOCTYPE html>
<html lang="${escapeHtml(guideLanguage(language))}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${escapeHtml(title)}</title>
<style>${FILE_STYLE}${REPORT_STYLE}</style>
</head>
<body>
<h1>${escapeHtml(title)}</h1>
${tagged('p', 'meta', meta)}
${description ? `<p>${escapeHtml(description).replace(/\n/g, '<br>')}</p>` : ''}
${intro ? `<blockquote><p>${escapeHtml(intro)}</p></blockquote>` : ''}
${steps.map(block).join('\n')}
${resultBlock}
${footer ? `<footer>${escapeHtml(footer)}</footer>` : ''}
</body>
</html>
`
}
