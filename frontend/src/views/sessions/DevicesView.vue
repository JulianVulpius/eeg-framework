<template>
  <div class="desk devices-page">
    <div class="desk-main">
      <header class="desk-head" data-tour="devices-head">
        <h1>{{ $t('nav.devices') }}</h1>
        <div class="desk-pick">
          <BaseSearchSelect v-model="sessionId" input-id="devices-session" :options="sessionOptions" :disabled="running || busy"
                            :label="$t('views.session_control.linked_session')"
                            :nullLabel="$t('signals.no_session')" :placeholder="$t('signals.choose_session')" typing-clears />
        </div>
      </header>

      <p v-if="engineDown" class="note note-danger m-0" role="alert">{{ $t('lsl.card.engine_unreachable') }}</p>
      <p v-else-if="status && !engineControl" class="note note-info m-0" role="status">{{ $t('lsl.status.view_only') }}</p>

      <section class="desk-stage on-stage" :aria-label="$t('signals.live')" data-tour="devices-stage" data-testid="device-stage">
        <PulseStage v-if="chosen?.kind" :kind="chosen.kind" :name="chosen.name" :unit="kindUnit(chosen.kind)" :value="values[chosen.kind]"
                    :points="history[chosen.kind]" :now="now" :live="isLive(chosen.kind)" />
        <LiveSignalChart v-else-if="chosen" :key="chosen.id" fill :stream="chosen.stream" :buffer="buffers[chosen.stream.key]"
                         :tick="ticks[chosen.stream.key] || 0" :quality="qualities[chosen.stream.key] || null" />
        <div v-else class="stage-empty" data-testid="devices-empty">
          <AppIcon name="pulse" :size="44" />
          <h2>{{ $t('signals.empty_title') }}</h2>
          <p v-if="!isCutOff">{{ $t('signals.empty_text') }}</p>
          <button v-if="lslOffered && !isCutOff" type="button" class="stage-btn" @click="dock?.show('devices')">
            <AppIcon name="plug" /> {{ $t('signals.connect_device') }}
          </button>
        </div>
      </section>
      <p v-if="mixedKind" class="note note-warning m-0" role="alert" data-testid="hr-mixed">{{ $t('signals.mixed', { name: kindName(mixedKind) }) }}</p>
      <p v-if="unknownKind" class="note note-info m-0" data-testid="hr-unknown-kind">
        {{ $t('views.heartrate.unknown_kind', { kind: chosen.kind }) }}
        <router-link v-if="auth.offers('/masterdata/modalities')" to="/masterdata/modalities">{{ $t('nav.modalities') }}</router-link>
      </p>

      <div v-if="signals.length" class="tiles" role="group" :aria-label="$t('views.heartrate.signals')" data-tour="devices-tiles"
           data-testid="hr-signals">
        <SignalTile v-for="signal in signals" :key="signal.id" :name="signal.name" :text="signal.text" :path="signal.path" :warm="!!signal.kind"
                    :active="signal.id === chosen?.id"
                    :data-kind="signal.kind || signal.stream.key" @click="chosenId = signal.id" />
        <button v-if="lslOffered" type="button" class="tile-add" @click="dock?.show('devices')">
          <AppIcon name="plus" /> {{ $t('signals.device') }}
        </button>
      </div>

      <footer class="desk-bar" data-tour="devices-bar">
        <button v-if="running" type="button" class="btn btn-danger" :disabled="busy" data-testid="record-stop" @click="stop">
          <AppIcon name="stop" filled :size="18" /> {{ $t('signals.stop') }}
        </button>
        <button v-else type="button" class="btn btn-primary" :disabled="!canStart || busy" data-testid="record-start" @click="start">
          <AppIcon name="dot" filled :size="18" /> {{ $t('signals.start') }}
        </button>
        <span class="desk-time" data-testid="record-time">{{ formatElapsed(elapsed) }}</span>
        <span class="desk-say" data-testid="record-say">{{ sentence }}</span>
        <span v-if="barState" class="desk-state" :class="`is-${barState.tone}`" role="status" data-testid="record-state">
          <AppIcon :name="barState.icon" /> {{ barState.text }}
        </span>
      </footer>
    </div>

    <PanelDock ref="dock" name="devices" :panels="panels" :defaults="['record']">
      <template #record>
        <div class="record-panel" data-testid="record-panel">
          <div v-if="mayRecordPulse" class="record-row">
            <label class="record-head">
              <input v-model="wantsPulse" type="checkbox" :disabled="running || busy" data-testid="record-pulse"
                     @change="saveFlag(FLAGS.pulse, wantsPulse)" />
              <span><strong>{{ $t('signals.pulse_into_session') }}</strong><small>{{ $t('signals.pulse_into_session_text') }}</small></span>
            </label>
            <div v-if="wantsPulse" class="record-body">
              <label v-if="kinds.length > 1" class="kind-row">{{ $t('plan.pulse.signal') }}
                <select v-model="recordKind" class="form-control" :disabled="running" data-testid="record-kind">
                  <option v-for="kind in kinds" :key="kind" :value="kind">{{ kindName(kind) }}</option>
                </select>
              </label>
              <p v-if="recording.sendError" class="note note-warning">{{ $t('views.biosignal.send_error') }}</p>
              <p v-if="recording.dropped" class="note note-danger">{{ $t('views.biosignal.dropped', { count: recording.dropped }) }}</p>
              <details class="more">
                <summary>{{ $t('signals.more') }}</summary>
                <div class="form-group">
                  <label for="hr-device">{{ $t('views.biosignal.device_setup') }}</label>
                  <select id="hr-device" v-model="form.device_instance" class="form-control" :disabled="running || !sessionId">
                    <option :value="null">{{ $t('views.biosignal.no_device') }}</option>
                    <option v-for="device in deviceSetups" :key="device.id" :value="device.id">{{ device.device_name || `#${device.id}` }}</option>
                  </select>
                </div>
                <div class="form-group">
                  <label for="hr-source">{{ $t('views.biosignal.source') }}</label>
                  <input id="hr-source" v-model="form.source" type="text" maxlength="100" class="form-control" :disabled="running" />
                </div>
                <div class="form-group">
                  <label for="hr-notes">{{ $t('views.biosignal.notes') }}</label>
                  <textarea id="hr-notes" v-model="form.notes" rows="2" class="form-control" :disabled="running"></textarea>
                </div>
              </details>
            </div>
          </div>
          <div v-if="lslOffered" class="record-row">
            <label class="record-head">
              <input v-model="wantsFile" type="checkbox" :disabled="running || busy" data-testid="record-lsl"
                     @change="saveFlag(FLAGS.lsl, wantsFile)" />
              <span><strong>{{ $t('plan.lsl.title') }}</strong><small>{{ $t('plan.lsl.desc') }}</small></span>
            </label>
            <LslRecordingCard v-if="wantsFile" ref="lslCard" class="record-body" :session-id="sessionId" :participant="subject"
                              @imported="recordingsKey++" />
          </div>
          <p v-if="error" class="note note-danger" role="alert">{{ error }}</p>
          <p v-if="auth.offers('/sessions/control')" class="hint">
            {{ $t('signals.with_stimuli') }}
            <router-link :to="{ path: '/sessions/control', query: sessionId ? { sessionId } : {} }">{{ $t('nav.unicorn_sync') }}</router-link>
          </p>
        </div>
      </template>

      <template #devices>
        <DevicePanel :status="status" :sources="sources" :load-errors="loadErrors" :streams="streams" :loading="loadingStreams" @changed="refreshAll"
                     @refresh="loadStreams" @watch="chosenId = `stream:${$event}`" />
        <details class="more" data-testid="hr-dev" @toggle="showRaw = $event.target.open">
          <summary>{{ $t('views.heartrate.dev_log_title') }}</summary>
          <p v-if="!raw.length" class="hint">{{ $t('views.heartrate.dev_log_empty') }}</p>
          <code v-for="(entry, index) in raw" :key="index" class="raw">{{ entry }}</code>
          <label v-if="isDev" class="kind-row"><input v-model="demoSignal" type="checkbox" /> {{ $t('views.biosignal.demo_signal') }}</label>
        </details>
      </template>

      <template #quality><SignalQuality :entries="qualityEntries" /></template>

      <template #files>
        <h3>{{ $t('views.biosignal.previous') }}</h3>
        <SessionRecordings :key="`${recordingsKey}-${importsKey}`" :session-id="sessionId" :active-id="recording.streamId" />
        <template v-if="lslOffered">
          <h3 class="files-title">{{ $t('lsl.incoming.title') }}</h3>
          <LslIncomingPanel :key="recordingsKey" :session-id="sessionId" :sessions="sessions"
                            :recording-file="status?.recording?.current?.filename" @imported="importsKey++" />
        </template>
      </template>

      <template #settings>
        <LslSettingsPanel v-if="status" :status="status" @changed="onSettings" />
        <p v-else class="hint">{{ $t('lsl.card.needs_engine') }}</p>
      </template>
    </PanelDock>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { onBeforeRouteLeave, useRoute } from 'vue-router'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import PanelDock from '@/components/ui/PanelDock.vue'
