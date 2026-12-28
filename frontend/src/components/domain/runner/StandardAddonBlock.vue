<template>
  <div class="addon-block">
    <div class="addon-toolbar">
      <strong class="addon-title">{{ title }}</strong>
      <span v-if="usesTriggers" class="badge" :class="engineConnected ? 'badge-success' : 'badge-warning'"
            :title="$t('addons.runner.engine_hint')">
        {{ engineConnected ? $t('addons.runner.engine_on') : $t('addons.runner.engine_off') }}
      </span>
      <span v-if="state === 'completed'" class="badge badge-success"><AppIcon name="check" /> {{ $t('addons.runner.completed') }}</span>
      <span class="toolbar-spacer"></span>
      <template v-if="showFrame">
        <button type="button" class="btn-secondary btn-sm" @click="frame?.requestFullscreen()">
          <AppIcon name="expand" /> {{ $t('addons.runner.fullscreen') }}
        </button>
        <button type="button" class="btn-secondary btn-sm" @click="restart"><AppIcon name="refresh" /> {{ $t('addons.runner.restart') }}</button>
      </template>
    </div>

    <p v-if="loadingMedia" class="hint">{{ $t('addons.runner.loading_media') }}</p>
    <div v-else-if="state === 'completed' && !showFrame" class="addon-done">
      <p class="note note-success"><AppIcon name="check" /> {{ $t('addons.runner.done_at', { time: completedAt || '-' }) }}</p>
      <button type="button" class="btn-secondary" @click="runAgain">{{ $t('addons.runner.run_again') }}</button>
    </div>

    <AddonFrame
      v-if="showFrame"
      ref="frame"
      :code="parameters.html || ''"
      :settings="parameters.settings || {}"
      :media="loadedMedia"
      :height="manifest.height || 480"
      :title="title"
      :language="locale"
      :session="turn"
      @save="onSave"
      @complete="onComplete"
      @trigger="onTrigger"
      @next="emit('next')"
      @error="onFrameError"
      @stalled="onStalled"
      @recovered="stalled = false"
    />

    <p v-if="showFrame && stalled" class="note note-warning stalled-note" role="alert">
      <span>{{ $t('addons.runner.stalled') }}</span>
      <button type="button" class="btn-secondary btn-sm" @click="restart"><AppIcon name="refresh" /> {{ $t('addons.runner.restart') }}</button>
    </p>

    <p v-if="skippedMedia.length" class="note note-warning">{{ $t('addons.runner.media_skipped', { names: skippedMedia.join(', ') }) }}</p>
    <p v-if="blockedMessage" class="note note-warning" role="alert">{{ blockedMessage }}</p>
    <p v-if="saveError" class="note note-danger" role="alert">{{ saveError }}</p>
    <p v-if="frameError" class="note note-danger">{{ frameError }}</p>
    <p v-if="logError" class="note note-warning">{{ $t('addons.runner.log_failed') }}</p>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import api, { apiErrorMessage } from '@/services/api'
import { connectEngineWS, disconnectEngineWS, engineConnection, nowEpochMs, sendWSTrigger } from '@/services/engineApi'
import AddonFrame from '@/components/domain/addons/AddonFrame.vue'
import { useAddonMedia } from '@/composables/useAddonMedia'
import { COMPLETED_KEY, DURATION_KEY, localTimestamp, outputPayload } from '@/utils/addons/addons'
import { toTriggerEventPayload, triggerStatus } from '@/utils/sessions/presentation'
import { holdWindow } from '@/composables/useUnsaved'
import { isConnectionLost, isRefused } from '@/utils/apiErrors'
import { plainName } from '@/utils/names'
import { holdAwake, releaseAwake } from '@/composables/useIdleLogout'

const props = defineProps({
  parameters: { type: Object, required: true },
  form: { type: Object, default: null },
  componentId: { type: [Number, String], required: true },
  repeat: { type: Number, default: 0 },
  componentName: { type: String, default: '' },
  sessionId: { type: [Number, String], required: true },
  turn: { type: Number, default: 0 },
  media: { type: Array, default: () => [] },
  active: { type: Boolean, default: false },
  selfMode: { type: Boolean, default: false }
})
const emit = defineEmits(['next'])

const { t, locale } = useI18n()
const { loadAddonMedia } = useAddonMedia()
const QUIET = { hideToast: true, silentErrors: true }
const SAVE_DELAY_MS = 800
const RETRY_MS = 5000

