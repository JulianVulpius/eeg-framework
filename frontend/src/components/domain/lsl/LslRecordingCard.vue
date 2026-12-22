<template>
  <div :class="plain ? 'lsl-plain' : 'card lsl-card'" data-testid="lsl-card">
    <div v-if="!plain" class="lsl-head">
      <h3 class="lsl-title">{{ $t('lsl.card.title') }}</h3>
      <router-link class="small-link" to="/sessions/lsl">{{ $t('lsl.card.open_page') }}</router-link>
    </div>

    <p v-if="statusError && quiet" class="hint" data-testid="lsl-needs-engine">{{ $t('lsl.card.needs_engine') }}</p>
    <p v-else-if="statusError" class="note note-warning">
      {{ $t('lsl.card.engine_unreachable') }} <small class="d-block">{{ statusError }}</small>
    </p>
    <p v-else-if="status && !status.available" class="note note-warning">
      {{ $t('lsl.card.not_available') }} <small class="d-block">{{ status.error }}</small>
    </p>

    <template v-if="status && status.available">
      <ul v-if="openChecks.length" class="lsl-checks">
        <li v-for="(check, i) in openChecks" :key="`${check.key}-${i}`" :class="`lv-${shownLevel(check)}`" :data-check="check.key">
          <span class="lv-icon" aria-hidden="true"><AppIcon :name="icon(shownLevel(check)).name" :tone="icon(shownLevel(check)).tone" :size="14" /></span>
          <span>
            {{ checkText(check) }}
            <small v-if="shownLevel(check) !== 'ok' && shownLevel(check) !== 'idle' && check.detail" class="d-block text-muted">{{ check.detail }}</small>
            <LabRecorderStart v-if="check.key === 'labrecorder' && check.level === 'error'" :info="check.params" @started="runChecks" />
          </span>
        </li>
      </ul>
      <p v-if="!checks.length && checking" class="hint">{{ $t('lsl.card.checking') }}</p>
      <details v-if="doneChecks.length" class="lsl-done" data-testid="lsl-done">
        <summary>{{ $t('views.session_control.preflight_done', { n: doneChecks.length }) }}</summary>
        <ul class="lsl-checks">
          <li v-for="(check, i) in doneChecks" :key="`${check.key}-${i}`" class="lv-ok" :data-check="check.key">
            <span class="lv-icon" aria-hidden="true"><AppIcon name="check" tone="ok" :size="14" /></span>
            <span>{{ checkText(check) }}</span>
          </li>
        </ul>
      </details>

      <div v-if="phase === 'recording' && current" class="rec-state">
        <span class="rec-dot" aria-hidden="true"></span>
        <span>
          <strong>{{ $t('lsl.card.recording') }}</strong> {{ current.filename }}
          <small class="d-block text-muted">
            {{ formatElapsed(current.elapsed_s || 0) }} · {{ formatBytes(current.size) }}
            <template v-if="current.file_seen === false"> · <AppIcon name="alert" /> {{ $t('lsl.card.file_not_seen') }}</template>
          </small>
        </span>
      </div>

      <label class="check-row">
        <input v-model="auto" type="checkbox" :disabled="phase !== 'idle' || locked" @change="saveFlag(LSL_AUTO_KEY, auto)" />
        {{ $t('lsl.card.auto') }}
      </label>

      <div class="lsl-actions">
        <button type="button" class="btn btn-secondary btn-sm" :disabled="checking || phase !== 'idle'" @click="runChecks">
          <AppIcon name="refresh" /> {{ $t('lsl.card.check') }}
        </button>
        <button v-if="phase !== 'recording'" type="button" class="btn btn-primary btn-sm"
                :disabled="phase !== 'idle' || !ready" @click="startRecording()">
          <AppIcon name="dot" filled /> {{ phase === 'starting' ? $t('lsl.card.starting') : $t('lsl.card.start') }}
        </button>
        <button v-else type="button" class="btn btn-danger btn-sm" @click="stopRecording()">
          <AppIcon name="stop" /> {{ $t('lsl.card.stop') }}
        </button>
      </div>
      <p v-if="!sessionId" class="hint">{{ $t('lsl.card.no_session') }}</p>
      <p v-if="phase === 'stopping'" class="hint">{{ $t('lsl.card.stopping') }}</p>
      <p v-if="phase === 'importing'" class="hint">{{ $t('lsl.card.importing') }}</p>
      <p v-if="error" class="note note-danger">{{ error }}</p>

      <div v-if="lastStop && phase === 'idle'" class="lsl-result">
        <p v-if="lastStop.known === false" class="hint">{{ $t('lsl.card.stopped_unknown') }}</p>
        <template v-else>
          <p class="hint">
            {{ $t('lsl.card.saved', { file: lastStop.filename, size: formatBytes(lastStop.size), duration: formatElapsed(lastStop.duration_s || 0) }) }}
          </p>
          <p v-if="lastStop.exists === false" class="note note-danger">{{ $t('lsl.card.file_missing') }}</p>
        </template>
        <template v-if="imported">
          <p class="note note-success"><AppIcon name="check" /> {{ $t('lsl.card.imported') }}</p>
          <ul class="stream-list">
            <li v-for="s in importedStreams" :key="s.id">{{ streamLabel(s, $t('lsl.irregular')) }}
              <small class="text-muted"> · {{ s.marker_count != null ? $t('lsl.markers_n', { n: s.marker_count }) : $t('lsl.samples_n', { n: s.sample_count }) }}</small>
            </li>
          </ul>
          <LslTriggerCheck :check="imported.metadata?.trigger_check" />
          <p v-if="importInfo?.move_error" class="hint">{{ $t('lsl.card.move_failed') }}</p>
          <button type="button" class="btn btn-secondary btn-sm" :disabled="rechecking" @click="recheck"><AppIcon name="refresh" /> {{ $t('lsl.card.recheck') }}</button>
        </template>
        <template v-else-if="importError">
          <p class="note note-danger">{{ importError }}</p>
          <button v-if="sessionId && lastStop.filename" type="button" class="btn btn-secondary btn-sm" @click="importFile(lastStop.filename)">
            {{ $t('lsl.card.import_again') }}
          </button>
        </template>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import api, { apiErrorMessage } from '@/services/api'
