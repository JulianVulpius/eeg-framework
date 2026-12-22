<template>
  <div class="pulse-row" data-testid="pulse-row">
    <p class="hint" data-testid="pulse-live">
      <template v-if="recorder.isRecording.value">
        <span class="rec-dot" aria-hidden="true"></span>
        {{ $t('plan.pulse.recording', { time: formatElapsed(recording.elapsed), count: recording.saved + recording.pending }) }}
      </template>
      <template v-else-if="isLive"><AppIcon name="check" tone="ok" :size="14" /> {{ $t('plan.pulse.live', { value: liveText }) }}</template>
      <template v-else>{{ $t('plan.pulse.waiting') }}
        <router-link v-if="offersPage" to="/sessions/heartrate">{{ $t('nav.heartrate_live') }}</router-link>
      </template>
    </p>
    <label v-if="kinds.length > 1" class="kind-row">
      {{ $t('plan.pulse.signal') }}
      <select v-model="kind" class="form-control" :disabled="recorder.isRecording.value" data-testid="pulse-kind">
        <option v-for="k in kinds" :key="k" :value="k">{{ kindName(k) }}</option>
      </select>
    </label>
    <p v-if="!sessionId" class="hint warn-text">{{ $t('plan.pulse.needs_session') }}</p>
    <p v-if="recorder.isRecording.value && !isLive" class="note note-warning">{{ $t('views.biosignal.no_live_data') }}</p>
    <p v-if="recording.sendError" class="note note-warning">{{ $t('views.biosignal.send_error') }}</p>
    <p v-if="error" class="note note-danger">{{ error }}</p>
    <p v-if="saved !== null" class="note note-success" role="status" data-testid="pulse-saved">{{ $t('views.biosignal.stopped', { count: saved }) }}</p>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import api from '@/services/api'
import { HEARTRATE_URL } from '@/services/engineApi'
import { useSignalRecorder } from '@/composables/useSignalRecorder'
import { formatElapsed, formatSample, PULSE_KIND, sampleKind, sampleValue } from '@/utils/biosignal'
import { modalityName } from '@/utils/modalities'

const LIVE_MS = 10000
const TAIL_MS = 2000

const props = defineProps({
  sessionId: { type: Number, default: null },
  playlist: { type: String, default: '' },
  offersPage: { type: Boolean, default: false }
})
const isLive = defineModel('live', { type: Boolean, default: false })
const { t } = useI18n()

const recorder = useSignalRecorder('presentation-pulse')
const { recording } = recorder
const signals = reactive({})
const kind = ref(PULSE_KIND)
const modalities = ref([])
const error = ref('')
const saved = ref(null)
let ws = null
let closed = false
let reconnect = null
let liveTimeout = null

const kinds = computed(() => Object.keys(signals))
const modalityOf = (k) => modalities.value.find(m => String(m.identifier || '').toUpperCase() === k) || null
const kindName = (k) => modalityName(modalityOf(k)?.name, t) || k
const kindUnit = (k) => (k === PULSE_KIND ? 'BPM' : modalityOf(k)?.unit || '')
const liveText = computed(() => `${formatSample(signals[kind.value], kind.value)} ${kindUnit(kind.value)}`.trim())

const onValue = (payload) => {
  const value = sampleValue(payload)
  if (value === null) return
  const k = sampleKind(payload)
  if (!kinds.value.length && !recorder.isRecording.value) kind.value = k
  signals[k] = value
  if (k !== kind.value) return
  isLive.value = true
  clearTimeout(liveTimeout)
  liveTimeout = setTimeout(() => { isLive.value = false }, LIVE_MS)
  recorder.add(payload, value)
}

const connect = () => {
  ws = new WebSocket(HEARTRATE_URL)
  ws.onmessage = (event) => {
    try { onValue(JSON.parse(event.data)) } catch {}
  }
  ws.onclose = () => {
    if (!closed) reconnect = setTimeout(connect, 2000)
  }
}

const loadModalities = async () => {
  try { modalities.value = (await api.get('modalities/')).data } catch {}
}

const start = async () => {
  error.value = ''
  saved.value = null
  if (!modalities.value.length) await loadModalities()
  const modality = modalityOf(kind.value)
  if (!modality) {
    error.value = t('views.heartrate.unknown_kind', { kind: kind.value })
    return false
  }
  try {
    await recorder.start({
      session: props.sessionId, modality: modality.id, device_instance: null, source: 'Smartwatch (live)',
      notes: t('plan.pulse.note', { playlist: props.playlist })
    })
    return true
  } catch {
    error.value = t('views.biosignal.start_error')
    return false
  }
}

const stop = async () => {
  if (closed || !recorder.isRecording.value) return
  await new Promise(resolve => setTimeout(resolve, TAIL_MS))
  if (!recorder.isRecording.value) return
  try {
    const result = await recorder.stop()
    if (result.stopped) saved.value = result.saved
    else setTimeout(stop, 5000)
  } catch {
    error.value = t('plan.pulse.stop_failed')
    setTimeout(stop, 5000)
  }
}

defineExpose({ start, stop, isRecording: recorder.isRecording })

onMounted(() => { connect(); loadModalities() })
onUnmounted(() => {
  closed = true
  clearTimeout(reconnect)
  clearTimeout(liveTimeout)
  isLive.value = false
  if (ws) { ws.onclose = null; ws.close() }
})
</script>

<style scoped>
.hint { margin: 0; }
.warn-text { color: var(--warning-text); margin-top: var(--space-1); }
.kind-row { display: flex; align-items: center; gap: var(--space-2); margin-top: var(--space-2); font-size: var(--fs-sm); }
.kind-row select { width: auto; }
.rec-dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; background: var(--danger); margin-right: 4px; }
.note { font-size: var(--fs-sm); padding: 6px 10px; border-radius: var(--radius); margin: var(--space-2) 0 0; }
</style>
