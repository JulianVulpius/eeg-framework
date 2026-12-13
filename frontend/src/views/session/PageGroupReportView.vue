<template>
  <div class="session-report pb-40">
    <BaseBreadcrumb :items="breadcrumbItems" />

    <div class="page-header mb-20">
      <h1 class="page-title-lg">
        {{ pageGroupReports.length > 0 ? pageGroupReports[0].page_group_name : $t('views.report.pagegroup_title') }}
      </h1>
    </div>

    <div v-if="isLoading" class="loading-state">{{ $t('common.loading') }}</div>

    <ReportUnavailable v-else-if="missingSelection" />
    <ReportUnavailable v-else-if="loadFailed" :message="$t('views.report.load_failed')" />

    <div v-else class="report-content">
      <div v-if="pageGroupReports.length === 0" class="card empty-state">
        {{ $t('views.report.no_data') }}
      </div>

      <SessionReportDisplay 
        v-for="report in pageGroupReports" 
        :key="report.session_id" 
        :report="report" 
      />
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

const route = useRoute()
const { t } = useI18n()

const eventId = queryId(route.query.eventId)
const pageGroupId = queryId(route.query.pageGroupId)
const missingSelection = eventId === null || pageGroupId === null
const pageGroupReports = ref([])
const isLoading = ref(true)
const loadFailed = ref(false)

const breadcrumbItems = computed(() => [
  { label: t('nav.session_history'), route: '/sessions/history' },
  { label: t('breadcrumb.history_page_group_report'), route: null }
])

const loadPageGroupReport = async () => {
  if (missingSelection) {
    isLoading.value = false
    return
  }
  try {
    const [sessionsRes, locRes] = await Promise.all([
      api.get(`sessions/?event=${eventId}&page_group=${pageGroupId}`),
      api.get('locations/')
    ])
    
    let sessions = sessionsRes.data
    sessions.sort((a, b) => new Date(a.start_datetime) - new Date(b.start_datetime))

    const reportPromises = sessions.map(session => api.get(`sessions/${session.id}/report/`))
    const reportsResponses = await Promise.all(reportPromises)
    
    pageGroupReports.value = reportsResponses.map((res, index) => {
      const originalSession = sessions[index]
      const locName = locRes.data.find(l => l.id === originalSession.location)?.name || '-'

      return {
        ...res.data,
        start_time: originalSession.start_datetime,
        location_name: locName
      }
    })
  } catch (error) {
    console.error('failed to load page group report', error)
    loadFailed.value = true
  } finally {
    isLoading.value = false
  }
}

onMounted(loadPageGroupReport)
</script>