import { engineError, lslApi } from '@/services/engineApi'
import { formatElapsed } from '@/utils/biosignal'
import { formatBytes, loadFlag, saveFlag, streamLabel } from '@/utils/lsl'
import { LSL_AUTO_KEY } from '@/utils/recordingPlan'
import { holdAwake, releaseAwake } from '@/composables/useIdleLogout'
import LslTriggerCheck from './LslTriggerCheck.vue'
import LabRecorderStart from './LabRecorderStart.vue'

const props = defineProps({
  quiet: { type: Boolean, default: false },
  plain: { type: Boolean, default: false },
  sessionId: { type: Number, default: null },
  participant: { type: String, default: '' },
  task: { type: String, default: '' },
  locked: { type: Boolean, default: false },
  logBusy: { type: Boolean, default: false }
})
const emit = defineEmits(['imported'])
const { t } = useI18n()

const status = ref(null)
const statusError = ref('')
const checks = ref([])
const ready = ref(false)
const checking = ref(false)
const phase = ref('idle')
const current = ref(null)
const lastStop = ref(null)
const imported = ref(null)
const importInfo = ref(null)
const importError = ref('')
const rechecking = ref(false)
const error = ref('')
const auto = ref(loadFlag(LSL_AUTO_KEY, false))
let poll = null

const importedStreams = computed(() => imported.value?.metadata?.streams || [])
const icon = (level) => ({ ok: { name: 'check', tone: 'ok' }, warn: { name: 'alert', tone: 'warn' }, error: { name: 'x', tone: 'error' },
  idle: { name: 'circle', tone: 'muted' } }[level] || { name: 'minus', tone: 'muted' })
const shownLevel = (check) => (check.key === 'labrecorder' && check.level === 'error' && !auto.value && phase.value === 'idle'
  ? 'idle' : check.level)
const openChecks = computed(() => checks.value.filter(check => shownLevel(check) !== 'ok'))
const doneChecks = computed(() => checks.value.filter(check => shownLevel(check) === 'ok'))
const checkText = (check) => {
  const params = { ...(check.params || {}) }
  for (const key of ['mode', 'active']) if (params[key]) params[key] = t(`lsl.modes.${params[key]}`)
  return t(`lsl.check.${check.key}.${shownLevel(check)}`, params)
}

watch(phase, (value) => (value === 'recording' ? holdAwake('lsl') : releaseAwake('lsl')))

const loadStatus = async () => {
  try {
    status.value = await lslApi.status()
    statusError.value = ''
    const rec = status.value.recording
    if (rec?.recording) {
      current.value = rec.current
      if (phase.value === 'idle') phase.value = 'recording'
    } else if (phase.value === 'recording') {
      phase.value = 'idle'
    }
  } catch (err) {
    statusError.value = engineError(err)
  }
}

const runChecks = async () => {
  checking.value = true
  try {
    const result = await lslApi.preflight()
    checks.value = result.checks
    ready.value = result.ready
  } catch (err) {
    checks.value = []
    ready.value = false
    error.value = engineError(err)
  } finally {
    checking.value = false
  }
}

const startRecording = async () => {
  error.value = ''
  phase.value = 'starting'
  try {
    current.value = await lslApi.startRecording({ session_id: props.sessionId, participant: props.participant, task: props.task })
    phase.value = 'recording'
    lastStop.value = null
    imported.value = null
    importError.value = ''
    startPolling()
    return true
  } catch (err) {
    error.value = engineError(err, t('lsl.card.start_failed'))
    phase.value = 'idle'
    return false
  }
}

const waitForLog = async () => {
  for (let i = 0; i < 30 && props.logBusy; i++) await new Promise(r => setTimeout(r, 500))
}

