import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useAuth } from '@/composables/useAuth'
import { REPORT_RESULT_ROWS, buildReportHtml, reportTable } from '@/utils/analysisReport'
import { stepSettings } from '@/utils/reportSettings'
import { imageFileName, picturesIn } from '@/utils/chartImage'
import { downloadText } from '@/utils/files'
import { useChartTexts } from './useChartTexts'
import { useTestTexts } from './useTestTexts'

const MAX_PICTURES = 40

const dataUrl = (blob) => new Promise((resolve, reject) => {
  const reader = new FileReader()
  reader.onload = () => resolve(reader.result)
  reader.onerror = () => reject(reader.error)
  reader.readAsDataURL(blob)
})

const drawnPictures = async (index, alt) => {
  const blobs = await picturesIn(document.querySelector(`[data-testid="builder-step-${index}"]`))
  return Promise.all(blobs.map(async blob => ({ src: await dataUrl(blob), alt })))
}

export function useBuilderReport (builder) {
  const { t, locale } = useI18n()
  const auth = useAuth()
  const charts = useChartTexts()
  const tests = useTestTexts()
  const reporting = ref(false)
  const { name, description, steps, results, finalTable, columns, texts } = builder

  const words = { more: (n) => t('builder.more_rows', { n }), empty: t('builder.no_rows') }
  const htmlOf = (table, options = {}) => reportTable(table, { labelOf: texts.columnLabel, texts: words, ...options })
  const sizeOf = (table) => t('builder.size', { rows: table.rows.length, columns: table.columns.length })

  const labelIn = (list, key) => {
    const column = list.find(entry => entry.key === key)
    return column ? texts.columnLabel(column) : ''
  }
  const wordsFor = (index) => ({
    t,
    column: (key) => labelIn([...columns.above(index), ...(results.value[index]?.table?.columns || [])], key),
    above: (key) => labelIn(columns.above(index), key),
    second: (step, key) => labelIn(builder.second.tableOf(step)?.columns || [], key),
    sourceEvent: builder.source.value.event,
    study: builder.lists.eventName,
    group: builder.lists.groupName,
    phase: builder.lists.phaseName,
    addon: (id) => builder.addons.addonOf({ addon: id })?.name || '',
    analysis: builder.second.otherName,
    band: (key) => {
      const band = builder.bands.bands.value.find(entry => entry.key === key)
      return band ? builder.bands.labelWithRange(band) : ''
    }
  })

  const testPart = (test, step, titleOf) => {
    const { sides, result } = tests.tables(test, step, titleOf)
    return {
      sentences: [tests.sentence(test, step, titleOf), tests.verdict(test)],
      tables: [{ html: htmlOf(sides) }, { html: htmlOf(result) }]
    }
  }

  const chartPart = async (chart, index, step, titleOf) => {
    const numbers = charts.numbersOf(chart, step, titleOf)
    return {
      images: await drawnPictures(index, charts.labelOf(chart, step, titleOf)),
      tables: numbers ? [{ html: htmlOf(numbers) }] : []
    }
  }

  const tablePart = async (table, index, step) => {
    const kept = builder.picturesOf(index)
    const images = kept.filter(picture => picture.src).slice(0, MAX_PICTURES)
      .map(({ src, label, name: title }) => ({ src, alt: [label, title].filter(Boolean).join(': ') }))
    const isDrawn = kept.length || builder.addonChartOf(index)
    return {
      images: images.length || !isDrawn ? images : await drawnPictures(index, builder.titleOf(step)),
      tables: [{ caption: sizeOf(table), html: htmlOf(table) }]
    }
  }

  const contentsOf = async (result, index, step) => {
    const titleOf = (key) => columns.titleOf(index, key)
    if (result.error) return { error: texts.errorText(result.error) }
    if (!result.table) return { skipped: true }
    if (result.test) return testPart(result.test, step, titleOf)
    if (result.chart) return chartPart(result.chart, index, step, titleOf)
    return tablePart(result.table, index, step)
  }

  const blockOf = async (step, index) => ({
    number: index + 1, title: builder.titleOf(step), settings: stepSettings(step, wordsFor(index)), sentences: [], images: [], tables: [],
    hints: builder.warningsOf(index).slice(0, 5).map(texts.warningText), ...await contentsOf(results.value[index] || {}, index, step)
  })

  const downloadReport = async () => {
    if (!finalTable.value || reporting.value) return
    reporting.value = true
    try {
      const blocks = []
      for (const [index, step] of steps.value.entries()) blocks.push(await blockOf(step, index))
      const title = name.value.trim() || t('builder.name_default')
      const date = new Date().toLocaleString(locale.value, { dateStyle: 'long', timeStyle: 'short' })
      downloadText(buildReportHtml({
        title, description: description.value, language: locale.value,
        meta: t('builder.report.meta', { date, blocks: blocks.length }, blocks.length),
        intro: t('builder.report.intro'),
        steps: blocks,
        result: {
          title: t('builder.report.result'), caption: sizeOf(finalTable.value), html: htmlOf(finalTable.value, { limit: REPORT_RESULT_ROWS })
        },
        footer: t('builder.report.footer', { version: auth.version.value || '-' }),
        texts: { skipped: t('builder.skipped') }
      }), imageFileName(title, 'html'), 'text/html')
    } finally {
      reporting.value = false
    }
  }

  return { reporting, downloadReport }
}
