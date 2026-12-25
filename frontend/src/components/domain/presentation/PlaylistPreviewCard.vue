<template>
  <div class="card">
    <p class="total">{{ $t('views.session_control.total_duration') }}: {{ schedule.totalExpected }}</p>
    <ul class="preview-list">
      <li v-for="(item, idx) in schedule.items" :key="idx" class="preview-item">
        <div class="preview-head">
          <strong>{{ idx + 1 }}. {{ item.name }}</strong>
          <span>{{ item.isUntimed ? $t('views.session_control.manual') : formatDuration(item.duration) }}</span>
        </div>

        <div v-if="item.hasOverlapWarning" class="overlap-warning">
          <AppIcon name="alert" tone="warn" /> {{ $t('views.session_control.overlap_warning', { time: item.effectiveTransS }) }}
        </div>

        <div class="preview-times">
          <div class="start"><AppIcon name="play" :size="12" /> {{ $t('views.session_control.role_start') }}: {{ item.startStr }}</div>
          <div v-if="showTransitions">
            <AppIcon name="chevronRight" :size="12" /> {{ $t('views.session_control.role_trans_end') }}: {{ item.transEndStr }}
          </div>
          <div v-if="showTransitions">
            <AppIcon name="chevronLeft" :size="12" /> {{ $t('views.session_control.role_trans_start') }}: {{ item.transStartStr }}
          </div>
          <div class="end"><AppIcon name="stop" :size="12" /> {{ $t('views.session_control.role_end') }}: {{ item.endStr }}</div>
        </div>
      </li>
    </ul>
  </div>
</template>

<script setup>
import { useFormatters } from '@/composables/useFormatters'
import AppIcon from '@/components/ui/AppIcon.vue'

defineProps({
  schedule: { type: Object, required: true },
  showTransitions: { type: Boolean, default: false }
})

const { formatDuration } = useFormatters()
</script>

<style scoped>
.total { margin: 0; font-size: var(--fs-sm); color: var(--text-muted); }
.preview-list { list-style: none; padding: 0; margin: 0; max-height: 350px; overflow-y: auto; }
.preview-item { padding: 10px 0; border-bottom: 1px solid var(--border); font-size: var(--fs-sm); }
.preview-head { display: flex; justify-content: space-between; margin-bottom: 5px; }
.overlap-warning { color: var(--warning-text); font-size: var(--fs-xs); margin-bottom: 5px; font-weight: bold; }
.preview-times { display: grid; color: var(--text-muted); font-size: var(--fs-sm); gap: 4px; }
.start { color: var(--success-text); }
.end { color: var(--danger-text); }
</style>
