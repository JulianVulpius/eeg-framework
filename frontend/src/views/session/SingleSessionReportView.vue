<template>
  <div class="session-report pb-40">
    <BaseBreadcrumb :items="breadcrumbItems" />

    <div class="page-header mb-20">
      <h1 class="page-title-lg">{{ $t('views.report.title') }}</h1>
    </div>

    <div v-if="isLoading" class="loading-state">{{ $t('common.loading') }}</div>

    <ReportUnavailable v-else-if="sessionId === null" />
    <div v-else-if="reportData" class="report-content">
      <SessionReportDisplay :report="reportData" />
    </div>
    <ReportUnavailable v-else :message="$t('views.report.load_failed')" />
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

const sessionId = queryId(route.query.sessionId)
const reportData = ref(null)
const isLoading = ref(true)

const breadcrumbItems = computed(() => [
  { label: t('nav.session_history'), route: '/sessions/history' },
  { label: sessionId === null ? t('breadcrumb.history_single_report') : `${t('breadcrumb.history_single_report')} #${sessionId}`, route: null }
])

const loadReport = async () => {
  if (sessionId === null) {
    isLoading.value = false
    return
  }
  try {
    const response = await api.get(`sessions/${sessionId}/report/`)
    reportData.value = response.data
  } catch (error) {
    console.error(error)
  } finally {
    isLoading.value = false
  }
}

onMounted(loadReport)
</script>