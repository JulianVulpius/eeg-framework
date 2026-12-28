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
        <div v-if="tab !== 'progress'" class="form-group">
          <label for="analysis-from">{{ $t('analysis.date_from') }}</label>
          <DateInput id="analysis-from" v-model="filters.dateFrom" :disabled="!filters.event" @change="reload" />
        </div>
        <div v-if="tab !== 'progress'" class="form-group">
          <label for="analysis-to">{{ $t('analysis.date_to') }}</label>
          <DateInput id="analysis-to" v-model="filters.dateTo" :disabled="!filters.event" @change="reload" />
        </div>
      </div>
    </section>

    <div v-if="!filters.event" class="card empty-state">{{ $t('analysis.choose_study_hint') }}</div>
    <template v-else>
      <BaseTabs class="analysis-tabs" :model-value="tab" :tabs="tabList" :label="$t('analysis.title')" id-prefix="analysis"
                @update:model-value="openTab" />
      <div :id="panelIdFor('analysis')" role="tabpanel" :aria-labelledby="tabIdFor('analysis', tab)">
      <p v-if="loading" class="loading-state">{{ $t('common.loading') }}</p>

      <StudyProgressTab v-else-if="tab === 'progress' && data" :progress="data.progress" @open="openReport" @download="download('progress')" />
      <StudyQuestionsTab v-else-if="tab === 'questions' && data" v-model:search="search" v-model:split="questionSplit" :questions="data.questions"
                         @split="load" @download="download('questions')" />
      <StudySignalsTab v-else-if="tab === 'biosignals'" :signals="signals" />
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import StudyProgressTab from '@/components/domain/analysis/StudyProgressTab.vue'
import StudyQuestionsTab from '@/components/domain/analysis/StudyQuestionsTab.vue'
import StudySignalsTab from '@/components/domain/analysis/StudySignalsTab.vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseTabs from '@/components/ui/BaseTabs.vue'
import DateInput from '@/components/ui/DateInput.vue'
import { useStudySignals } from '@/composables/analysis/useStudySignals'
import { useTour } from '@/composables/help/useTour'
import { useAuth } from '@/composables/useAuth'
import { useDownload } from '@/composables/useDownload'
import { useStudyMemory } from '@/composables/useStudyMemory'
import api, { reportApiError } from '@/services/api'
import { analysisParams, conditionParams } from '@/utils/analysis/studyAnalysis'
import { latestOnly } from '@/utils/latest'
import { panelIdFor, tabIdFor } from '@/utils/ui/tabs'
import { isSame } from '@/utils/values'

const TABS = ['progress', 'questions', 'biosignals']
const { t } = useI18n()
const tabList = computed(() => TABS.map(name => ({ key: name, label: t(`analysis.tab_${name}`) })))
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
const signals = useStudySignals(filters)

const groupOptions = computed(() => groups.value.filter(group => isSame(group.event, filters.event)))
const pageGroupOptions = computed(() => {
  const ids = events.value.find(study => isSame(study.id, filters.event))?.page_groups || []
  return pageGroups.value.filter(group => ids.includes(group.id))
})

const askAnswers = latestOnly()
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

const reload = () => {
  signals.forgetResult()
  load()
  if (tab.value === 'biosignals') return signals.loadStreams()
  signals.forgetStreams()
}

const onEventChange = () => {
  filters.group = ''
  filters.pageGroup = ''
  questionSplit.value = ''
  router.replace({ query: filters.event ? { event: filters.event } : {} })
  reload()
}

watch(() => String(route.query.event || ''), (wanted) => {
  if (wanted === filters.event || !events.value.some(study => isSame(study.id, wanted))) return
  filters.event = wanted
  onEventChange()
})
const openTab = (name) => {
  tab.value = name
  if (name === 'biosignals' && !signals.state.available.length) signals.loadStreams()
}

const { download: saveCsv } = useDownload()
const download = (what) => saveCsv('analysis/study/', `${what}.csv`, {
  ...analysisParams(filters), ...(what === 'questions' ? conditionParams(questionSplit.value) : {}), download: what
})

const openReport = (cell, row) => {
  router.push({ path: '/sessions/reports/single', query: { sessionId: cell.session_id, eventId: filters.event, subjectId: row.subject_id } })
}

const { recallStudy, rememberStudy } = useStudyMemory()
watch(() => filters.event, (id) => { if (id && !tour.active.value) rememberStudy(id) })

onMounted(async () => {
  signals.lab.loadBands()
  try {
    const [studies, allGroups, allPageGroups] = await Promise.all([
      api.get('events/'), api.get('event-management/groups/'), api.get('page-groups/')
    ])
    events.value = [...studies.data].sort((a, b) => Number(Boolean(a.is_practice)) - Number(Boolean(b.is_practice)))
    groups.value = allGroups.data
    pageGroups.value = allPageGroups.data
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
.analysis-tabs { margin: var(--space-3) 0 var(--space-4); }
</style>
