<template>
  <ReportPage :crumb="crumb" :titleOf="() => $t('views.report.title')" :missing="sessionId === null" :load="load" />
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import ReportPage from '@/components/domain/sessions/ReportPage.vue'
import api from '@/services/api'
import { queryId } from '@/utils/ui/routeQuery'

const { t } = useI18n()
const route = useRoute()
const sessionId = queryId(route.query.sessionId)

const crumb = computed(() => {
  const label = t('breadcrumb.history_single_report')
  return sessionId === null ? label : `${label} #${sessionId}`
})
const load = async () => [(await api.get(`sessions/${sessionId}/report/`)).data]
</script>
