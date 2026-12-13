<template>
  <div class="card empty-state report-unavailable" role="status" data-test="report-unavailable">
    <p>{{ message || $t('views.report.missing_selection') }}</p>
    <router-link to="/sessions/history" class="btn-primary no-underline">{{ $t('views.report.to_history') }}</router-link>
  </div>
</template>

<script setup>
defineProps({
  message: { type: String, default: '' }
})
</script>

<style scoped>
.report-unavailable p { margin: 0 0 var(--space-4); }
</style>