import DevicePanel from '@/components/domain/signals/DevicePanel.vue'
import LiveSignalChart from '@/components/domain/signals/LiveSignalChart.vue'
import LslIncomingPanel from '@/components/domain/signals/LslIncomingPanel.vue'
import LslRecordingCard from '@/components/domain/signals/LslRecordingCard.vue'
import LslSettingsPanel from '@/components/domain/signals/LslSettingsPanel.vue'
import PulseStage from '@/components/domain/signals/PulseStage.vue'
import SessionRecordings from '@/components/domain/signals/SessionRecordings.vue'
import SignalQuality from '@/components/domain/signals/SignalQuality.vue'
import SignalTile from '@/components/domain/signals/SignalTile.vue'
import api, { reportApiError } from '@/services/api'
import { engineError, lslApi } from '@/services/engineApi'
import { useAuth } from '@/composables/useAuth'
import { useFormatters } from '@/composables/useFormatters'
import { useLiveSignals } from '@/composables/signals/useLiveSignals'
import { useSignalKinds } from '@/composables/signals/useSignalKinds'
import { useSignalRecorder } from '@/composables/signals/useSignalRecorder'
import { formatElapsed, formatSample, PULSE_KIND } from '@/utils/signals/biosignal'
import { loadFlag, saveFlag } from '@/utils/signals/lsl'
import { sessionLabel } from '@/utils/files/recordingMatch'
import { pulseLine, sparkline } from '@/utils/signals/pulse'