const manifest = computed(() => props.parameters.manifest || {})
const title = computed(() => plainName(props.componentName || manifest.value.name))
const outputsMap = computed(() => props.parameters.outputs_map || {})
const groupId = computed(() => props.form?.group_id || props.parameters.metadata_group_id)
const requireComplete = computed(() => props.parameters.require_complete !== false)
const usesTriggers = computed(() => !props.selfMode && (manifest.value.triggers || []).length > 0)
const engineConnected = computed(() => engineConnection.value === 'connected')

const frame = ref(null)
const state = ref('waiting')
const showFrame = ref(false)
const completedAt = ref('')
const loadingMedia = ref(false)
const mediaLoaded = ref(false)
const loadedMedia = ref([])
const skippedMedia = ref([])
const blockedMessage = ref('')
const saveError = ref('')
const frameError = ref('')
const logError = ref(false)
const stalled = ref(false)

let pending = {}
let saveTimer = null
let release = null
let saving = Promise.resolve()
let connectedHere = false
let run = null
let doneAt = ''
let isChecked = false

const markCompleted = () => {
  state.value = 'completed'
  completedAt.value = doneAt
  doneAt = ''
  blockedMessage.value = ''
  logEvents([{ kind: 'event', msg: t('addons.runner.log_completed') }], 'COMPLETED')
}

const keep = (values) => {
  pending = { ...pending, ...values }
  release ??= holdWindow()
}
const letGo = () => { if (!Object.keys(pending).length) release = release?.() }

const flushSave = () => {
  clearTimeout(saveTimer)
  saveTimer = null
  saving = saving.then(async () => {
    const values = pending
    pending = {}
    const payload = outputPayload(values, manifest.value.outputs, outputsMap.value)
    if (payload.rejected.length) console.warn('[add-on] values not saved (unknown key or wrong type):', payload.rejected)
    if (!payload.values.length || !groupId.value) {
      letGo()
      return
    }
    try {
      await api.post(`sessions/${props.sessionId}/save_metadata/`, {
        group_id: groupId.value, component_id: props.componentId, repeat: props.repeat, values: payload.values
      }, QUIET)
      saveError.value = ''
      letGo()
      if (doneAt) markCompleted()
    } catch (error) {
      pending = { ...values, ...pending }
      const why = isConnectionLost(error) ? t('views.session_control.state_retrying') : apiErrorMessage(error)
      saveError.value = `${t('addons.runner.save_failed')} ${why || ''}`.trim()
      if (isRefused(error)) release = release?.()
      saveTimer = setTimeout(flushSave, RETRY_MS)
    }
  })
  return saving
}

const onSave = ({ values }) => {
  keep(values)
  clearTimeout(saveTimer)
  saveTimer = setTimeout(flushSave, SAVE_DELAY_MS)
}

const onComplete = async ({ values, duration_s: duration }) => {
  const stamp = localTimestamp()
  keep({ ...values, [COMPLETED_KEY]: stamp, ...(duration !== null ? { [DURATION_KEY]: duration } : {}) })
  doneAt = stamp
  await flushSave()
  if (doneAt && !saveError.value) markCompleted()
}

const newRun = () => ({
  id: null, finish: '', retry: null, sequence: 0, startedAt: performance.now(), chain: Promise.resolve(), unsent: [], started: false, finished: false
})

const entry = (current, fields) => {
  current.sequence += 1
  return {
    sequence: current.sequence, kind: 'event', iso: new Date(nowEpochMs()).toISOString(),
    runElapsedS: Math.round((performance.now() - current.startedAt)) / 1000, status: '', ...fields
  }
}

const logEvents = (fields, finish = '', current = run) => {
  if (!current || current.finished) return
  if (!current.started && !fields.some(field => field.kind === 'trigger')) return
  current.started = true
  current.unsent.push(...fields.map(field => entry(current, field)))
  if (finish) {
    current.finished = true
    current.finish = finish
  }
  sendEvents(current)
}

const sendEvents = (current) => {
  clearTimeout(current.retry)
  current.chain = current.chain.then(async () => {
    const events = current.unsent.splice(0)
    const finish = current.finish
    if (!events.length && !finish) return
    try {
      const response = await api.post(`sessions/${props.sessionId}/addon-events/`, {
        component_id: props.componentId, repeat: props.repeat, run_id: current.id, events: events.map(toTriggerEventPayload), finish: finish || null
      }, QUIET)
      current.id = response.data.run_id
      if (current.finish === finish) current.finish = ''
      logError.value = false
    } catch (error) {
      current.unsent.unshift(...events)
      logError.value = true
      if (!isRefused(error)) current.retry = setTimeout(() => sendEvents(current), RETRY_MS)
    }
  })
}

