<template>
  <div class="pulse-row" data-testid="pulse-row">
    <p class="hint" data-testid="pulse-live">
      <template v-if="recorder.isRecording.value">
        <span class="rec-dot" aria-hidden="true"></span>
        {{ $t('plan.pulse.recording', { time: formatElapsed(recording.elapsed), count: recording.saved + recording.pending }) }}
      </template>
      <template v-else-if="isLive"><AppIcon name="check" tone="ok" :size="14" /> {{ $t('plan.pulse.live', { value: liveText }) }}</template>
      <template v-else>{{ $t('plan.pulse.waiting') }}
        <router-link v-if="offersPage" to="/sessions/devices">{{ $t('nav.devices') }}</router-link>
      </template>
    </p>
    <label v-if="kinds.length > 1" class="kind-row">
      {{ $t('plan.pulse.signal') }}
      <select v-model="kind" class="form-control" :disabled="recorder.isRecording.value" data-testid="pulse-kind">
        <option v-for="entry in kinds" :key="entry" :value="entry">{{ kindName(entry) }}</option>
      </select>
    </label>
    <p v-if="!sessionId" class="hint warn-text">{{ $t('plan.pulse.needs_session') }}</p>
    <p v-if="isMixed(kind)" class="note note-warning" role="alert">{{ $t('signals.mixed', { name: kindName(kind) }) }}</p>
    <p v-if="recorder.isRecording.value && !isLive" class="note note-warning">{{ $t('views.biosignal.no_live_data') }}</p>
    <p v-if="recording.sendError" class="note note-warning">{{ $t('views.biosignal.send_error') }}</p>
    <p v-if="error" class="note note-danger">{{ error }}</p>
    <p v-if="saved === 0" class="note note-warning" role="status" data-testid="pulse-saved">{{ $t('views.biosignal.nothing_saved') }}</p>
    <p v-else-if="saved !== null" class="note note-success" role="status" data-testid="pulse-saved">
      {{ $t('views.biosignal.stopped', saved) }}
    </p>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useAuth } from '@/composables/useAuth'
import { useLiveSignals } from '@/composables/signals/useLiveSignals'
import { useSignalKinds } from '@/composables/signals/useSignalKinds'
import { useSignalRecorder } from '@/composables/signals/useSignalRecorder'
import { formatElapsed, formatSample, PULSE_KIND } from '@/utils/signals/biosignal'
import { wait } from '@/utils/values'

const TAIL_MS = 2000
const MAX_WAIT_MS = 10000

const props = defineProps({
  sessionId: { type: Number, default: null },
  playlist: { type: String, default: '' },
  offersPage: { type: Boolean, default: false }
})
const isLive = defineModel('live', { type: Boolean, default: false })
const { t } = useI18n()

const recorder = useSignalRecorder('presentation-pulse')
const { recording } = recorder
const kind = ref(PULSE_KIND)
const error = ref('')
const saved = ref(null)
let closed = false
let stopping = null

const auth = useAuth()
const { modalities, loadModalities, modalityOf, kindName, kindUnit } = useSignalKinds()
const { values, kinds, isLive: kindLive, isMixed } = useLiveSignals({
  withStreams: !auth.isHidden('/sessions/lsl') && auth.can('biosignals', 'view'),
  onValue: (payload, value, k) => {
    if (kinds.value.length === 1 && !recorder.isRecording.value) kind.value = k
    if (k === kind.value) recorder.add(payload, value)
  }
})
const liveText = computed(() => `${formatSample(values[kind.value], kind.value)} ${kindUnit(kind.value)}`.trim())
watch(() => kindLive(kind.value), (now) => { isLive.value = now }, { immediate: true })

const start = async () => {
  if (stopping) await Promise.race([stopping, wait(MAX_WAIT_MS)])
  if (stopping) {
    error.value = t('plan.pulse.still_saving')
    return false
  }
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

const finish = async () => {
  recorder.flush()
  await wait(TAIL_MS)
  while (!closed && recorder.isRecording.value) {
    try {
      const result = await recorder.stop()
      if (result.stopped) {
        saved.value = result.saved
        error.value = result.refused ? t('views.biosignal.refused', result.refused) : ''
        return
      }
    } catch {
      error.value = t('plan.pulse.stop_failed')
    }
    await wait(5000)
  }
}
const stop = () => {
  if (!closed && recorder.isRecording.value && !stopping) stopping = finish().finally(() => { stopping = null })
  return stopping
}

defineExpose({ start, stop, isRecording: recorder.isRecording })

onMounted(loadModalities)
onUnmounted(() => {
  closed = true
  isLive.value = false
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
