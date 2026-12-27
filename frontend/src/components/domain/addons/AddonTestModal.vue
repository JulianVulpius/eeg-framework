<template>
  <BaseModal :isOpen="isOpen" :title="$t('addons.test.title', { name: manifest?.name || '' })" customClass="large-modal" @close="close">
    <div class="test-toolbar">
      <label class="config-check">
        <input v-model="sendTriggers" type="checkbox" :disabled="!(manifest?.triggers || []).length" @change="onSendTriggersChange" />
        {{ $t('addons.test.send_triggers') }}
      </label>
      <span v-if="sendTriggers" class="badge" :class="engineConnection === 'connected' ? 'badge-success' : 'badge-warning'">
        {{ engineConnection === 'connected' ? $t('addons.runner.engine_on') : $t('addons.runner.engine_off') }}
      </span>
      <span class="toolbar-spacer"></span>
      <button type="button" class="btn-secondary btn-sm" :disabled="!ready" @click="frame?.requestFullscreen()">
        <AppIcon name="expand" /> {{ $t('addons.runner.fullscreen') }}
      </button>
      <button type="button" class="btn-secondary btn-sm" :disabled="!ready" @click="restart">
        <AppIcon name="refresh" /> {{ $t('addons.runner.restart') }}
      </button>
    </div>
    <p class="hint">{{ $t('addons.test.hint') }}</p>

    <p v-if="loading" class="hint">{{ $t('addons.runner.loading_media') }}</p>
    <AddonFrame
      v-else-if="ready"
      ref="frame"
      :code="code"
      :settings="settings"
      :media="media"
      mode="test"
      :height="Math.min(manifest?.height || 480, 640)"
      :title="manifest?.name || ''"
      :language="locale"
      @ready="add('ready', $t('addons.test.kind_ready'))"
      @save="onSave"
      @complete="onComplete"
      @trigger="onTrigger"
      @next="add('next', $t('addons.test.kind_next'))"
      @log="({ text }) => add('log', text)"
      @error="onError"
      @stalled="onStalled"
      @recovered="onRecovered"
    />
    <p v-if="stalled" class="note note-warning stalled-note" role="alert">
      <span>{{ $t('addons.runner.stalled') }}</span>
      <button type="button" class="btn-secondary btn-sm" @click="restart"><AppIcon name="refresh" /> {{ $t('addons.runner.restart') }}</button>
    </p>
    <p v-if="skipped.length" class="note note-warning">{{ $t('addons.runner.media_skipped', { names: skipped.join(', ') }) }}</p>

    <div class="test-grid">
      <section :aria-label="$t('addons.test.values')">
        <h3 class="block-title">{{ $t('addons.test.values') }}</h3>
        <table v-if="valueRows.length" class="data-table compact">
          <tbody>
            <tr v-for="row in valueRows" :key="row.key">
              <th scope="row">{{ row.label }}</th>
              <td class="mono value-cell" :class="{ 'is-invalid': row.invalid }">{{ row.text }}</td>
            </tr>
          </tbody>
        </table>
        <p v-else class="hint">{{ $t('addons.test.no_values') }}</p>
        <p v-if="completed" class="note note-success"><AppIcon name="check" /> {{ $t('addons.test.completed', { seconds: duration ?? '-' }) }}</p>
      </section>
      <section :aria-label="$t('addons.test.log')">
        <h3 class="block-title">{{ $t('addons.test.log') }}</h3>
        <ol v-if="entries.length" class="test-log" aria-live="polite">
          <li v-for="(item, i) in entries" :key="i" :class="`kind-${item.kind}`">
            <span class="mono time">{{ item.time }}</span> {{ item.text }}
          </li>
        </ol>
        <p v-else class="hint">{{ $t('addons.test.no_entries') }}</p>
      </section>
    </div>

    <div class="modal-actions">
      <button v-if="errors.length" type="button" class="btn-secondary" @click="copyErrors">
        <AppIcon name="copy" /> {{ copiedErrors ? $t('addons.editor.copied') : $t('addons.test.copy_errors') }}
      </button>
      <button type="button" class="btn-primary" @click="close">{{ $t('actions.close') }}</button>
    </div>
  </BaseModal>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import BaseModal from '@/components/ui/BaseModal.vue'
import AddonFrame from '@/components/domain/addons/AddonFrame.vue'
import { useAddonMedia } from '@/composables/useAddonMedia'
import { connectEngineWS, disconnectEngineWS, engineConnection, sendWSTrigger } from '@/services/engineApi'
import { frameDelayMs, hostTime } from '@/utils/addons/addonFrame'
import { outputPayload } from '@/utils/addons/addons'
import { triggerStatus } from '@/utils/sessions/presentation'
import { buildCorrectionPrompt } from '@/addons/aiTemplate'
import { copyText } from '@/utils/files/clipboard'
import { useFormatters } from '@/composables/useFormatters'

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  code: { type: String, default: '' },
  manifest: { type: Object, default: null },
  settings: { type: Object, default: () => ({}) },
  mediaFiles: { type: Array, default: () => [] }
})
const emit = defineEmits(['close'])

const { t, locale } = useI18n()
const { formatTime } = useFormatters()
const { loadAddonMedia } = useAddonMedia()