const onTrigger = async ({ id, code, label }) => {
  if (!usesTriggers.value) {
    frame.value?.sendTriggerResult(id, { ok: false, sent: false })
    return
  }
  const result = await sendWSTrigger(code, label || '')
  frame.value?.sendTriggerResult(id, { ok: !!result.ok, sent: !!result.sent, lslTime: result.lslTime ?? null })
  logEvents([{
    kind: 'trigger', code, msg: label || code, status: triggerStatus(result), roundTripMs: result.roundTripMs ?? null,
    engineWallNs: result.engineWallNs ?? null, lslTime: result.lslTime ?? null, error: result.error || ''
  }])
}

const onFrameError = ({ message, line }) => {
  frameError.value = t('addons.runner.frame_error', { message, line: line || '?' })
}

const onStalled = () => {
  stalled.value = true
  logEvents([{ kind: 'event', msg: t('addons.runner.log_stalled') }])
}

const start = async () => {
  if (!mediaLoaded.value && props.media.length) {
    loadingMedia.value = true
    const loaded = await loadAddonMedia(props.media)
    loadedMedia.value = loaded.media
    skippedMedia.value = loaded.skipped
    loadingMedia.value = false
  }
  mediaLoaded.value = true
  if (!props.active) return
  if (usesTriggers.value && !connectedHere) {
    connectEngineWS()
    connectedHere = true
  }
  run = newRun()
  frameError.value = ''
  stalled.value = false
  state.value = state.value === 'completed' ? 'completed' : 'running'
  showFrame.value = true
}

const stop = async () => {
  showFrame.value = false
  if (connectedHere) {
    disconnectEngineWS()
    connectedHere = false
  }
  const left = run
  await flushSave()
  if (left?.started) logEvents([{ kind: 'event', msg: t('addons.runner.log_left') }], 'STOPPED', left)
}

const runAgain = () => {
  state.value = 'running'
  start()
}

const restart = () => {
  doneAt = ''
  if (run?.started) logEvents([{ kind: 'event', msg: t('addons.runner.log_restarted') }], 'STOPPED')
  run = newRun()
  frameError.value = ''
  stalled.value = false
  frame.value?.restart()
}

const awakeKey = `addon-${props.componentId}-${props.repeat}`
watch(() => showFrame.value && state.value === 'running', (running) => (running ? holdAwake(awakeKey) : releaseAwake(awakeKey)))

watch(() => props.active, (active) => {
  if (active && isChecked && state.value !== 'completed') start()
  else if (!active && (showFrame.value || connectedHere)) stop()
})

const submit = async () => {
  await flushSave()
  if (saveError.value) throw new Error('add-on results not saved')
  if (requireComplete.value && state.value !== 'completed') {
    blockedMessage.value = t('addons.runner.not_completed')
    throw new Error('add-on not completed')
  }
}

onMounted(async () => {
  if (groupId.value) {
    try {
      const saved = (await api.get(`sessions/${props.sessionId}/saved_metadata/`, {
        params: { group: groupId.value, component: props.componentId, repeat: props.repeat }
      })).data || {}
      const stamp = saved[outputsMap.value[COMPLETED_KEY]]
      if (stamp) {
        state.value = 'completed'
        completedAt.value = stamp
      }
    } catch {}
  }
  isChecked = true
  if (props.active && state.value !== 'completed') start()
})

onBeforeUnmount(() => {
  releaseAwake(awakeKey)
  if (showFrame.value || connectedHere) stop()
})

defineExpose({ submit })
</script>

<style scoped>
.addon-block { display: flex; flex-direction: column; gap: var(--space-2); }
.addon-toolbar { display: flex; align-items: center; gap: var(--space-2); flex-wrap: wrap; }
.addon-title { font-size: var(--fs-md); }
.toolbar-spacer { flex: 1; }
.addon-done { display: flex; align-items: center; gap: var(--space-3); flex-wrap: wrap; }
.addon-done .note { margin: 0; }
.stalled-note { display: flex; align-items: center; gap: var(--space-3); flex-wrap: wrap; }
</style>
