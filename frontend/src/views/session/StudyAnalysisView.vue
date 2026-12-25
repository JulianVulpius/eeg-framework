<template>
  <div class="study-analysis">
    <div class="page-header">
      <h1>{{ $t('analysis.title') }}</h1>
      <router-link v-if="auth.offers('/sessions/export')" to="/sessions/export" class="btn-secondary no-underline">
        <AppIcon name="download" /> {{ $t('nav.session_export') }}
      </router-link>
    </div>
    <p class="page-lead">{{ $t('analysis.intro') }}</p>

    <section class="card filter-card">
      <div class="form-row">
        <div class="form-group flex-2">
          <label for="analysis-event">{{ $t('analysis.study') }}</label>
          <select id="analysis-event" v-model="filters.event" class="form-control" @change="onEventChange">
            <option value="">{{ $t('analysis.choose_study') }}</option>
            <option v-for="study in events" :key="study.id" :value="String(study.id)">
              {{ study.name }}{{ study.is_practice ? ` (${$t('tour.practice_badge')})` : '' }}
            </option>
          </select>
        </div>
        <div class="form-group flex-1">
          <label for="analysis-group">{{ $t('analysis.group') }}</label>
          <select id="analysis-group" v-model="filters.group" class="form-control" :disabled="!filters.event" @change="reload">
            <option value="">{{ $t('analysis.all_groups') }}</option>
            <option v-for="entry in groupOptions" :key="entry.id" :value="String(entry.id)">{{ entry.name }}</option>
          </select>
        </div>
        <div class="form-group flex-1">
          <label for="analysis-phase">{{ $t('analysis.phase') }}</label>
          <select id="analysis-phase" v-model="filters.pageGroup" class="form-control" :disabled="!filters.event" @change="reload">
            <option value="">{{ $t('analysis.all_phases') }}</option>
            <option v-for="entry in pageGroupOptions" :key="entry.id" :value="String(entry.id)">{{ entry.name }}</option>
          </select>
        </div>
        <div class="form-group">
          <label for="analysis-from">{{ $t('analysis.date_from') }}</label>
          <DateInput id="analysis-from" v-model="filters.dateFrom" :disabled="!filters.event" @change="reload" />
        </div>
        <div class="form-group">
          <label for="analysis-to">{{ $t('analysis.date_to') }}</label>
          <DateInput id="analysis-to" v-model="filters.dateTo" :disabled="!filters.event" @change="reload" />
        </div>
      </div>
      <p class="hint-text m-0">{{ $t('analysis.filter_hint') }}</p>
    </section>

    <div v-if="!filters.event" class="card empty-state">{{ $t('analysis.choose_study_hint') }}</div>
    <template v-else>
      <BaseTabs class="analysis-tabs" :model-value="tab" :tabs="tabList" :label="$t('analysis.title')" id-prefix="analysis"
                @update:model-value="openTab" />
      <div :id="panelIdFor('analysis')" role="tabpanel" :aria-labelledby="tabIdFor('analysis', tab)">
      <p v-if="loading" class="loading-state">{{ $t('common.loading') }}…</p>

      <section v-else-if="tab === 'progress' && data" class="card">
        <div class="section-head">
          <div class="summary-chips">
            <span class="chip">{{ $t('analysis.planned', data.progress.totals.planned || 0) }}</span>
            <span v-for="entry in PROGRESS_STATES" :key="entry" class="chip" :class="`state-${entry}`">
              <AppIcon :name="stateIcon(entry).name" :tone="stateIcon(entry).tone" :size="14" />
              {{ $t(`analysis.state_${entry}`) }}: {{ data.progress.totals[entry] || 0 }}
            </span>
          </div>
          <button type="button" class="btn-secondary btn-sm" @click="download('progress')"><AppIcon name="download" /> CSV</button>
        </div>
        <div v-if="progressShares(data.progress.totals).length" class="progress-stack total-stack" role="img"
             :aria-label="progressLabel(data.progress.totals)" :title="progressLabel(data.progress.totals)">
          <span v-for="part in progressShares(data.progress.totals)" :key="part.state" :class="`stack-${part.state}`"
                :style="{ width: `${part.pct}%` }"></span>
        </div>
        <p v-if="!data.progress.groups.length" class="hint">{{ $t('analysis.no_groups') }}</p>
        <div v-for="group in data.progress.groups" :key="group.id" class="group-block">
          <h3 class="group-title">
            {{ group.name }} <small class="text-muted">· {{ $t('analysis.subjects', group.subjects.length) }}</small>
          </h3>
          <div v-if="progressShares(groupCounts(group)).length" class="progress-stack" role="img"
               :aria-label="progressLabel(groupCounts(group))" :title="progressLabel(groupCounts(group))">
            <span v-for="part in progressShares(groupCounts(group))" :key="part.state" :class="`stack-${part.state}`"
                  :style="{ width: `${part.pct}%` }"></span>
          </div>
          <div class="table-wrap">
            <table class="report-table progress-table">
              <thead>
                <tr>
                  <th>{{ $t('analysis.subject') }}</th>
                  <th v-for="phase in group.phases" :key="phase.id">
                    {{ phase.order }}. {{ phase.name }}
                    <small class="d-block text-muted">
                      <span v-for="c in phaseCounts(phase.counts)" :key="c.state"
                            class="count"><AppIcon :name="stateIcon(c.state).name" :tone="stateIcon(c.state).tone"
                                                :label="$t(`analysis.state_${c.state}`)" :size="14" /> {{ c.count }}</span>
                    </small>
                  </th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="row in group.subjects" :key="row.subject_id">
                  <th scope="row">{{ row.identifier }}</th>
                  <td v-for="cell in row.cells" :key="cell.phase_id" :class="`state-${cell.state}`">
                    <button v-if="cell.session_id" type="button" class="cell-link" :title="cellTitle(cell)" @click="openReport(cell, row)">
                      <AppIcon :name="stateIcon(cell.state).name" :tone="stateIcon(cell.state).tone" :size="14" />
                      {{ $t(`analysis.state_${cell.state}`) }}
                      <small class="d-block">
                        {{ formatDay(cell.date) }}<span v-if="cell.pages_total"> · {{ cell.pages_complete }}/{{ cell.pages_total }}</span>
                      </small>
                    </button>
                    <span v-else class="text-muted"><AppIcon name="minus" tone="muted" :size="14" /> {{ $t('analysis.state_missing') }}</span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
        <p class="hint-text">{{ $t('analysis.progress_hint') }}</p>
      </section>

      <section v-else-if="tab === 'questions' && data" class="card" data-tour="analysis-questions">
        <div class="section-head">
          <div class="form-group m-0 search-box">
            <label for="analysis-search" class="sr-only">{{ $t('common.search') }}</label>
            <input id="analysis-search" v-model="search" type="search" class="form-control" :placeholder="$t('analysis.search_question')" />
          </div>
          <div v-if="conditionOptions.length" class="form-group m-0 split-box" data-tour="analysis-split">
            <label for="analysis-split">{{ $t('analysis.split_by') }}</label>
            <select id="analysis-split" v-model="questionSplit" class="form-control" @change="load">
              <option value="">{{ $t('analysis.split_group_phase') }}</option>
              <optgroup v-for="group in conditionOptions" :key="group.source" :label="$t(`analysis.condition_${group.source}_forms`)">
                <option v-for="question in group.questions" :key="question.id" :value="`${group.source}:${question.id}`">
                  {{ $t('analysis.group_by_question', { name: question.name }) }}
                </option>
              </optgroup>
            </select>
          </div>
          <span class="hint m-0">{{ $t('analysis.sessions_counted', data.questions.sessions) }}</span>
          <button type="button" class="btn-secondary btn-sm" @click="download('questions')"><AppIcon name="download" /> CSV</button>
        </div>
        <template v-if="data.questions.grouped_by">
          <p class="hint">
            {{ $t('analysis.condition_hint', { name: data.questions.grouped_by.name, missing: data.questions.grouped_by.without_answer }) }}
          </p>
          <p v-if="data.questions.grouped_by.answers > MANY_CONDITIONS" class="note note-warning">
            {{ $t('analysis.condition_many', { name: data.questions.grouped_by.name, n: data.questions.grouped_by.answers }) }}
          </p>
        </template>
        <p v-if="!shownQuestions.length" class="hint">{{ $t('analysis.no_answers') }}</p>
        <article v-for="entry in shownQuestions" :key="`${entry.form}|${entry.question}`" class="question-card">
          <h3 class="question-title">
            {{ entry.question }} <small class="text-muted">· {{ entry.form }} · {{ $t(`analysis.type_${entry.total.kind}`) }}</small>
          </h3>
          <table class="report-table">
            <thead>
              <tr>
                <th>
                  {{ data.questions.grouped_by ? $t('analysis.condition_phase', { name: data.questions.grouped_by.name })
                    : $t('analysis.group_phase') }}
                </th>
                <th class="num">n</th>
                <template v-if="entry.total.kind === 'numeric'">
                  <th class="num">
                    M
                  </th><th class="num">SD</th><th class="num">{{ $t('analysis.median') }}</th><th class="num">{{ $t('analysis.range') }}</th>
                </template>
                <th v-else-if="entry.total.kind === 'dates'">{{ $t('analysis.date_span') }}</th>
                <th v-else-if="entry.total.kind !== 'text'">{{ $t(distributionTitle(entry.total)) }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(cell, i) in [...entry.cells, { ...entry.total, group: '', phase: $t('analysis.all') }]" :key="i"
                  :class="{ 'total-row': i === entry.cells.length }">
                <td>{{ questionCellLabel(cell, { noAnswer: $t('analysis.no_answer'), option: optionLabel }) }}</td>
                <td class="num mono">{{ cell.n }}</td>
                <template v-if="entry.total.kind === 'numeric'">
                  <td class="num mono">{{ formatNumber(cell.mean) }}</td>
                  <td class="num mono">{{ formatNumber(cell.sd) }}</td>
                  <td class="num mono">{{ formatNumber(cell.median) }}</td>
                  <td class="num mono">{{ $t('common.range', { from: formatNumber(cell.min), to: formatNumber(cell.max) }) }}</td>
                </template>
                <td v-else-if="entry.total.kind === 'categories'">
                  <div v-for="c in categoryRows(cell)" :key="c.option" class="bar-line">
                    <span class="bar-label">{{ optionLabel(c.option) }}</span>
                    <span class="bar" :style="{ width: `${Math.max(c.pct, 1)}%` }" aria-hidden="true"></span>
                    <span class="mono">{{ c.count }} ({{ c.pct }} %)</span>
                  </div>
                </td>
                <td v-else-if="entry.total.kind === 'dates'" class="mono">
                  {{ dayRange(cell, entry.data_type === 'DATETIME') }}
                </td>
                <td v-else-if="entry.total.kind === 'ranking'">
                  <span v-for="r in rankRows(cell)" :key="r.option" class="rank-item">{{ r.option }}: {{ formatNumber(r.rank, 1) }}</span>
                </td>
              </tr>
            </tbody>
          </table>
        </article>
        <p class="hint-text">{{ $t('analysis.questions_hint') }}</p>
      </section>

      <section v-else-if="tab === 'biosignals'" class="card">
        <p class="hint bio-intro">{{ $t('analysis.bio_intro') }}</p>
        <div class="form-row">
          <div class="form-group flex-1">
            <label for="bio-type">{{ $t('analysis.stream_type') }}</label>
            <select id="bio-type" v-model="bio.streamType" class="form-control" @change="startWithSignal">
              <option value="">{{ bio.available.length ? $t('analysis.choose_stream') : $t('analysis.no_streams') }}</option>
              <option v-for="entry in bio.available" :key="entry.type" :value="entry.type">
                {{ entry.type }} ({{ $t('analysis.files', entry.files) }})
              </option>
            </select>
          </div>
          <div class="form-group flex-1">
            <label for="bio-channel">{{ $t('analysis.channel') }}</label>
            <select id="bio-channel" v-model="bio.channel" class="form-control" :disabled="!bio.streamType">
              <option v-for="(name, i) in channelNames" :key="i" :value="String(i)">{{ name || `ch${i + 1}` }}</option>
            </select>
          </div>
          <div v-if="bandsPossible" class="form-group flex-1">
            <label for="bio-measure">{{ $t('analysis.measure') }}</label>
            <select id="bio-measure" v-model="bio.measure" class="form-control">
              <option value="mean">{{ $t('analysis.measure_mean') }}</option>
              <option v-for="band in lab.bands.value" :key="band.key" :value="`band:${band.key}`">
                {{ $t('analysis.measure_band', { band: lab.label(band), range: bandRange(band, $t) }) }}
              </option>
            </select>
          </div>
          <div v-if="bandsPossible && bio.measure !== 'mean'" class="form-group">
            <label for="bio-scale">{{ $t('analysis.scale') }}</label>
            <select id="bio-scale" v-model="bio.relative" class="form-control">
              <option :value="true">{{ $t('analysis.scale_relative') }}</option>
              <option :value="false">{{ $t('analysis.scale_absolute') }}</option>
            </select>
          </div>
          <div v-if="bio.questions.length" class="form-group flex-1" data-tour="bio-condition">
            <label for="bio-condition">{{ $t('analysis.group_by') }}</label>
            <select id="bio-condition" v-model="bio.condition" class="form-control">
              <option value="">{{ $t('analysis.group_by_stimulus') }}</option>
              <option v-for="question in bio.questions" :key="question.id" :value="String(question.id)">{{ $t('analysis.group_by_question', { name: question.name }) }}</option>
            </select>
          </div>
          <div class="form-group bio-button">
            <button type="button" class="btn-primary" :disabled="!bio.streamType || bio.loading" @click="computeBio">
              {{ bio.loading ? $t('analysis.computing') : $t('analysis.compute') }}
            </button>
          </div>
        </div>
        <template v-if="bio.result">
          <div class="section-head">
            <span class="hint m-0">{{ $t('analysis.bio_files', bio.result.files) }}</span>
            <button type="button" class="btn-secondary btn-sm" :disabled="!bio.result.rows.length" @click="downloadBio">
              <AppIcon name="download" /> CSV
            </button>
          </div>
          <p v-for="(warning, i) in bio.result.warnings" :key="i" class="note note-warning">{{ warning }}</p>
          <p v-if="!bio.result.summary.length" class="hint">{{ $t('analysis.bio_empty') }}</p>
          <table v-else class="report-table">
            <thead>
              <tr>
                <th>{{ bio.result.grouped_by ? bio.result.grouped_by.name : $t('analysis.stimulus') }}</th>
                <th>{{ $t('analysis.group_phase') }}</th>
                <th class="num">n</th><th class="num">M</th><th class="num">SD</th><th class="num">{{ $t('analysis.range') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(entry, i) in bio.result.summary" :key="i">
                <td>{{ entry.label || (bio.result.grouped_by ? '-' : $t('analysis.before_first')) }}</td>
                <td>{{ phaseLabel(entry) }}</td>
                <td class="num mono">{{ entry.n }}</td>
                <td class="num mono">{{ formatMeasure(entry.mean, bio.result, formatNumber) }}</td>
                <td class="num mono">{{ formatMeasure(entry.sd, bio.result, formatNumber) }}</td>
                <td class="num mono">
                  {{ $t('common.range', { from: formatMeasure(entry.min, bio.result, formatNumber),
                    to: formatMeasure(entry.max, bio.result, formatNumber) }) }}
                </td>
              </tr>
            </tbody>
          </table>
          <p class="hint-text">{{ $t('analysis.bio_hint') }}</p>
          <p v-if="bio.result.measure === 'band'" class="hint-text">{{ $t('analysis.bio_band_hint') }}</p>
        </template>
      </section>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import DateInput from '@/components/ui/DateInput.vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import BaseTabs from '@/components/ui/BaseTabs.vue'
import api, { reportApiError } from '@/services/api'
import { downloadBlob, fileNameOf } from '@/utils/files'
import { latestOnly } from '@/utils/latest'
import {
  PROGRESS_STATES, analysisParams, categoryRows, conditionParams, formatNumber, groupCounts, phaseCounts, phaseLabel,
  progressShares, questionCellLabel, rankRows, stateIcon
} from '@/utils/studyAnalysis'
import { bandRange, canComputeBands, formatMeasure, measureParams } from '@/utils/eegBands'
import { useAuth } from '@/composables/useAuth'
import { useBands } from '@/composables/useBands'
import { useTour } from '@/composables/useTour'
import { formatDateValue } from '@/utils/metadataValues'
import { panelIdFor, tabIdFor } from '@/utils/tabs'
import { useStudyMemory } from '@/composables/useStudyMemory'
import { useFormatters } from '@/composables/useFormatters'
import { isSame } from '@/utils/values'

const TABS = ['progress', 'questions', 'biosignals']
const tabList = computed(() => TABS.map(name => ({ key: name, label: t(`analysis.tab_${name}`) })))
const MANY_CONDITIONS = 12
const { t, locale } = useI18n()
const { formatDay } = useFormatters()
const route = useRoute()
const router = useRouter()
const tour = useTour()
const auth = useAuth()

const events = ref([])
const groups = ref([])
const pageGroups = ref([])
const filters = reactive({ event: '', group: '', pageGroup: '', dateFrom: '', dateTo: '' })
const tab = ref('progress')
const data = ref(null)
const loading = ref(false)
const search = ref('')
const questionSplit = ref('')
const bio = reactive({ available: [], streamType: '', channel: '0', measure: 'mean', relative: true, loading: false, result: null,
  questions: [], condition: '' })

const groupOptions = computed(() => groups.value.filter(group => isSame(group.event, filters.event)))
const pageGroupOptions = computed(() => {
  const ids = events.value.find(study => isSame(study.id, filters.event))?.page_groups || []
  return pageGroups.value.filter(group => ids.includes(group.id))
})
const shownQuestions = computed(() => {
  const term = search.value.trim().toLowerCase()
  const items = data.value?.questions?.questions || []
  return term ? items.filter(item => `${item.form} ${item.question}`.toLowerCase().includes(term)) : items
})
const conditionOptions = computed(() => {
  const offered = data.value?.questions?.condition_questions || []
  return ['subject', 'session'].map(source => ({ source, questions: offered.filter(entry => entry.source === source) }))
    .filter(group => group.questions.length)
})
const channelNames = computed(() => {
  const entry = bio.available.find(a => a.type === bio.streamType)
  return entry?.channels?.length ? entry.channels : ['ch1']
})
const lab = useBands()
const bandsPossible = computed(() => canComputeBands(bio.available.find(entry => entry.type === bio.streamType), lab.bands.value))
const progressLabel = (counts) => t('analysis.progress_bar', {
  complete: counts?.complete || 0, started: counts?.started || 0, empty: counts?.empty || 0, missing: counts?.missing || 0
})

const dayRange = (cell, withTime) => {
  const day = (value) => formatDateValue(value, withTime, locale.value)
  if (!cell.min) return '-'
  return cell.max && cell.max !== cell.min ? t('common.range', { from: day(cell.min), to: day(cell.max) }) : day(cell.min)
}
const distributionTitle = (total) => {
  if (total.kind === 'ranking') return 'analysis.mean_rank'
  return total.multiple ? 'analysis.distribution_multi' : 'analysis.distribution'
}
const YES_NO = { true: 'common.yes', false: 'common.no' }
const optionLabel = (option) => (YES_NO[option] ? t(YES_NO[option]) : option)
const cellTitle = (cell) => [
  formatDay(cell.date), cell.pages_total ? t('analysis.pages', { done: cell.pages_complete, total: cell.pages_total }) : '',
  cell.recordings ? t('analysis.recordings', cell.recordings) : '',
  cell.documents_open ? t('analysis.documents_open', cell.documents_open) : '',
  cell.trigger_check ? t(`analysis.trigger_${cell.trigger_check}`) : ''
].filter(Boolean).join(' · ')

const askAnswers = latestOnly()
const askStreams = latestOnly()
const askSignals = latestOnly()
const load = async () => {
  const isLatest = askAnswers()
  if (!filters.event) return
  loading.value = true
  try {
    const response = await api.get('analysis/study/', {
      params: { ...analysisParams(filters), ...conditionParams(questionSplit.value) }, timeout: 0
    })
    if (!isLatest()) return
    const offered = response.data.questions?.condition_questions || []
    if (questionSplit.value && !offered.some(entry => `${entry.source}:${entry.id}` === questionSplit.value)) {
      questionSplit.value = ''
      return await load()
    }
    data.value = response.data
  } catch (error) {
    if (isLatest()) {
      data.value = null
      questionSplit.value = ''
    }
    reportApiError(error)
  } finally {
    if (isLatest()) loading.value = false
  }
}

const startWithSignal = () => {
  bio.channel = '0'
  const alpha = lab.bands.value.find(band => band.key === 'alpha')
  bio.measure = /eeg/i.test(bio.streamType) && bandsPossible.value && alpha ? `band:${alpha.key}` : 'mean'
}

const loadStreams = async () => {
  const isLatest = askStreams()
  try {
    const response = await api.get('analysis/biosignals/', { params: analysisParams(filters), timeout: 0 })
    if (!isLatest()) return
    bio.available = response.data.available
    bio.questions = response.data.stimulus_questions || []
    if (!bio.questions.some(question => String(question.id) === bio.condition)) bio.condition = ''
    if (!bio.available.some(entry => entry.type === bio.streamType)) {
      bio.streamType = (bio.available.find(entry => /heart/i.test(entry.type)) || bio.available[0])?.type || ''
      startWithSignal()
    }
  } catch (error) {
    reportApiError(error)
  }
}

const reload = () => {
  askSignals()
  bio.result = null
  bio.loading = false
  load()
  if (tab.value === 'biosignals') return loadStreams()
  askStreams()
  bio.available = []
}

const onEventChange = () => {
  filters.group = ''
  filters.pageGroup = ''
  questionSplit.value = ''
  router.replace({ query: filters.event ? { event: filters.event } : {} })
  reload()
}

const openTab = (name) => {
  tab.value = name
  if (name === 'biosignals' && !bio.available.length) loadStreams()
}

const bioParams = () => ({
  ...analysisParams(filters), stream_type: bio.streamType, channel: bio.channel,
  ...(bandsPossible.value ? measureParams(bio.measure, bio.relative, lab.bands.value) : {}),
  ...(bio.condition ? { condition_question: bio.condition } : {})
})

const computeBio = async () => {
  const isLatest = askSignals()
  bio.loading = true
  try {
    const response = await api.get('analysis/biosignals/', { params: bioParams(), timeout: 0 })
    if (isLatest()) bio.result = response.data
  } catch (error) {
    reportApiError(error)
  } finally {
    if (isLatest()) bio.loading = false
  }
}

const saveCsv = async (url, params, name) => {
  try {
    const response = await api.get(url, { params, responseType: 'blob', timeout: 0 })
    downloadBlob(response.data, fileNameOf(response, name))
  } catch (error) {
    reportApiError(error)
  }
}
const download = (what) => saveCsv('analysis/study/', {
  ...analysisParams(filters), ...(what === 'questions' ? conditionParams(questionSplit.value) : {}), download: what
}, `${what}.csv`)
const downloadBio = () => saveCsv('analysis/biosignals/', { ...bioParams(), download: 1 }, 'biosignals.csv')

const openReport = (cell, row) => {
  router.push({ path: '/sessions/reports/single', query: { sessionId: cell.session_id, eventId: filters.event, subjectId: row.subject_id } })
}

const { recallStudy, rememberStudy } = useStudyMemory()
watch(() => filters.event, (id) => { if (id && !tour.active.value) rememberStudy(id) })

onMounted(async () => {
  lab.loadBands()
  try {
    const [evRes, grpRes, pgRes] = await Promise.all([
      api.get('events/'), api.get('event-management/groups/'), api.get('page-groups/')
    ])
    events.value = [...evRes.data].sort((a, b) => Number(Boolean(a.is_practice)) - Number(Boolean(b.is_practice)))
    groups.value = grpRes.data
    pageGroups.value = pgRes.data
  } catch (error) {
    reportApiError(error)
  }
  const wanted = tour.active.value ? route.query.event : recallStudy(events.value, route.query.event)
  if (wanted) {
    filters.event = String(wanted)
    load()
  }
})
</script>

<style scoped>
.filter-card { margin-bottom: var(--space-3); }
.flex-2 { flex: 2; }
.analysis-tabs { margin: var(--space-3) 0 var(--space-4); }
.section-head { display: flex; align-items: center; justify-content: space-between; gap: var(--space-3); flex-wrap: wrap;
  margin-bottom: var(--space-3); }
.summary-chips { display: flex; flex-wrap: wrap; gap: var(--space-2); }
.split-box { display: flex; align-items: center; gap: var(--space-2); }
.split-box label { margin: 0; white-space: nowrap; }
.chip { padding: 2px 10px; border-radius: 999px; border: 1px solid var(--border); background: var(--surface-2); font-size: var(--fs-sm); }
.group-block { margin-bottom: var(--space-4); }
.group-title, .question-title { font-size: var(--fs-md); margin: var(--space-3) 0 var(--space-2); }
.table-wrap { overflow: auto; max-height: 60vh; }
.progress-table th, .progress-table td { white-space: nowrap; }
.count { margin-right: 6px; }
.cell-link { background: none; border: 0; padding: 0; cursor: pointer; text-align: left; color: inherit; font: inherit; }
.cell-link:hover, .cell-link:focus-visible { text-decoration: underline; }
td.state-complete { color: var(--success-text); }
td.state-started { color: var(--warning-text); }
td.state-empty, td.state-missing { color: var(--text-muted); }
.question-card { border-top: 1px solid var(--border); padding-top: var(--space-2); margin-bottom: var(--space-3); }
.search-box { min-width: 260px; }
.total-row td { font-weight: var(--fw-semibold); border-top: 2px solid var(--border); }
.bar-line { display: grid; grid-template-columns: minmax(80px, 160px) 1fr auto; align-items: center; gap: var(--space-2); font-size: var(--fs-sm); }
.bar { display: block; height: 8px; border-radius: 4px; background: var(--accent); min-width: 2px; }
.bar-label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.rank-item { display: inline-block; margin-right: var(--space-3); font-size: var(--fs-sm); }
.bio-button { align-self: end; }
.bio-intro { margin: 0 0 var(--space-3); }
.progress-stack { display: flex; height: 10px; border-radius: 5px; overflow: hidden; background: var(--surface-2); margin: 0 0 var(--space-2);
  max-width: 640px; }
.progress-stack span { display: block; height: 100%; }
.total-stack { height: 14px; border-radius: 7px; margin-bottom: var(--space-3); }
.stack-complete { background: var(--success, #16a34a); }
.stack-started { background: var(--warning, #d97706); }
.stack-empty { background: var(--text-muted, #94a3b8); opacity: 0.55; }
.stack-missing { background: var(--border, #cbd5e1); }
.mono { font-variant-numeric: tabular-nums; }
.num { text-align: right; }
</style>
