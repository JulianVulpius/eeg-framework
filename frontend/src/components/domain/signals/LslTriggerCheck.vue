<template>
  <p class="sync-check" :class="`sync-${state}`">
    <template v-if="state === 'ok'"><AppIcon name="check" /> {{ $t('lsl.sync.ok', { n: check.matched, ms: shownNumber(check.max_deviation_ms ?? 0) }) }}</template>
    <template v-else-if="state === 'warn'">
      <AppIcon name="alert" /> {{ $t('lsl.sync.warn', { matched: check.matched, total: check.triggers_in_file_window }) }}
    </template>
    <template v-else-if="state === 'markers_only'">{{ $t('lsl.sync.markers_only', { n: check.markers }) }}</template>
    <template v-else>{{ $t('lsl.sync.none') }}</template>
    <small v-if="check && check.triggers_without_lsl_time" class="d-block">
      {{ $t('lsl.sync.without_lsl_time', check.triggers_without_lsl_time) }}
    </small>
    <small v-if="check && check.markers_truncated" class="d-block">{{ $t('lsl.sync.truncated') }}</small>
    <small v-if="check && check.names_unclear" class="d-block">
      {{ $t('lsl.sync.names_unclear', check.names_unclear) }}
    </small>
  </p>
</template>

<script setup>
import { computed } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { shownNumber } from '@/utils/numberText'
import { triggerCheckState } from '@/utils/signals/lsl'

const props = defineProps({
  check: { type: Object, default: null }
})
const state = computed(() => triggerCheckState(props.check))
</script>

<style scoped>
.sync-check { font-size: var(--fs-sm); padding: 6px 10px; border-radius: var(--radius); margin: var(--space-2) 0; background: var(--surface-2);
  color: var(--text-2); }
.sync-ok { background: var(--success-subtle); color: var(--success-text); }
.sync-warn { background: var(--warning-subtle); color: var(--warning-text); }
</style>
