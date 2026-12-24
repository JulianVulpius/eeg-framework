import { escapeHtml } from '@/utils/markdown'
import { formatCell, PRACTICE_TABLES } from '@/utils/analysisBuilder'
import { FILE_STYLE, guideLanguage } from '@/utils/guides'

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

export function reportTable (table, { labelOf = (column) => column.label, limit = REPORT_PREVIEW_ROWS, texts = {} } = {}) {
  if (!table || !table.columns?.length) return ''
  const rows = table.rows.slice(0, limit)
  const head = table.columns.map(column => `<th${column.type === 'number' ? ' class="num"' : ''}>${escapeHtml(labelOf(column))}</th>`).join('')
  const body = rows.map(row => `<tr>${table.columns.map(column =>
    `<td${column.type === 'number' ? ' class="num"' : ''}>${escapeHtml(formatCell(row[column.key], column.type, column))}</td>`).join('')}</tr>`).join('\n')
  const more = table.rows.length > rows.length && texts.more ? `<p class="more">${escapeHtml(texts.more(table.rows.length - rows.length))}</p>` : ''
  if (!rows.length) return texts.empty ? `<p class="count">${escapeHtml(texts.empty)}</p>` : ''
  return `<div class="scroll"><table><thead><tr>${head}</tr></thead><tbody>\n${body}\n</tbody></table></div>${more}`
}

