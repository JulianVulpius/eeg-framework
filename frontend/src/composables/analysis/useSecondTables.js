import { computed, reactive } from 'vue'
import { useI18n } from 'vue-i18n'
import api, { apiErrorMessage } from '@/services/api'
import { readAddonResult } from '@/utils/addons/addonResults'
import { MAX_SOURCE_ROWS } from '@/utils/addons/analysisAddons'
import {
  answersTable, biosignalTable, joinTables, lastTable, newStep, runSteps, sourceParams, sourceUrl, withIds
} from '@/utils/analysis'
import { storedTable } from '@/utils/addons/recordingRun'
import { isSame, listOf } from '@/utils/values'

const MAX_KEPT_TABLES = 12
const FROM_SERVER = ['answers', 'heartrate', 'eeg']
const fail = (code, params = {}) => ({ error: { code, params } })
const filledStep = (step) => ({ ...newStep(step.type), ...step })

export function useSecondTables ({ recipe, source, runAddon, texts }) {
  const { t } = useI18n()
  const failed = (error) => fail('source_failed', { message: apiErrorMessage(error, t('common.error')) })

  const tables = reactive(new Map())
  const loading = new Set()

  const serverTable = (spec) => {
    const key = JSON.stringify([sourceUrl(spec), sourceParams(spec)])
    if (tables.has(key)) return tables.get(key)
    if (!loading.has(key)) load(key, spec)
    return { pending: true }
  }
  const load = async (key, spec) => {
    loading.add(key)
    try {
      const { data } = await api.get(sourceUrl(spec), { params: sourceParams(spec), timeout: 0 })
      if (tables.size > MAX_KEPT_TABLES) tables.delete(tables.keys().next().value)
      tables.set(key, { table: spec.kind === 'answers' ? answersTable(data) : biosignalTable(data) })
    } catch (error) {
      tables.set(key, failed(error))
    } finally {
      loading.delete(key)
    }
  }

  const others = reactive({ state: 'idle', list: [], error: null })
  const loadOthers = async () => {
    if (others.state === 'loading' || others.state === 'ready') return
    others.state = 'loading'
    try {
      const { data } = await api.get('analysis/recipes/')
      others.list = listOf(data).map(({ id, name, steps }) => ({ id, name, steps: withIds(steps).map(filledStep) }))
      others.state = 'ready'
    } catch (error) {
      Object.assign(others, failed(error))
      others.state = 'error'
    }
  }
  const otherChoices = computed(() => others.list.filter(entry => !isSame(entry.id, recipe.value?.id)))
  const otherName = (id) => others.list.find(entry => isSame(entry.id, id))?.name || ''

  const otherAnalysis = (step) => {
    if (!step.recipe) return fail('join_choose_analysis')
    if (others.state === 'error') return { error: others.error }
    if (others.state !== 'ready') {
      loadOthers()
      return { pending: true }
    }
    const other = otherChoices.value.find(entry => isSame(entry.id, step.recipe))
    return other ? resultOfOther(other) : fail('join_analysis_gone')
  }

  const resultOfOther = (other) => {
    const first = other.steps[0] || {}
    const empty = fail('join_analysis_empty', { name: other.name })
    const start = startOf(first)
    if (!start.table) return start.pending || start.error ? start : empty
    const results = runSteps(start.table, other.steps, {
      addon: runAddon, label: texts.columnLabel,
      join: (step, table) => joined(step, table, resultOf(step, first.event, true))
    })
    if (results.some(result => result.pending)) return { pending: true }
    const broken = results.findIndex(result => result.error)
    if (broken < 0) return lastTable(results) ? { table: lastTable(results) } : empty
    if (results[broken].error.code === 'join_nested') return results[broken]
    return fail('join_analysis_failed', { name: other.name, step: broken + 1 })
  }

  const startOf = (first) => {
    if (first.kind === 'recording') return { table: storedTable(first) }
    if (first.kind === 'addon') return { table: first.data ? readAddonResult(first.data, MAX_SOURCE_ROWS).table : null }
    if (first.kind === 'practice') return { table: texts.practice(first.practice) }
    return first.event ? serverTable(first) : {}
  }

  const eventOf = (step, fallback = source.value.event) => String(step.event || fallback || '')

  const resultOf = (step, fallbackEvent = source.value.event, nested = false) => {
    if (step.kind === 'practice') return { table: texts.practice(step.practice || 'pulse') }
    if (step.kind === 'analysis') return nested ? fail('join_nested') : otherAnalysis(step)
    const event = eventOf(step, fallbackEvent)
    if (!event) return fail('join_choose_study')
    const { page_group, stream_type, channel, band, relative } = step
    const kind = FROM_SERVER.includes(step.kind) ? step.kind : 'answers'
    return serverTable({ kind, event, group: '', page_group: page_group || '', stream_type, channel, band, relative })
  }

  const joined = (step, table, second) => (second.table ? joinTables(table, second.table, step) : second)

  return {
    loadOthers, otherChoices, otherName, eventOf, tableOf: (step) => resultOf(step).table || null,
    runJoin: (step, table) => joined(step, table, resultOf(step))
  }
}