const STATUS_EVERY_MS = 5000
const SOURCES_EVERY_MS = 2000
const RAW_LINES = 10
const FLAGS = { pulse: 'eeg.devices.pulse', lsl: 'eeg.devices.lsl' }

const { t, locale } = useI18n()
const auth = useAuth()
const route = useRoute()
const { formatDate } = useFormatters()
const isDev = import.meta.env.DEV

const pulseOffered = !auth.isHidden('/sessions/heartrate')
const mayRecordPulse = pulseOffered && (auth.can('biosignals', 'edit') || auth.canSomewhere('sessions', 'edit'))
const lslOffered = !auth.isHidden('/sessions/lsl') && auth.can('biosignals', 'view')

const dock = ref(null)
const sessions = ref([])
const sessionId = ref(route.query.sessionId ? Number(route.query.sessionId) : null)
const deviceSetups = ref([])
const form = reactive({ device_instance: null, source: 'Smartwatch (live)', notes: '' })
const sessionOptions = computed(() => sessions.value.map(session => ({
  id: session.id,
  name: sessionLabel(session, formatDate)
})))
const subject = computed(() => sessions.value.find(session => session.id === sessionId.value)?.subject_identifier || '')

const recorder = useSignalRecorder()
const { recording, isRecording } = recorder
const recordKind = ref(PULSE_KIND)
const raw = ref([])
const showRaw = ref(false)