export function stepSettings (step, say) {
  const t = say.t
  const col = (key) => (key ? say.column(key) || key : '-')
  const list = (keys) => (keys || []).map(col).join(', ') || '-'
  const line = (label, value) => `${String(label).replace(/\s*[?:]\s*$/, '')}: ${value}`
  const lines = []
  const sourceLines = (source, eventId) => {
    if (source.kind === 'analysis') {
      lines.push(line(t('builder.join.analysis'), say.analysis(source.recipe) || '-'))
      return
    }
    lines.push(line(t('builder.source.kind'), t(`builder.source.kinds.${source.kind}`)))
    if (source.kind === 'practice') {
      lines.push(line(t('builder.practice.which'), t(`builder.practice.tables.${PRACTICE_TABLES.includes(source.practice) ? source.practice : 'answers'}`)))
      return
    }
    if (source.kind === 'addon') {
      lines.push(line(t('builder.addons.which'), say.addon(source.addon) || '-'))
      if (source.files?.length) lines.push(line(t('builder.report.files'), source.files.map(file => file.name).join(', ')))
      return
    }
    if (source.kind === 'recording') {
      lines.push(line(t('builder.recording.which'), say.addon(source.addon) || source.run?.addon || '-'))
      if (source.run) {
        const { version, checksum, count, libraries = [] } = source.run
        lines.push(line(t('builder.recording.report_version'), [version, checksum, ...libraries].filter(Boolean).join(', ') || '-'))
        lines.push(line(t('builder.recording.report_count'), String(count)))
        for (const [key, value] of Object.entries(source.run.from?.settings || {})) lines.push(line(key, String(value)))
      }
      if (source.sample) {
        lines.push(line(t('analysis.study'), t('builder.recording.sample')))
        return
      }
    }
    lines.push(line(t('analysis.study'), say.study(eventId) || '-'))
    if (source.group) lines.push(line(t('builder.columns.group'), say.group(source.group) || source.group))
    if (source.page_group) lines.push(line(t('analysis.phase'), say.phase(source.page_group) || source.page_group))
    if (source.kind === 'heartrate' || source.kind === 'eeg') {
      lines.push(line(t('builder.source.channel'), String((Number(source.channel) || 0) + 1)))
    }
    if (source.kind === 'eeg') {
      lines.push(line(t('builder.source.band'), source.band === '__all' ? t('builder.source.all_bands') : say.band(source.band) || source.band))
      if (source.relative !== false) lines.push(t('builder.source.relative'))
    }
    if ((source.kind === 'heartrate' || source.kind === 'eeg') && String(source.exclude || '').trim()) {
      lines.push(line(t('builder.source.exclude'), `${String(source.exclude).trim()} (± ${source.exclude_buffer ?? 1} s)`))
    }
  }
  switch (step.type) {
    case 'source':
      sourceLines(step, step.event)
      break
    case 'filter':
      lines.push(`${col(step.column)} ${t(`builder.filter.ops.${step.op}`)}${['empty', 'filled', 'inlier'].includes(step.op) ? '' : ` ${step.value}`}`)
      break
    case 'columns':
      lines.push(line(t('builder.columns.keep'), list(step.keep)))
      for (const [key, name] of Object.entries(step.rename || {})) {
        if ((step.keep || []).includes(key) && String(name).trim()) lines.push(t('builder.columns.renamed', { from: say.above?.(key) || col(key), to: String(name).trim() }))
      }
      break
    case 'compute':
      lines.push(line(t('builder.compute.kind'), t(`builder.compute.kinds.${step.kind}`)))
      lines.push(line(t('builder.compute.columns'), list(step.columns)))
      if (step.name) lines.push(line(t('builder.compute.name'), step.name))
      if (step.kind === 'reverse') lines.push(`${t('builder.compute.low')}: ${step.low} · ${t('builder.compute.high')}: ${step.high}`)
      if (step.kind === 'mean' && step.min_valid !== '' && step.min_valid !== null && step.min_valid !== undefined) {
        lines.push(line(t('builder.compute.min_valid'), step.min_valid))
      }
      if (step.kind === 'rank') lines.push(line(t('builder.compute.direction'), t(`builder.compute.rank_${step.direction === 'asc' ? 'asc' : 'desc'}`)))
      if (step.kind === 'baseline') {
        lines.push(`${t('builder.compute.condition')}: ${col(step.condition)} = ${step.reference || '-'} · ${t(`builder.compute.mode_${step.mode === 'percent' ? 'percent' : 'difference'}`)}`)
      }
      if (step.kind === 'bins') lines.push(line(t('builder.compute.cuts'), step.cuts || '-'))
      if (step.kind === 'recode') lines.push(line(t('builder.compute.map'), step.map || '-'))
      if (['zscore', 'rank', 'baseline', 'outlier'].includes(step.kind) && step.by?.length) lines.push(line(t('builder.report.by'), list(step.by)))
      break
    case 'reshape':
      lines.push(line(t('builder.reshape.kind'), t(`builder.reshape.kinds.${['long', 'unpack'].includes(step.kind) ? step.kind : 'wide'}`)))
      if (step.kind === 'long') lines.push(line(t('builder.reshape.columns'), list(step.columns)))
      else if (step.kind === 'unpack') lines.push(line(t('builder.reshape.list'), say.above?.(step.value) || col(step.value)))
      else {
        lines.push(`${t('builder.reshape.names')}: ${col(step.names)} · ${t('builder.reshape.value')}: ${col(step.value)}`)
        lines.push(line(t('builder.reshape.by'), list(step.by)))
      }
      break
    case 'summarize':
      lines.push(line(t('builder.summarize.value'), step.count ? t('builder.summarize.count_only') : col(step.value)))
      if (step.with && step.value && !step.count) lines.push(line(t('builder.summarize.with'), col(step.with)))
      lines.push(line(t('builder.report.by'), list(step.by)))
      break
    case 'join':
      sourceLines(step, step.event || say.sourceEvent)
      if (step.on?.length) lines.push(line(t('builder.join.on'), step.on.map(pair => `${col(pair.left)} = ${say.second?.(step, pair.right) || pair.right}`).join(', ')))
      lines.push(line(t('builder.join.how'), t(`builder.join.hows.${step.how === 'inner' ? 'inner' : 'left'}`)))
      break
    case 'sort':
      lines.push(`${col(step.column)}, ${t(`builder.sort.${step.direction === 'desc' ? 'desc' : 'asc'}`)}`)
      break
    case 'chart':
      lines.push(line(t('builder.chart.kind'), t(`builder.chart.kinds.${step.kind}`)))
      if (step.kind === 'hist') lines.push(`${col(step.y)}${step.bins ? ` · ${t('builder.chart.bins')}: ${step.bins}` : ''}`)
      else lines.push(`x: ${col(step.x)} · y: ${col(step.y)}${step.series ? ` · ${t('builder.chart.series')}: ${col(step.series)}` : ''}`)
      if (step.kind === 'means') lines.push(line(t('builder.chart.error'), t(`builder.chart.errors.${step.error === 'ci' ? 'ci' : 'se'}`)))
      break
    case 'test':
      lines.push(line(t('builder.test.kind'), t(`builder.test.kinds.${step.kind}`)))
      if (['paired', 'wilcoxon'].includes(step.kind)) lines.push(`${col(step.first)} − ${col(step.second)}`)
      else if (step.kind === 'chi2') lines.push(`${col(step.first)} × ${col(step.second)}`)
      else if (step.kind === 'cronbach') lines.push(line(t('builder.test.items'), list(step.columns)))
      else if (step.kind === 'onesample') lines.push(`${t('builder.test.value')}: ${col(step.value)} · ${t('builder.test.mu')}: ${step.mu === '' || step.mu === null || step.mu === undefined ? 0 : step.mu}`)
      else lines.push(`${t('builder.test.value')}: ${col(step.value)} · ${t('builder.test.group')}: ${col(step.group)}`)
      break
    case 'addon': {
      lines.push(line(t('builder.blocks.addon.title'), say.addon(step.addon) || '-'))
      for (const [key, value] of Object.entries(step.settings || {})) {
        if (value !== '' && value !== null && value !== undefined) lines.push(`${key}: ${Array.isArray(value) ? value.join(', ') : value}`)
      }
      break
    }
    default:
      break
  }
  return lines
}

