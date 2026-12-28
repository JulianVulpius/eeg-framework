<template>
  <div data-testid="lsl-card">
    <p v-if="statusError" class="hint" data-testid="lsl-needs-engine">{{ $t('lsl.card.needs_engine') }}</p>
    <p v-else-if="status && !status.available" class="note note-warning">
      {{ $t('lsl.card.not_available') }} <small class="d-block">{{ status.error }}</small>
    </p>

    <template v-if="status && status.available">
      <ul v-if="openChecks.length" class="lsl-checks">
        <li v-for="(check, i) in openChecks" :key="`${check.key}-${i}`" :class="`lv-${check.level}`" :data-check="check.key">
          <span class="lv-icon" aria-hidden="true"><AppIcon v-bind="iconOf(check.level)" :size="14" /></span>
          <span>
            {{ checkText(check) }}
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
        <span class="rec-file">
          <strong>{{ $t('lsl.card.recording') }}</strong> {{ current.filename }}
          <small class="d-block text-muted">
            {{ formatElapsed(current.elapsed_s || 0) }} · {{ formatBytes(current.size) }}
          </small>
        </span>
        <button v-if="!locked" type="button" class="btn btn-secondary btn-sm rec-stop" data-testid="lsl-stop" @click="stopRecording">
          {{ $t('lsl.card.stop') }}
        </button>
      </div>
      <p v-if="problem" class="note note-danger" role="alert" data-testid="lsl-problem">{{ $t(`lsl.card.${problem}`) }}</p>

      <div class="lsl-actions">
        <button type="button" class="btn btn-secondary btn-sm" :disabled="checking || phase !== 'idle'" @click="runChecks">
          <AppIcon name="refresh" /> {{ $t('lsl.card.check') }}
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
            {{ $t('lsl.card.saved', { file: lastStop.filename, size: formatBytes(lastStop.size),
              duration: formatElapsed(lastStop.duration_s || 0) }) }}
          </p>
          <p v-if="lastStop.exists === false" class="note note-danger">{{ $t('lsl.card.file_missing') }}</p>
        </template>
        <template v-if="imported">
          <p class="note note-success"><AppIcon name="check" /> {{ $t('lsl.card.imported') }}</p>
          <ul class="stream-list">
            <li v-for="stream in importedStreams" :key="stream.id">{{ streamLabel(stream, $t('lsl.irregular')) }}
              <small class="text-muted">
                · {{ stream.marker_count != null ? $t('lsl.markers_n', { n: stream.marker_count }) : $t('lsl.samples_n', { n: stream.sample_count }) }}
              </small>
            </li>
          </ul>
          <LslTriggerCheck :check="imported.metadata?.trigger_check" />
          <p v-if="importInfo?.move_error" class="hint">{{ $t('lsl.card.move_failed') }}</p>
          <button type="button" class="btn btn-secondary btn-sm" :disabled="rechecking" @click="recheck">
            <AppIcon name="refresh" /> {{ $t('lsl.card.recheck') }}
          </button>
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
import api, { failureText } from '@/services/api'
import { engineError, lslApi } from '@/services/engineApi'
import { formatElapsed } from '@/utils/signals/biosignal'
import { formatBytes } from '@/utils/files/files'
import { streamLabel } from '@/utils/signals/lsl'
import { holdAwake, releaseAwake } from '@/composables/useIdleLogout'
import { useUnsaved } from '@/composables/useUnsaved'
import LslTriggerCheck from './LslTriggerCheck.vue'
import LabRecorderStart from './LabRecorderStart.vue'
import { wait } from '@/utils/values'

const props = defineProps({
  sessionId: { type: Number, default: null },
  participant: { type: String, default: '' },
  task: { type: String, default: '' },
  logBusy: { type: Boolean, default: false },
  locked: { type: Boolean, default: false }
})
const emit = defineEmits(['imported', 'problem'])
const POLL_MS = 3000
const GROW_MS = 15000
const GROW_WITHOUT_EEG_MS = 180000
const STOP_DELAY_MS = 2000
const LOG_WAIT_MS = 500
const LOG_TRIES = 30
const IN_USE_WAIT_MS = 2000
const IN_USE_TRIES = 8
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
let poll = null
let stopping = null
let hadEeg = false
let eegConfirmed = false
let grown = { size: -1, at: 0 }
let wasUnheard = false
let isNeededHere = false
const lost = ref(false)
const stuck = ref(false)
const unheard = ref(false)
const otherSession = computed(() => phase.value === 'recording' && !!current.value && !!props.sessionId && !!current.value.session_id
  && Number(current.value.session_id) !== props.sessionId)
