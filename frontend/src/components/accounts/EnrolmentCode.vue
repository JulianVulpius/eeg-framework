<template>
  <p v-if="identifier" class="identifier" data-testid="enrol-identifier">
    {{ $t('enrolment.your_identifier') }} <strong>{{ identifier }}</strong>
    <small>{{ $t('enrolment.identifier_hint') }}</small>
  </p>
</template>

<script setup>
defineProps({ identifier: { type: String, default: '' } })
</script>

<style scoped>
.identifier { padding: var(--space-3); background: var(--surface-2); border-radius: var(--radius); margin: var(--space-3) 0; }
.identifier strong { font-size: var(--fs-lg); }
.identifier small { display: block; margin-top: var(--space-1); color: var(--text-2); }
</style>
