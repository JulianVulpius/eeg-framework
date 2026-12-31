import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ANALYSIS_ADDON_EXAMPLES, exampleVersion, LABCHART_SAMPLE } from '@/addons/analysis/index.js'
import { useAuth } from '@/composables/useAuth'
import api, { reportApiError } from '@/services/api'
import { fingerprint } from '@/utils/addons/addonRunner'
import { chosenTable, readAddonResult } from '@/utils/addons/addonResults'
import { MAX_SOURCE_ROWS, addonSettings, settingsMissing } from '@/utils/addons/analysisAddons'
import { runAnalysisAddon } from '@/utils/addons/analysisRun'
import { fail } from '@/utils/analysis'
import { isSame } from '@/utils/values'

const MAX_KEPT_RESULTS = 60
const FROM_ADDONS = ['addon', 'recording']

const exampleOf = (key) => ANALYSIS_ADDON_EXAMPLES.find(example => example.key === key) || null

export function useBuilderAddons (source, keepPictures) {
  const { locale } = useI18n()
  const auth = useAuth()
  const addons = ref([])
  const ofKind = (kind) => computed(() => addons.value.filter(addon => addon.kind === kind))
  const addonOf = (step) => addons.value.find(addon => isSame(addon.id, step.addon || '')) || null
  const versionOf = (key, installed) => exampleVersion(exampleOf(key), locale.value, installed)

  const results = reactive(new Map())
  const running = new Set()

  const runStep = (step, table) => {
    const addon = addonOf(step)
    if (!addon) return fail('addon_missing')
    const { settings, missing } = addonSettings(addon.manifest, step.settings, table)
    if (missing.length) return settingsMissing(missing)
    const key = `${addon.id}:${addon.checksum}:${fingerprint(settings)}:${fingerprint(table)}`
    const known = results.get(key)
    if (known?.error) return known
    if (known) return { ...known, table: chosenTable(known, step.table), tables: known.tables?.map(entry => entry.name) }
    if (!running.has(key)) start(key, addon, table, settings)
    return { pending: true }
  }

  const start = async (key, addon, table, settings) => {
    running.add(key)
    const answer = await runAnalysisAddon(addon.html, { table, settings, files: [], language: locale.value })
    running.delete(key)
    const read = answer.error ? answer : readAddonResult(answer.result, undefined, table.columns)
    if (results.size > MAX_KEPT_RESULTS) results.delete(results.keys().next().value)
    results.set(key, read.error ? { error: read.error } : { ...read, addonChart: read.chart || null })
  }

  const reading = ref(false)
  const readError = ref(null)

  const readFiles = async (step, files) => {
    const addon = addonOf(step)
    if (!files.length || !addon) return
    reading.value = true
    readError.value = null
    try {
      const texts = await Promise.all(files.map(async file => ({ name: file.name, text: await file.text() })))
      const { settings } = addonSettings(addon.manifest, step.settings, null)
      const answer = await runAnalysisAddon(addon.html, { table: null, settings, files: texts, language: locale.value })
      const read = answer.error ? answer : readAddonResult(answer.result, MAX_SOURCE_ROWS)
      if (read.error) readError.value = read.error
      else keepRead(step, read, files)
    } catch (error) {
      readError.value = { code: 'addon_failed', params: { message: String(error?.message || error) } }
    } finally {
      reading.value = false
    }
  }

  const keepRead = (step, read, files) => {
    Object.assign(step, {
      data: read.table, warnings: read.warnings, chart: read.chart || null,
      files: files.map(file => ({ name: file.name, size: file.size })),
      read_settings: { ...step.settings }, read_at: new Date().toISOString()
    })
    keepPictures(step, (read.pictures || []).map(picture => ({ label: '', ...picture })))
  }

  const readSample = (step) => readFiles(step, [
    { name: LABCHART_SAMPLE.name, size: LABCHART_SAMPLE.text.length, text: async () => LABCHART_SAMPLE.text }
  ])
  const isLabchart = (step) => Boolean(addonOf(step) && versionOf('labchart_text', [addonOf(step)]).addon)

  const missingExample = (step) => (exampleOf(step.example) ? step.example : 'labchart_text')
  const exampleName = (key) => versionOf(key).name
  const install = async (key) => {
    try {
      const { data } = await api.post('analysis/addons/', { html: versionOf(key).code })
      addons.value = [...addons.value, data]
      if (FROM_ADDONS.includes(source.value.kind) && !source.value.addon) source.value.addon = String(data.id)
    } catch (error) {
      reportApiError(error)
    }
  }
  const chooseExample = () => {
    const { kind, addon, example } = source.value
    if (!FROM_ADDONS.includes(kind) || addon || !exampleOf(example)) return
    const wanted = kind === 'recording' ? 'recording' : 'source'
    const found = versionOf(example, addons.value.filter(entry => entry.kind === wanted)).addon
    if (found) source.value.addon = String(found.id)
  }
  const recordingExamples = computed(() => (auth.can('recording_addons', 'edit') ? ANALYSIS_ADDON_EXAMPLES : [])
    .filter(example => example.recording && !versionOf(example.key, addons.value).addon)
    .map(({ key }) => ({ key, name: exampleName(key) })))

  return {
    addons, addonOf, runStep, forget: () => results.clear(), sources: ofKind('source'), steps: ofKind('step'), recordings: ofKind('recording'),
    reading, readError, readFiles, readSample, isLabchart, exampleName, missingExample, install, chooseExample, recordingExamples
  }
}