const { modalities, loadModalities, modalityOf, kindName, kindUnit } = useSignalKinds()
const { values, kinds, history, isLive, isMixed, otherStreams, buffers, ticks, qualities, now, take } = useLiveSignals({
  withValues: pulseOffered,
  withStreams: lslOffered,
  onValue: (payload, value, kind) => {
    if (kinds.value.length === 1 && !isRecording.value) recordKind.value = kind
    if (kind === recordKind.value) recorder.add(payload, value)
    if (showRaw.value) raw.value = [JSON.stringify(payload), ...raw.value].slice(0, RAW_LINES)
  }
})

const mixedKind = computed(() => kinds.value.find(isMixed))
const tilePath = (kind) => pulseLine(history[kind], { now: now.value, isPulse: kind === PULSE_KIND })
const signals = computed(() => [
  ...kinds.value.map(kind => ({
    id: `value:${kind}`, kind, name: kindName(kind), path: tilePath(kind),
    text: isLive(kind) ? `${formatSample(values[kind], kind)} ${kindUnit(kind)}`.trim() : t('signals.silent')
  })),
  ...otherStreams.value.map(stream => ({
    id: `stream:${stream.key}`, stream, name: stream.name, path: now.value ? sparkline(buffers[stream.key]) : '',
    text: t('signals.channels', stream.channels.length)
  }))
])
const chosenId = ref(route.query.signal === 'pulse' ? `value:${PULSE_KIND}` : null)
const chosen = computed(() => signals.value.find(signal => signal.id === chosenId.value) || signals.value[0] || null)
const unknownKind = computed(() => Boolean(chosen.value?.kind && modalities.value.length && !modalityOf(chosen.value.kind)))
const qualityEntries = computed(() => otherStreams.value.filter(stream => qualities[stream.key]?.channels?.length)
  .map(stream => ({ key: stream.key, name: stream.name, quality: qualities[stream.key] })))
const qualityDot = computed(() => {
  const states = qualityEntries.value.flatMap(entry => entry.quality.channels.map(channel => channel.status))
  if (states.includes('bad')) return 'error'
  return states.includes('check') ? 'warn' : 'ok'
})

const panels = computed(() => [
  { id: 'record', icon: 'record', label: t('desk.record'), keep: true },
  ...(lslOffered
    ? [
        {
          id: 'devices',
          icon: 'plug',
          label: t('desk.devices'),
          dot: sources.value.some((source) => source.running && source.status?.state === 'error') ? 'error' : ''
        }
      ]
    : []),
  ...(qualityEntries.value.length ? [{ id: 'quality', icon: 'waves', label: t('desk.quality'), dot: qualityDot.value }] : []),
  { id: 'files', icon: 'folder', label: t('desk.files') },
  ...(lslOffered ? [{ id: 'settings', icon: 'sliders', label: t('desk.settings'), dot: status.value?.restart_needed ? 'warn' : '' }] : [])
])

const status = ref(null)
const engineDown = ref('')
const streams = ref([])
const loadingStreams = ref(false)
const sources = ref([])
const loadErrors = ref({})
const engineControl = computed(() => status.value?.control !== false)
let statusTimer = null
let sourcesTimer = null

const loadStatus = async () => {
  try {
    status.value = await lslApi.status()
    engineDown.value = ''
  } catch (problem) {
    engineDown.value = engineError(problem)
  }
}
const loadStreams = async () => {
  if (!status.value?.available) return
  loadingStreams.value = true
  try {
    streams.value = (await lslApi.streams(1)).streams
  } catch (problem) {
    engineDown.value = engineError(problem)
  } finally {
    loadingStreams.value = false
  }
}
const loadSources = async () => {
  try {
    const response = await lslApi.sources()
    sources.value = response.sources
    loadErrors.value = response.load_errors || {}
  } catch {}
}
const refreshAll = async () => {
  await loadSources()
  loadStreams()
}
watch(locale, loadSources)
const onSettings = (answer) => {
  if (answer) status.value = { ...status.value, ...answer }
  loadStatus()
}

const wantsPulse = ref(mayRecordPulse && loadFlag(FLAGS.pulse, true))
const wantsFile = ref(lslOffered && loadFlag(FLAGS.lsl, false))
const lslCard = ref(null)
const busy = ref(false)
const error = ref('')
const saved = ref(null)
const startedAt = ref(0)
const recordingsKey = ref(0)
const importsKey = ref(0)