const frame = ref(null)
const ready = ref(false)
const loading = ref(false)
const media = ref([])
const skipped = ref([])
const entries = ref([])
const values = ref({})
const completed = ref(false)
const duration = ref(null)
const errors = ref([])
const sendTriggers = ref(false)
const copiedErrors = ref(false)
const stalled = ref(false)
let connectedHere = false

const clock = () => formatTime(new Date())
const add = (kind, text) => entries.value.push({ kind, text, time: clock() })

const outputs = computed(() => props.manifest?.outputs || [])
const valueRows = computed(() => Object.entries(values.value).map(([key, value]) => {
  const output = outputs.value.find(entry => entry.key === key)
  const fakeMap = { [key]: 1 }
  const accepted = output ? outputPayload({ [key]: value }, outputs.value, fakeMap).values.length > 0 : false
  return { key, label: output ? `${output.label} (${key})` : key, text: JSON.stringify(value), invalid: !accepted }
}))

const onSave = ({ values: given }) => {
  values.value = { ...values.value, ...given }
  add('save', t('addons.test.kind_save', { keys: Object.keys(given).join(', ') || '-' }))
}

const onComplete = ({ values: given, duration_s: seconds }) => {
  values.value = { ...values.value, ...given }
  completed.value = true
  duration.value = seconds
  add('complete', t('addons.test.kind_complete', { keys: Object.keys(given).join(', ') || '-' }))
}

const timing = (delay, roundTrip) => [
  delay !== null ? t('addons.test.delay', { ms: delay.toFixed(2) }) : '',
  Number.isFinite(roundTrip) ? t('addons.test.roundtrip', { ms: Math.round(roundTrip) }) : ''
].filter(Boolean).map(part => ` · ${part}`).join('')

const onTrigger = async ({ id, code, label, sentAt }) => {
  const delay = frameDelayMs(sentAt, hostTime())
  const declared = (props.manifest?.triggers || []).some(trigger => trigger.code === code)
  if (!sendTriggers.value) {
    frame.value?.sendTriggerResult(id, { ok: true, sent: false, test: true })
    add('trigger', t('addons.test.kind_trigger', { code, label }) + (declared ? '' : `, ${t('addons.test.undeclared')}`) +
      timing(delay, null))
    return
  }
  const result = await sendWSTrigger(code, label || '')
  frame.value?.sendTriggerResult(id, { ok: !!result.ok, sent: !!result.sent, lslTime: result.lslTime ?? null })
  add('trigger', `${t('addons.test.kind_trigger', { code, label })}: ${t(`addons.test.status_${triggerStatus(result)}`)}` +
    timing(delay, result.roundTripMs ?? null))
}

const onStalled = () => {
  stalled.value = true
  const text = t('addons.test.kind_stalled')
  if (!errors.value.includes(text)) errors.value.push(text)
  add('error', text)
}

const onRecovered = () => {
  stalled.value = false
  add('log', t('addons.test.kind_recovered'))
}

const onError = ({ message, line }) => {
  const text = t('addons.test.kind_error', { message, line: line || '?' })
  errors.value.push(text)
  add('error', text)
}

const reset = () => {
  stalled.value = false
  entries.value = []
  values.value = {}
  completed.value = false
  duration.value = null
  errors.value = []
  copiedErrors.value = false
}

const restart = () => {
  reset()
  frame.value?.restart()
}

const onSendTriggersChange = () => {
  if (sendTriggers.value && !connectedHere) {
    connectEngineWS()
    connectedHere = true
  }
}

const copyErrors = async () => {
  copiedErrors.value = await copyText(buildCorrectionPrompt(errors.value, locale.value))
}

const close = () => {
  ready.value = false
  if (connectedHere) {
    disconnectEngineWS()
    connectedHere = false
  }
  emit('close')
}

watch(() => props.isOpen, async (open) => {
  if (!open) return
  reset()
  sendTriggers.value = false
  loading.value = true
  const loaded = await loadAddonMedia(props.mediaFiles)
  media.value = loaded.media
  skipped.value = loaded.skipped
  loading.value = false
  ready.value = true
})

onBeforeUnmount(() => {
  if (connectedHere) disconnectEngineWS()
})
</script>

<style scoped>
.test-toolbar { display: flex; align-items: center; gap: var(--space-2); flex-wrap: wrap; margin-bottom: var(--space-2); }
.toolbar-spacer { flex: 1; }
.config-check { display: flex; align-items: center; gap: 8px; cursor: pointer; font-weight: 500; }
.test-grid { display: grid; grid-template-columns: 1fr 1fr; gap: var(--space-4); margin-top: var(--space-3); }
@media (max-width: 800px) { .test-grid { grid-template-columns: 1fr; } }
.block-title { font-size: var(--fs-md); margin: 0 0 var(--space-2); }
.value-cell { word-break: break-all; max-width: 320px; }
.value-cell.is-invalid { color: var(--danger-text); }
.test-log { list-style: none; margin: 0; padding: 0; max-height: 240px; overflow-y: auto; font-size: var(--fs-sm); }
.test-log li { padding: 3px 0; border-bottom: 1px solid var(--border); }
.test-log .time { color: var(--text-muted); margin-right: 6px; }
.test-log .kind-error { color: var(--danger-text); }
.test-log .kind-complete { color: var(--success-text); font-weight: 600; }
.test-log .kind-trigger { color: var(--accent-text); }
.stalled-note { display: flex; align-items: center; gap: var(--space-3); flex-wrap: wrap; }
</style>