const problem = computed(() => {
  if (phase.value !== 'recording') return ''
  if (lost.value) return 'recorder_lost'
  if (current.value?.file_seen === false && !current.value.size) return 'file_not_seen'
  if (stuck.value) return 'file_stuck'
  if (unheard.value) return 'markers_unheard'
  return otherSession.value && !props.locked ? 'other_session' : ''
})
watch(problem, (key) => { if (key) emit('problem', t(`lsl.card.${key}`)) })

const importedStreams = computed(() => imported.value?.metadata?.streams || [])
const CHECK_ICONS = { warn: { name: 'alert', tone: 'warn' }, error: { name: 'x', tone: 'error' } }
const iconOf = (level) => CHECK_ICONS[level] || { name: 'minus', tone: 'muted' }
const openChecks = computed(() => checks.value.filter(check => check.level !== 'ok'))
const doneChecks = computed(() => checks.value.filter(check => check.level === 'ok'))
const checkText = (check) => {
  const params = { ...(check.params || {}) }
  for (const key of ['mode', 'active']) if (params[key]) params[key] = t(`lsl.modes.${params[key]}`)
  return t(`lsl.check.${check.key}.${check.level}`, params)
}

const seesEeg = computed(() => checks.value.some(check => check.key === 'eeg' && check.level === 'ok'))

watch(phase, (value) => (value === 'recording' ? holdAwake('lsl') : releaseAwake('lsl')))

const watchSize = (recording) => {
  const size = recording.size ?? null
  const wasNeverSeen = size === null && grown.size < 0
  if (recording.local === false || wasNeverSeen) return
  if (size !== null && size !== grown.size) grown = { size, at: Date.now() }
  stuck.value = Date.now() - grown.at > (seesEeg.value ? GROW_MS : GROW_WITHOUT_EEG_MS)
}

const tellEndedElsewhere = (last) => {
  error.value = t(last?.forgotten ? 'lsl.card.recorder_lost' : 'lsl.card.ended_elsewhere')
  emit('problem', error.value)
}
const loadStatus = async () => {
  const phaseAsked = phase.value
  try {
    status.value = await lslApi.status()
    statusError.value = ''
    if (phase.value !== phaseAsked) return
    const { recording, markers } = status.value
    if (recording?.recording) {
      current.value = recording.current
      lost.value = status.value.labrecorder?.reachable === false
      const isUnheard = Boolean(markers?.active && markers.heard === false)
      unheard.value = isUnheard && wasUnheard
      wasUnheard = isUnheard
      watchSize(recording.current)
      if (phase.value === 'idle') phase.value = 'recording'
    } else if (phase.value === 'recording') {
      phase.value = 'idle'
      if (isNeededHere) tellEndedElsewhere(recording?.last)
      isNeededHere = false
    }
  } catch (failure) {
    statusError.value = engineError(failure)
  }
}

const runChecks = async () => {
  checking.value = true
  try {
    const result = await lslApi.preflight()
    checks.value = result.checks
    ready.value = result.ready
    if (seesEeg.value) hadEeg = true
  } catch (failure) {
    checks.value = []
    ready.value = false
    error.value = engineError(failure)
  } finally {
    checking.value = false
  }
}

const startRecording = async () => {
  error.value = ''
  phase.value = 'starting'
  lost.value = stuck.value = unheard.value = wasUnheard = false
  grown = { size: -1, at: Date.now() }
  try {
    current.value = await lslApi.startRecording({ session_id: props.sessionId, participant: props.participant, task: props.task })
    phase.value = 'recording'
    lastStop.value = null
    imported.value = null
    importError.value = ''
    startPolling()
    return true
  } catch (failure) {
    error.value = engineError(failure, t('lsl.card.start_failed'))
    phase.value = 'idle'
    return false
  }
}

const waitForLog = async () => {
  for (let attempt = 1; attempt <= LOG_TRIES && props.logBusy; attempt++) await wait(LOG_WAIT_MS)
}

const sendImport = async (session, file) => {
  for (let attempt = 1; ; attempt++) {
    try {
      return await api.post('lsl/import/', { session, file }, { hideToast: true, silentErrors: true, timeout: 0 })
    } catch (failure) {
      if (failure.response?.data?.error_code !== 'FILE_IN_USE' || attempt === IN_USE_TRIES) throw failure
      await wait(IN_USE_WAIT_MS)
    }
  }
}

const sessionOf = (recording) => Number(recording?.session_id) || props.sessionId

const importFile = async (name) => {
  importError.value = ''
  phase.value = 'importing'
  await waitForLog()
  try {
    const response = await sendImport(sessionOf(lastStop.value), name)
    imported.value = response.data.recording
    importInfo.value = { moved_to: response.data.moved_to, move_error: response.data.move_error }
    emit('imported', response.data.recording)
  } catch (failure) {
    importError.value = failureText(failure, t('lsl.card.import_failed'))
  } finally {
    phase.value = 'idle'
  }
}

