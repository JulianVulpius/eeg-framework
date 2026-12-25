<template>
  <ReportPage :crumb="$t(texts.crumb)" :titleOf="titleOf" :missing="studyId === null || chosenId === null" :load="load" />
</template>

<script setup>
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import ReportPage from '@/components/domain/sessions/ReportPage.vue'
import api from '@/services/api'
import { queryId } from '@/utils/ui/routeQuery'

const KINDS = {
  subject: { query: 'subjectId', title: 'views.report.combined_title', crumb: 'breadcrumb.history_combined_report' },
  page_group: { query: 'pageGroupId', title: 'views.report.pagegroup_title', crumb: 'breadcrumb.history_page_group_report' }
}

const props = defineProps({ of: { type: String, required: true } })

const { t } = useI18n()
const route = useRoute()
const texts = KINDS[props.of]
const studyId = queryId(route.query.eventId)
const chosenId = queryId(route.query[texts.query])

const titleOf = (reports) => (props.of === 'page_group' && reports[0]?.page_group_name) || t(texts.title)

const load = async () => {
  const [{ data: found }, { data: locations }] = await Promise.all([
    api.get(`sessions/?event=${studyId}&${props.of}=${chosenId}`), api.get('locations/')
  ])
  const sessions = [...found].sort((a, b) => new Date(a.start_datetime) - new Date(b.start_datetime))
  const reports = await Promise.all(sessions.map(session => api.get(`sessions/${session.id}/report/`)))
  return reports.map(({ data }, index) => ({
    ...data,
    start_time: sessions[index].start_datetime,
    location_name: locations.find(location => location.id === sessions[index].location)?.name || '-'
  }))
}
</script>
