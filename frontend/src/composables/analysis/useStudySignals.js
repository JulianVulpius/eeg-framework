import { computed, reactive } from 'vue'
import { useDownload } from '@/composables/useDownload'
import { useBands } from '@/composables/signals/useBands'
import api, { reportApiError } from '@/services/api'
import { analysisParams } from '@/utils/analysis/studyAnalysis'
import { latestOnly } from '@/utils/latest'
import { canComputeBands, measureParams } from '@/utils/signals/eegBands'

const ADDRESS = 'analysis/biosignals/'

export function useStudySignals (filters) {
  const lab = useBands()
  const { download } = useDownload()
  const askStreams = latestOnly()
  const askResult = latestOnly()
  const state = reactive({
    available: [], questions: [], streamType: '', channel: '0', measure: 'mean', relative: true, condition: '', loading: false, result: null
  })

  const stream = computed(() => state.available.find(entry => entry.type === state.streamType))
  const channelNames = computed(() => (stream.value?.channels?.length ? stream.value.channels : ['ch1']))
  const bandsPossible = computed(() => canComputeBands(stream.value, lab.bands.value))

  const startWithStream = () => {
    state.channel = '0'
    const alpha = lab.bands.value.find(band => band.key === 'alpha')
    state.measure = /eeg/i.test(state.streamType) && bandsPossible.value && alpha ? `band:${alpha.key}` : 'mean'
  }

  const loadStreams = async () => {
    const isLatest = askStreams()
    try {
      const { data } = await api.get(ADDRESS, { params: analysisParams(filters), timeout: 0 })
      if (!isLatest()) return
      state.available = data.available
      state.questions = data.stimulus_questions || []
      if (!state.questions.some(question => String(question.id) === state.condition)) state.condition = ''
      if (stream.value) return
      state.streamType = (state.available.find(entry => /heart/i.test(entry.type)) || state.available[0])?.type || ''
      startWithStream()
    } catch (error) {
      reportApiError(error)
    }
  }

  const params = () => ({
    ...analysisParams(filters), stream_type: state.streamType, channel: state.channel,
    ...(bandsPossible.value ? measureParams(state.measure, state.relative, lab.bands.value) : {}),
    ...(state.condition ? { condition_question: state.condition } : {})
  })

  const compute = async () => {
    const isLatest = askResult()
    state.loading = true
    try {
      const { data } = await api.get(ADDRESS, { params: params(), timeout: 0 })
      if (isLatest()) state.result = data
    } catch (error) {
      reportApiError(error)
    } finally {
      if (isLatest()) state.loading = false
    }
  }

  const forgetResult = () => {
    askResult()
    state.result = null
    state.loading = false
  }
  const forgetStreams = () => {
    askStreams()
    state.available = []
  }
  const saveCsv = () => download(ADDRESS, 'biosignals.csv', { ...params(), download: 1 })

  return { state, lab, channelNames, bandsPossible, startWithStream, loadStreams, compute, saveCsv, forgetResult, forgetStreams }
}