const lslPhase = computed(() => (wantsFile.value && lslCard.value ? lslCard.value.phase : 'idle'))
const running = computed(() => isRecording.value || lslPhase.value === 'recording')
const leftOut = computed(() => {
  const isPulseWithoutSignal = wantsPulse.value && !wantsFile.value && !isLive(recordKind.value)
  return (isPulseWithoutSignal && otherStreams.value[0]?.name) || ''
})
const isDecided = computed(() => sessionId.value !== undefined)
const isCutOff = computed(() => Boolean(engineDown.value) && !signals.value.length)
const canStart = computed(
  () =>
    !isCutOff.value &&
    isDecided.value &&
    !leftOut.value &&
    (wantsPulse.value || wantsFile.value) &&
    lslPhase.value === 'idle' &&
    (!wantsPulse.value || (!!sessionId.value && !!modalityOf(recordKind.value)))
)
const elapsed = computed(() => {
  if (!running.value) return 0
  if (startedAt.value) return Math.max(0, (now.value - startedAt.value) / 1000)
  return lslCard.value?.current?.elapsed_s || 0
})
watch(() => status.value?.recording?.recording, (on) => { if (on && lslOffered) wantsFile.value = true })

const startPulse = async () => {
  try {
    await recorder.start({ session: sessionId.value, modality: modalityOf(recordKind.value).id, ...form })
    return true
  } catch (problem) {
    error.value = problem.response?.data?.device_instance?.[0] || t('views.biosignal.start_error')
    return false
  }
}
const start = async () => {
  busy.value = true
  error.value = ''
  saved.value = null
  try {
    if (wantsFile.value && !(await lslCard.value.startChecked())) {
      error.value = t('signals.file_not_started')
      return
    }
    if (wantsPulse.value && !(await startPulse())) {
      if (wantsFile.value) lslCard.value.stopRecording()
      return
    }
    startedAt.value = Date.now()
  } finally {
    busy.value = false
  }
}

const stop = async () => {
  busy.value = true
  error.value = ''
  try {
    const file = lslPhase.value === 'recording' ? lslCard.value.stopRecording() : null
    if (isRecording.value) {
      const result = await recorder.stop()
      if (result.stopped) saved.value = result.saved
      else error.value = t('views.biosignal.send_error')
      if (result.refused) error.value = t('views.biosignal.refused', result.refused)
    }
    await file
    if (!isRecording.value) startedAt.value = 0
  } catch (problem) {
    reportApiError(problem)
  } finally {
    busy.value = false
  }
}

const sentence = computed(() => {
  if (isRecording.value)
    return t('plan.pulse.recording', { time: formatElapsed(elapsed.value), count: recording.saved + recording.pending })
  if (running.value) return t('lsl.state.recording', { file: lslCard.value?.current?.filename || '' })
  if (lslPhase.value === 'stopping') return t('lsl.card.stopping')
  if (lslPhase.value === 'importing') return t('lsl.card.importing')
  if (saved.value === 0) return t('views.biosignal.nothing_saved')
  if (saved.value !== null) return t('views.biosignal.stopped', saved.value)
  if (leftOut.value) return t('signals.say_left_out')
  if (!wantsPulse.value && !wantsFile.value) return t('signals.say_nothing')
  if (wantsPulse.value && !sessionId.value) return t('signals.say_session')
  if (!isDecided.value) return t('signals.say_undecided')
  const what = [wantsPulse.value && t('signals.say_pulse', { subject: subject.value }), wantsFile.value && t('signals.say_file')].filter(Boolean)
  return what.join(' ')
})
const barState = computed(() => {
  if (error.value) return { tone: 'error', icon: 'alert', text: t('signals.state_error') }
  if (isRecording.value && !isLive(recordKind.value))
    return { tone: 'error', icon: 'alert', text: t('views.biosignal.no_live_data') }
  if (running.value) return { tone: 'ok', icon: 'check', text: t('signals.state_running') }
  if (saved.value === 0) return { tone: 'warn', icon: 'alert', text: t('signals.state_empty') }
  if (saved.value !== null) return { tone: 'ok', icon: 'check', text: t('views.session_control.state_saved') }
  if (leftOut.value) return { tone: 'warn', icon: 'alert', text: t('signals.state_left_out', { name: leftOut.value }) }
  if (wantsFile.value && lslCard.value && !lslCard.value.ready) return { tone: 'warn', icon: 'alert', text: t('signals.state_check_recorder') }
  if (!canStart.value) return null
  if (wantsPulse.value && !isLive(recordKind.value)) return { tone: 'idle', icon: 'hourglass', text: t('signals.state_waiting') }
  return { tone: 'ok', icon: 'check', text: t('signals.state_ready') }
})

