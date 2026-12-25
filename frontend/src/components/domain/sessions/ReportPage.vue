<template>
  <div class="session-report pb-40">
    <BaseBreadcrumb :items="[{ label: $t('nav.sessions'), route: '/sessions/list' }, { label: crumb, route: null }]" />
    <div class="page-header mb-20">
      <h1 class="page-title-lg">{{ titleOf(reports) }}</h1>
    </div>

    <ReportUnavailable v-if="missing" />
    <div v-else-if="loading" class="loading-state">{{ $t('common.loading') }}</div>
    <ReportUnavailable v-else-if="failed" :message="$t('views.report.load_failed')" />
    <div v-else class="report-content">
      <div v-if="!reports.length" class="card empty-state">{{ $t('views.report.no_data') }}</div>
      <SessionReportDisplay v-for="report in reports" :key="report.session_id" :report="report" />
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import BaseBreadcrumb from '@/components/ui/BaseBreadcrumb.vue'
import ReportUnavailable from '@/components/domain/sessions/ReportUnavailable.vue'
import SessionReportDisplay from '@/components/domain/sessions/SessionReportDisplay.vue'

const props = defineProps({
  crumb: { type: String, required: true },
  titleOf: { type: Function, required: true },
  missing: { type: Boolean, default: false },
  load: { type: Function, required: true }
})

const reports = ref([])
const loading = ref(true)
const failed = ref(false)

onMounted(async () => {
  if (props.missing) return
  try {
    reports.value = await props.load()
  } catch (error) {
    console.error('failed to load the reports', error)
    failed.value = true
  } finally {
    loading.value = false
  }
})
</script>
