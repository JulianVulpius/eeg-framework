<template>
  <div class="session-report pb-40">
    <BaseBreadcrumb :items="breadcrumbItems" />

    <div class="page-header mb-20">
      <h1 class="page-title-lg">{{ title }}</h1>
    </div>

    <div v-if="isLoading" class="loading-state">{{ $t('common.loading') }}</div>

    <ReportUnavailable v-else-if="missingSelection" />
    <ReportUnavailable v-else-if="loadFailed" :message="$t('views.report.load_failed')" />

    <div v-else class="report-content">
      <div v-if="reports.length === 0" class="card empty-state">
        {{ $t('views.report.no_data') }}
      </div>

      <SessionReportDisplay v-for="report in reports" :key="report.session_id" :report="report" />
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import api from '@/services/api'
import BaseBreadcrumb from '@/components/ui/BaseBreadcrumb.vue'
import SessionReportDisplay from '@/components/domain/SessionReportDisplay.vue'
import ReportUnavailable from '@/components/domain/ReportUnavailable.vue'
import { queryId } from '@/utils/routeQuery'

const props = defineProps({ of: { type: String, required: true } })

const route = useRoute()
const { t } = useI18n()

const byAppointment = props.of === 'page_group'
const eventId = queryId(route.query.eventId)
const chosenId = queryId(route.query[byAppointment ? 'pageGroupId' : 'subjectId'])
const missingSelection = eventId === null || chosenId === null
const reports = ref([])
const isLoading = ref(true)
const loadFailed = ref(false)

const title = computed(() =>
  byAppointment ? reports.value[0]?.page_group_name || t('views.report.pagegroup_title') : t('views.report.combined_title')
)
const breadcrumbItems = computed(() => [
  { label: t('nav.sessions'), route: '/sessions/list' },
  { label: byAppointment ? t('breadcrumb.history_page_group_report') : t('breadcrumb.history_combined_report'), route: null }
])

const loadReports = async () => {
  if (missingSelection) {
    isLoading.value = false
    return
  }
  try {
    const [sessionsRes, locRes] = await Promise.all([
      api.get(`sessions/?event=${eventId}&${props.of}=${chosenId}`),
      api.get('locations/')
    ])
    const sessions = sessionsRes.data.sort((a, b) => new Date(a.start_datetime) - new Date(b.start_datetime))
    const answers = await Promise.all(sessions.map(session => api.get(`sessions/${session.id}/report/`)))
    reports.value = answers.map((res, index) => ({
      ...res.data,
      start_time: sessions[index].start_datetime,
      location_name: locRes.data.find(l => l.id === sessions[index].location)?.name || '-'
    }))
  } catch (error) {
    console.error('failed to load the reports', error)
    loadFailed.value = true
  } finally {
    isLoading.value = false
  }
}

onMounted(loadReports)
</script>