watch(sessionId, async (id) => {
  form.device_instance = null
  deviceSetups.value = []
  if (!id) return
  try {
    const { data } = await api.get('device-instances/', { params: { session: id } })
    if (id === sessionId.value) deviceSetups.value = data
  } catch (problem) { reportApiError(problem) }
}, { immediate: true })

const demoSignal = ref(false)
let demoTimer = null
watch(demoSignal, (on) => {
  clearInterval(demoTimer)
  if (!on) return
  let phase = 0
  demoTimer = setInterval(() => {
    phase += 0.15
    take({ bpm: Math.round(72 + 8 * Math.sin(phase) + Math.random() * 3), timestamp: Date.now(), demo: true })
  }, 1000)
})

onBeforeRouteLeave(() => !isRecording.value || window.confirm(t('views.biosignal.leave_confirm')))

onMounted(async () => {
  loadModalities()
  api.get('sessions/').then((response) => {
    sessions.value = [...response.data].sort((a, b) => String(b.start_datetime).localeCompare(String(a.start_datetime)))
  }).catch(reportApiError)
  if (!lslOffered) return
  statusTimer = setInterval(loadStatus, STATUS_EVERY_MS)
  sourcesTimer = setInterval(() => { if (sources.value.some(source => source.running)) loadSources() }, SOURCES_EVERY_MS)
  await loadStatus()
  if (!engineDown.value) refreshAll()
})
onBeforeUnmount(() => {
  clearInterval(statusTimer)
  clearInterval(sourcesTimer)
  clearInterval(demoTimer)
})
</script>

<style scoped>
.stage-empty { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: var(--space-2);
  padding: var(--space-5); text-align: center; color: var(--stage-muted); }
.stage-empty h2 { margin: var(--space-2) 0 0; color: var(--stage-text); font-size: var(--fs-xl); }
.stage-empty p { margin: 0 0 var(--space-3); max-width: 52ch; }
.tiles { display: flex; flex-wrap: wrap; gap: 10px; padding: 3px; flex-shrink: 0; }
.tile-add {
  flex: 0 0 120px; height: 82px; display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  border: 2px dashed var(--border-strong);
  border-radius: var(--radius-lg);
  background: transparent; color: var(--text-2); font-family: inherit; font-weight: var(--fw-semibold); cursor: pointer;
}
.tile-add:hover { background: var(--surface); }
.record-row { padding: var(--space-3) 0; border-top: 1px solid var(--border); }
.record-row:first-child { border-top: none; padding-top: var(--space-1); }
.record-head { display: flex; align-items: flex-start; gap: 10px; margin: 0; font-weight: normal; cursor: pointer; }
.record-head input { margin-top: 3px; }
.record-head small { display: block; color: var(--text-2); font-size: var(--fs-sm); }
.record-body { margin: var(--space-2) 0 0 26px; }
.kind-row { display: flex; align-items: center; gap: var(--space-2); font-size: var(--fs-sm); }
.kind-row select { width: auto; }
.more { margin-top: var(--space-3); }
.more > summary { cursor: pointer; font-size: var(--fs-sm); color: var(--text-2); }
.more > summary + * { margin-top: var(--space-2); }
.raw { display: block; font-size: var(--fs-xs); word-break: break-all; }
.files-title { margin-top: var(--space-4) !important; padding-top: var(--space-4); border-top: 1px solid var(--border); }
</style>