const importFile = async (name) => {
  importError.value = ''
  phase.value = 'importing'
  await waitForLog()
  try {
    const res = await api.post('lsl/import/', { session: props.sessionId, file: name }, { hideToast: true })
    imported.value = res.data.recording
    importInfo.value = { moved_to: res.data.moved_to, move_error: res.data.move_error }
    emit('imported', res.data.recording)
  } catch (err) {
    importError.value = apiErrorMessage(err, t('lsl.card.import_failed'))
  } finally {
    phase.value = 'idle'
  }
}

const stopRecording = async () => {
  error.value = ''
  phase.value = 'stopping'
  stopPolling()
  try {
    lastStop.value = await lslApi.stopRecording()
    current.value = null
    if (props.sessionId && lastStop.value.known && lastStop.value.exists !== false && lastStop.value.filename) {
      await importFile(lastStop.value.filename)
      return
    }
  } catch (err) {
    error.value = engineError(err, t('lsl.card.stop_failed'))
  }
  phase.value = 'idle'
}

const recheck = async () => {
  if (!imported.value) return
  rechecking.value = true
  try {
    imported.value = (await api.post(`recordings/${imported.value.id}/xdf/`)).data
  } catch {} finally {
    rechecking.value = false
  }
}

const startPolling = () => {
  stopPolling()
  poll = setInterval(loadStatus, 3000)
}
const stopPolling = () => { clearInterval(poll); poll = null }

const startForPresentation = async () => {
  if (!auto.value || phase.value === 'recording') return true
  if (!ready.value) await runChecks()
  if (!ready.value) {
    error.value = t('lsl.card.not_ready')
    return false
  }
  return startRecording()
}
const stopForPresentation = async () => {
  if (!auto.value || phase.value !== 'recording') return
  await new Promise(r => setTimeout(r, 2000))
  if (phase.value === 'recording') await stopRecording()
}

defineExpose({ startForPresentation, stopForPresentation, auto, phase })

onMounted(async () => {
  await loadStatus()
  if (status.value?.available) {
    if (phase.value === 'recording') startPolling()
    runChecks()
  }
})
onBeforeUnmount(() => {
  stopPolling()
  releaseAwake('lsl')
})
</script>

<style scoped>
.lsl-head { display: flex; align-items: baseline; gap: var(--space-3); }
.lsl-head .small-link { margin-left: auto; }
.lsl-title { margin: 0 0 var(--space-3); }
.small-link { font-size: var(--fs-sm); }
.lsl-checks { list-style: none; padding: 0; margin: 0 0 var(--space-3); display: grid; gap: 6px; }
.lsl-checks li { display: flex; gap: var(--space-2); align-items: flex-start; font-size: var(--fs-sm); padding: 6px 10px; border-radius: var(--radius); border: 1px solid var(--border); }
.lsl-done { margin-bottom: var(--space-3); font-size: var(--fs-sm); color: var(--text-muted); }
.lsl-done summary { cursor: pointer; }
.lsl-done .lsl-checks { margin: var(--space-2) 0 0; }
.lv-icon { display: inline-flex; align-items: center; justify-content: center; width: 18px; height: 18px; border-radius: 50%; flex-shrink: 0; font-size: var(--fs-xs); font-weight: var(--fw-bold); color: var(--on-accent); }
.lv-ok .lv-icon { background: var(--success); }
.lv-warn { background: var(--warning-subtle); border-color: var(--warning-border); color: var(--warning-text); }
.lv-warn .lv-icon { background: var(--warning); }
.lv-error { background: var(--danger-subtle); border-color: var(--danger-border); color: var(--danger-text); }
.lv-error .lv-icon { background: var(--danger); }
.lv-idle { color: var(--text-2); }
.lv-idle .lv-icon { background: var(--surface-3); color: var(--text-2); border: 1px solid var(--border-strong); }
.rec-state { display: flex; gap: var(--space-3); align-items: center; padding: 8px 10px; border-radius: var(--radius); background: var(--danger-subtle); margin-bottom: var(--space-3); font-size: var(--fs-sm); }
.rec-dot { width: 12px; height: 12px; border-radius: 50%; background: var(--danger); animation: blink 1.2s infinite; flex-shrink: 0; }
@keyframes blink { 50% { opacity: 0.3; } }
@media (prefers-reduced-motion: reduce) { .rec-dot { animation: none; } }
.check-row { display: flex; align-items: center; gap: 8px; font-weight: normal; font-size: var(--fs-sm); margin-bottom: var(--space-3); cursor: pointer; }
.lsl-actions { display: flex; gap: var(--space-2); flex-wrap: wrap; }
.hint { font-size: var(--fs-xs); color: var(--text-muted); margin: var(--space-2) 0 0; }
.note { font-size: var(--fs-sm); padding: 6px 10px; border-radius: var(--radius); margin: var(--space-2) 0; }
.lsl-result { margin-top: var(--space-3); border-top: 1px solid var(--border); padding-top: var(--space-3); }
.stream-list { margin: 0 0 var(--space-2); padding-left: 18px; font-size: var(--fs-sm); }
.text-muted { color: var(--text-muted); }
</style>