export function buildReportHtml ({ title, description = '', language = 'de', meta = '', intro = '', steps = [], result = null, footer = '', texts = {} }) {
  const block = (step) => `<section class="step">
<h2><span class="number">${escapeHtml(step.number)}</span>${escapeHtml(step.title)}</h2>
${step.settings?.length ? `<ul class="settings">${step.settings.map(text => `<li>${escapeHtml(text)}</li>`).join('')}</ul>` : ''}
${step.error ? `<p class="problem">${escapeHtml(step.error)}</p>` : ''}
${step.skipped ? `<p class="count">${escapeHtml(texts.skipped || '')}</p>` : ''}
${(step.sentences || []).map(text => `<p class="sentence">${escapeHtml(text)}</p>`).join('\n')}
${(step.images || []).map(image => `<figure><img src="${escapeHtml(image.src)}" alt="${escapeHtml(image.alt || '')}">${image.alt ? `<figcaption>${escapeHtml(image.alt)}</figcaption>` : ''}</figure>`).join('\n')}
${(step.tables || []).map(table => `${table.caption ? `<p class="count">${escapeHtml(table.caption)}</p>` : ''}${table.html}`).join('\n')}
${step.hints?.length ? `<ul class="hints">${step.hints.map(text => `<li>${escapeHtml(text)}</li>`).join('')}</ul>` : ''}
</section>`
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
${meta ? `<p class="meta">${escapeHtml(meta)}</p>` : ''}
${description ? `<p>${escapeHtml(description).replace(/\n/g, '<br>')}</p>` : ''}
${intro ? `<blockquote><p>${escapeHtml(intro)}</p></blockquote>` : ''}
${steps.map(block).join('\n')}
${result ? `<section class="step"><h2>${escapeHtml(result.title)}</h2>${result.caption ? `<p class="count">${escapeHtml(result.caption)}</p>` : ''}${result.html}</section>` : ''}
${footer ? `<footer>${escapeHtml(footer)}</footer>` : ''}
</body>
</html>
`
}