const stopRecording = async () => {
  isNeededHere = false
  error.value = ''
  phase.value = 'stopping'
  stopPolling()
  try {
    lastStop.value = await lslApi.stopRecording()
    current.value = null
    if (sessionOf(lastStop.value) && lastStop.value.known && lastStop.value.exists !== false && lastStop.value.filename) {
      await importFile(lastStop.value.filename)
      return
    }
  } catch (failure) {
    error.value = engineError(failure, t('lsl.card.stop_failed'))
    await loadStatus()
    if (lost.value) await lslApi.forgetRecording().catch(() => {})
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
  poll = setInterval(loadStatus, POLL_MS)
}
const stopPolling = () => { clearInterval(poll); poll = null }

const refuse = (key) => {
  error.value = t(`lsl.card.${key}`)
  return false
}
const startChecked = async () => {
  const isRecording = await isRecordingAfterChecks()
  if (isRecording) isNeededHere = true
  return isRecording
}
const isRecordingAfterChecks = async () => {
  if (stopping) await stopping
  if (phase.value === 'recording') {
    await loadStatus()
    if (lost.value) {
      await lslApi.forgetRecording().catch(() => {})
      phase.value = 'idle'
    } else if (phase.value === 'recording') return otherSession.value ? refuse('other_session') : !stuck.value
  }
  await runChecks()
  if (!ready.value) return refuse('not_ready')
  if (hadEeg && !eegConfirmed && checks.value.some(check => ['eeg', 'eeg_test_only'].includes(check.key) && check.level === 'warn')) {
    eegConfirmed = true
    return refuse('eeg_gone')
  }
  eegConfirmed = false
  return startRecording()
}
const stopSoon = () => {
  if (phase.value !== 'recording') return stopping
  phase.value = 'stopping'
  stopping = wait(STOP_DELAY_MS).then(stopRecording).finally(() => { stopping = null })
  return stopping
}

watch(() => props.sessionId, () => { if (status.value?.available && phase.value === 'idle') runChecks() })

useUnsaved(() => phase.value !== 'idle', { onlyOnClose: true })

defineExpose({ startChecked, stopSoon, stopRecording, phase, ready, current })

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
.lsl-checks { list-style: none; padding: 0; margin: 0 0 var(--space-3); display: grid; gap: 6px; }
.lsl-checks li { display: flex; gap: var(--space-2); align-items: flex-start; font-size: var(--fs-sm); padding: 6px 10px;
  border-radius: var(--radius);
  border: 1px solid var(--border); }
.lsl-done { margin-bottom: var(--space-3); font-size: var(--fs-sm); color: var(--text-muted); }
.lsl-done summary { cursor: pointer; }
.lsl-done .lsl-checks { margin: var(--space-2) 0 0; }
.lv-icon { display: inline-flex; align-items: center; justify-content: center; width: 18px; height: 18px; border-radius: 50%; flex-shrink: 0;
  font-size: var(--fs-xs); font-weight: var(--fw-bold); color: var(--on-accent); }
.lv-icon :deep(svg) { color: inherit; width: 12px; height: 12px; }
.lv-ok .lv-icon { background: var(--success); }
.lv-warn { background: var(--warning-subtle); border-color: var(--warning-border); color: var(--warning-text); }
.lv-warn .lv-icon { background: var(--warning); }
.lv-error { background: var(--danger-subtle); border-color: var(--danger-border); color: var(--danger-text); }
.lv-error .lv-icon { background: var(--danger); }
.rec-state { display: flex; flex-wrap: wrap; gap: var(--space-3); align-items: center; padding: 8px 10px; border-radius: var(--radius);
  background: var(--danger-subtle); margin-bottom: var(--space-3); font-size: var(--fs-sm); }
.rec-file { flex: 1 1 140px; }
.rec-file, .lsl-checks li { overflow-wrap: anywhere; }
.rec-stop { margin-left: auto; }
.rec-dot { width: 12px; height: 12px; border-radius: 50%; background: var(--danger); animation: blink 1.2s infinite; flex-shrink: 0; }
@keyframes blink { 50% { opacity: 0.3; } }
@media (prefers-reduced-motion: reduce) { .rec-dot { animation: none; } }
.lsl-actions { display: flex; gap: var(--space-2); flex-wrap: wrap; }
.hint { font-size: var(--fs-xs); color: var(--text-muted); margin: var(--space-2) 0 0; }
.note { font-size: var(--fs-sm); padding: 6px 10px; border-radius: var(--radius); margin: var(--space-2) 0; }
.lsl-result { margin-top: var(--space-3); border-top: 1px solid var(--border); padding-top: var(--space-3); }
.stream-list { margin: 0 0 var(--space-2); padding-left: 18px; font-size: var(--fs-sm); }
.text-muted { color: var(--text-muted); }
</style>
