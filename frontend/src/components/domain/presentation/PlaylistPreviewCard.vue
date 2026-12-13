<template>
  <div class="card">
    <h3 class="card-title">
      {{ $t('views.session_control.playlist_preview') }}
      <span class="total">{{ $t('views.session_control.total_duration') }}: {{ schedule.totalExpected }}</span>
    </h3>
    <ul class="preview-list">
      <li v-for="(item, idx) in schedule.items" :key="idx" class="preview-item">
        <div class="preview-head">
          <strong>{{ idx + 1 }}. {{ item.name }} <span class="duration">[<AppIcon v-if="item.isUntimed" name="infinity" :label="$t('views.playlist.untimed')" /><template v-else>{{ formatDuration(item.duration) }}</template>]</span></strong>
          <span>{{ item.isUntimed ? $t('views.session_control.manual') : formatDuration(item.duration) }}</span>
        </div>

        <div v-if="item.hasOverlapWarning" class="overlap-warning">
          <AppIcon name="alert" tone="warn" /> {{ $t('views.session_control.overlap_warning', { time: item.effectiveTransS }) }}
        </div>

        <div class="preview-times">
          <div class="start"><AppIcon name="play" :size="12" /> Start: {{ item.startStr }}</div>
          <div v-if="showTransitions"><AppIcon name="chevronRight" :size="12" /> Trans In: {{ item.transEndStr }}</div>
          <div v-if="showTransitions"><AppIcon name="chevronLeft" :size="12" /> Trans Out: {{ item.transStartStr }}</div>
          <div class="end"><AppIcon name="stop" :size="12" /> End: {{ item.endStr }}</div>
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
.total { display: block; font-size: var(--fs-sm); color: var(--text-muted); font-weight: normal; margin-top: 5px; }
.preview-list { list-style: none; padding: 0; margin: 0; max-height: 350px; overflow-y: auto; }
.preview-item { padding: 10px 0; border-bottom: 1px solid var(--border); font-size: var(--fs-sm); }
.preview-head { display: flex; justify-content: space-between; margin-bottom: 5px; }
.duration { color: var(--accent-text); }
.overlap-warning { color: var(--warning-text); font-size: var(--fs-xs); margin-bottom: 5px; font-weight: bold; }
.preview-times { display: grid; grid-template-columns: 1fr 1fr; color: var(--text-muted); font-size: var(--fs-sm); gap: 4px; }
.start { color: var(--success-text); }
.end { color: var(--danger-text); }
</style>
