import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import api, { apiErrorMessage } from '@/services/api'
import { readAddonResult } from '@/utils/addons/addonResults'
import { MAX_SOURCE_ROWS } from '@/utils/addons/analysisAddons'
import { formatCell, sourceParams, sourceUrl, tableFrom } from '@/utils/analysis'
import { storedTable } from '@/utils/addons/recordingRun'
import { shownNumber } from '@/utils/numberText'

const WAIT_MS = 250

export function useBuilderSource (source, practice) {
  const { t, locale } = useI18n()
  const table = ref(null)
  const state = ref('idle')
  const error = ref('')
  const warnings = ref([])
  const streams = ref([])
  const stimulusQuestions = ref([])

  const key = computed(() => {
    const { kind, addon, read_at, table: chosen, practice: name } = source.value
    if (kind === 'addon') return JSON.stringify([kind, addon, read_at])
    if (kind === 'recording') return JSON.stringify([kind, read_at, chosen])
    if (kind === 'practice') return JSON.stringify([kind, name, locale.value])
    return JSON.stringify([kind, sourceParams(source.value)])
  })

  const show = (newTable, newWarnings = warnings.value) => {
    table.value = newTable
    warnings.value = newWarnings
    state.value = newTable ? 'ready' : 'idle'
  }

  const load = async () => {
    const step = source.value
    if (step.kind === 'addon') return show(step.data ? readAddonResult(step.data, MAX_SOURCE_ROWS).table || null : null)
    if (step.kind === 'recording') return show(storedTable(step))
    if (step.kind === 'practice') return show(practice(step.practice), [t('builder.practice.warning')])
    return step.event ? loadFromServer(step, key.value) : show(null)
  }

  const loadFromServer = async (step, wanted) => {
    state.value = 'loading'
    try {
      const { data } = await api.get(sourceUrl(step), { params: sourceParams(step), timeout: 0 })
      if (wanted !== key.value) return
      streams.value = data.available || streams.value
      if (step.kind !== 'answers') stimulusQuestions.value = data.stimulus_questions || []
      show(tableFrom(step, data), [...(data.warnings || []), ...excludedHint(data.excluded)])
    } catch (problem) {
      if (wanted !== key.value) return
      table.value = null
      error.value = t('builder.errors.source_failed', { message: apiErrorMessage(problem, t('common.error')) })
      state.value = 'error'
    }
  }

  const excludedHint = (excluded) => {
    if (!excluded) return []
    const { seconds, text, buffer_s: buffer } = excluded
    if (!(seconds > 0)) return [t('builder.source.excluded_none', { text })]
    return [t('builder.source.excluded', { seconds: formatCell(seconds, 'number', { digits: 1 }), text, buffer: shownNumber(buffer) })]
  }

  let timer = null
  watch(key, () => {
    clearTimeout(timer)
    timer = setTimeout(load, WAIT_MS)
  })
  onBeforeUnmount(() => clearTimeout(timer))

  const channelNames = computed(() => {
    const wanted = String(source.value.stream_type || '').toLowerCase()
    const stream = streams.value.find(entry => String(entry.type).toLowerCase() === wanted)
    return stream?.channels?.length ? stream.channels : ['1']
  })
  const shownWarnings = computed(() => (
    ['addon', 'recording'].includes(source.value.kind) ? source.value.warnings || [] : warnings.value))

  return { table, state, error, warnings: shownWarnings, streams, channelNames, stimulusQuestions, load }
}
