<template>
  <div class="terminal-card">
    <div class="terminal-header">
      <h3>
        {{ $t('views.session_control.live_log') }}
        <span v-if="sync.linked" class="sync" :class="syncClass">{{ syncText }}</span>
      </h3>
      <div>
        <button class="btn btn-secondary btn-log" @click="$emit('export-txt')">{{ $t('views.session_control.export_txt') }}</button>
        <button class="btn btn-secondary btn-log" @click="$emit('export-csv')">{{ $t('views.session_control.export_csv') }}</button>
        <button class="btn btn-danger btn-log btn-last" :disabled="running" @click="$emit('clear')">{{ $t('actions.clear') }}</button>
      </div>
    </div>
    <div class="terminal-body">
      <div v-for="(log, index) in visibleLogs" :key="logs.length - index" class="terminal-line">
        <span class="terminal-time">[{{ log.time }} | {{ log.sessionDur }}]</span>
        <span class="terminal-msg" :class="{ warning: log.isWarning }">{{ log.msg }}</span>
        <span v-if="log.kind === 'trigger'" class="terminal-status" :class="statusClass(log)"><AppIcon v-if="triggerStatusIcon(log)" :name="triggerStatusIcon(log).name" :size="12" /> {{ triggerStatusText(log, t) }}</span>
      </div>
      <div v-if="logs.length > visibleLogs.length" class="terminal-empty">{{ $t('views.session_control.log_older_entries', { count: logs.length - visibleLogs.length }) }}</div>
      <div v-if="logs.length === 0" class="terminal-empty">{{ $t('views.session_control.waiting_events') }}</div>
    </div>
  </div>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { triggerStatusIcon, triggerStatusText } from '@/utils/presentation'

const MAX_VISIBLE_LOG_LINES = 300

const props = defineProps({
  logs: { type: Array, required: true },
  running: { type: Boolean, default: false },
  sync: { type: Object, default: () => ({ linked: false, unsynced: 0, error: null }) }
})
defineEmits(['export-txt', 'export-csv', 'clear'])

const { t } = useI18n()

const visibleLogs = computed(() => props.logs.slice(0, MAX_VISIBLE_LOG_LINES))

const statusClass = (log) => log.status === 'confirmed' ? 'ok' : (log.status === 'pending' ? 'pending' : 'failed')

const syncClass = computed(() => props.sync.error ? 'failed' : (props.sync.unsynced > 0 ? 'pending' : 'ok'))
const syncText = computed(() => {
  if (props.sync.error) return t('views.session_control.log_sync_error', { error: props.sync.error })
  if (props.sync.unsynced > 0) return t('views.session_control.log_sync_pending', { count: props.sync.unsynced })
  return t('views.session_control.log_sync_ok')
})
</script>

<style scoped>
.btn-log { min-height: 26px; padding: 0 10px; font-size: var(--fs-xs); margin-right: var(--space-2); background: transparent; color: var(--terminal-text); border-color: var(--terminal-line); box-shadow: none; }
.btn-log:hover:not(:disabled) { background: var(--terminal-line); color: var(--terminal-text); border-color: var(--terminal-muted); }
.btn-log.btn-danger { color: var(--terminal-error); }
.btn-last { margin-right: 0; }
.terminal-msg { color: var(--terminal-text); }
.terminal-msg.warning { color: var(--terminal-error); }
.terminal-status { margin-left: var(--space-2); font-size: 0.85em; white-space: nowrap; }
.terminal-status.ok, .sync.ok { color: var(--terminal-ok); }
.terminal-status.pending, .sync.pending { color: var(--terminal-muted); }
.terminal-status.failed, .sync.failed { color: var(--terminal-error); }
.sync { margin-left: 10px; font-size: var(--fs-xs); font-weight: var(--fw-normal); }
</style>
