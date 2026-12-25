<template>
  <div class="source-card" :class="{ running: source.running }">
    <div class="source-head">
      <div>
        <strong>{{ source.label }}</strong>
        <span class="badge" :class="stateClass">{{ stateText }}</span>
        <small class="d-block text-muted">{{ source.description }}</small>
      </div>
    </div>

    <form v-if="!source.running && controls" class="source-form" @submit.prevent="start">
      <div v-for="field in source.config_fields" :key="field.key" class="form-group">
        <label :for="`src-${source.kind}-${field.key}`">{{ field.label }}</label>
        <div v-if="field.type === 'stream' || field.type === 'device'" class="stream-pick">
          <select :id="`src-${source.kind}-${field.key}`" v-model="config[field.key]" class="form-control">
            <option value="">{{ field.type === 'device' ? $t('lsl.sources.auto_device') : $t('lsl.sources.auto_pick') }}</option>
            <option v-for="candidate in candidates" :key="candidate.uid" :value="candidate.uid">
              {{ field.type === 'device' ? deviceLabel(candidate)
                : `${streamLabel(candidate, $t('lsl.irregular'))} (${candidate.hostname})` }}{{ candidate.suggested ? ` (${$t('lsl.sources.suggested')})` : '' }}
            </option>
          </select>
          <button type="button" class="btn btn-secondary btn-sm" :disabled="discovering" :aria-label="$t('lsl.sources.rediscover')"
                  :title="$t('lsl.sources.rediscover')" @click="discover">
            <AppIcon name="refresh" />
          </button>
        </div>
        <select v-else-if="field.type === 'select'" :id="`src-${source.kind}-${field.key}`" v-model="config[field.key]" class="form-control">
          <option v-for="entry in field.options" :key="entry.value" :value="entry.value">{{ entry.label }}</option>
        </select>
        <input v-else :id="`src-${source.kind}-${field.key}`" v-model="config[field.key]" class="form-control"
               :type="field.type === 'number' ? 'number' : 'text'" :min="field.min" :max="field.max" />
      </div>
      <p v-if="!source.available" class="hint">{{ source.missing || $t('lsl.sources.needs_lsl') }}</p>
      <p v-if="discovering && hasDeviceField" class="hint" role="status">{{ $t('lsl.sources.scanning') }}</p>
      <button type="submit" class="btn btn-primary btn-sm" :disabled="busy || !source.available">
        <AppIcon name="play" /> {{ $t('actions.start') }}
      </button>
    </form>
    <p v-else-if="!source.running" class="hint">{{ $t('lsl.sources.control_on_lab_pc') }}</p>

    <div v-else class="source-status">
      <dl class="facts">
        <dt>{{ $t('lsl.sources.stream') }}</dt>
        <dd>{{ streamLabel(status.stream, $t('lsl.irregular')) }}
          <small class="d-block text-muted">
            {{ $t(`lsl.sources.${wayOut}`) }}
          </small>
        </dd>
        <dt>{{ $t('lsl.sources.samples') }}</dt>
        <dd>{{ status.samples }}<span v-if="status.rate != null"> · {{ status.rate }} /s</span>
          <span v-if="status.rejected" class="warning-text"> · {{ $t('lsl.sources.rejected', { n: status.rejected }) }}</span>
        </dd>
        <template v-if="status.last_values && status.last_values.length <= 4">
          <dt>{{ $t('lsl.sources.last_value') }}</dt>
          <dd>{{ status.last_values.map(v => (v === null ? '-' : Number(v).toFixed(1))).join(' · ') }}
            <small v-if="status.seconds_since_last != null" class="text-muted">
              ({{ $t('lsl.sources.ago', { s: status.seconds_since_last }) }})
            </small>
          </dd>
        </template>
      </dl>
      <p v-if="status.state === 'error'" class="note note-danger">{{ status.error }}</p>

      <template v-if="source.kind === 'smartwatch'">
        <div v-if="pairing.required" class="pairing" role="status">
          <span class="pairing-label">{{ $t('lsl.sources.pairing_code') }}</span>
          <strong v-if="pairing.code" class="pairing-code" :aria-label="pairing.code.split('').join(' ')">{{ pairing.code }}</strong>
          <span v-else class="hint m-0">{{ $t('lsl.sources.pairing_hidden') }}</span>
          <button v-if="controls" type="button" class="btn btn-secondary btn-sm" :disabled="busy" @click="newCode">
            <AppIcon name="refresh" /> {{ $t('lsl.sources.pairing_new') }}
          </button>
          <small class="d-block hint m-0">{{ $t('lsl.sources.pairing_hint') }}</small>
        </div>
        <p class="hint">{{ $t('lsl.sources.bridge_address') }}</p>
        <ul class="addresses">
          <li v-for="address in lanAddresses" :key="address"><code>{{ bridgeUrl(address) }}</code></li>
          <li v-if="!lanAddresses.length" class="text-muted">{{ $t('lsl.sources.no_lan') }}</li>
        </ul>
        <table v-if="connections.length" class="mini-table">
          <thead>
            <tr><th>{{ $t('lsl.sources.device') }}</th><th>{{ $t('lsl.sources.samples') }}</th><th>{{ $t('lsl.sources.timing') }}</th></tr>
          </thead>
          <tbody>
            <tr v-for="connection in connections" :key="connection.id">
              <td>
                {{ connection.device || connection.address }}<small v-if="connection.legacy" class="d-block text-muted">/ws/heartrate</small>
                <small v-if="pairing.required" class="d-block" :class="connection.paired ? 'success-text' : 'warning-text'">
                  {{ connection.paired ? $t('lsl.sources.paired') : $t('lsl.sources.not_paired') }}
                </small>
              </td>
              <td>{{ connection.samples }}<span v-if="connection.rejected" class="warning-text"> (−{{ connection.rejected }})</span></td>
              <td>{{ connection.timing === 'device' ? $t('lsl.sources.timing_device', { rtt: connection.rtt_ms }) : $t('lsl.sources.timing_arrival') }}</td>
            </tr>
          </tbody>
        </table>
        <p v-else class="hint">{{ $t('lsl.sources.no_device') }}</p>
      </template>

      <dl v-if="source.kind === 'ble_heartrate' && ble" class="facts">
        <dt>{{ $t('lsl.sources.ble_state') }}</dt>
        <dd :class="ble.state === 'connected' ? 'success-text' : 'warning-text'">
          {{ $t(`lsl.sources.ble_${ble.state}`) }}<span v-if="ble.reconnects"> · {{ $t('lsl.sources.ble_reconnects', { n: ble.reconnects }) }}</span>
        </dd>
        <template v-if="ble.device || ble.address">
          <dt>{{ $t('lsl.sources.device') }}</dt>
          <dd>{{ ble.device || '-' }} <small class="text-muted">{{ ble.address }}</small></dd>
        </template>
        <template v-if="ble.battery !== null && ble.battery !== undefined">
          <dt>{{ $t('lsl.sources.ble_battery') }}</dt>
          <dd>{{ ble.battery }} %</dd>
        </template>
        <template v-if="ble.contact !== null && ble.contact !== undefined">
          <dt>{{ $t('lsl.sources.ble_contact') }}</dt>
          <dd :class="ble.contact ? 'success-text' : 'warning-text'">
            {{ ble.contact ? $t('lsl.sources.ble_contact_yes') : $t('lsl.sources.ble_contact_no') }}
          </dd>
        </template>
        <template v-if="ble.last_rr_ms">
          <dt>{{ $t('lsl.sources.ble_rr') }}</dt>
          <dd>{{ Math.round(ble.last_rr_ms) }} ms</dd>
        </template>
      </dl>
      <p v-if="source.kind === 'ble_heartrate' && ble && ble.last_error && ble.state !== 'connected'" class="hint">{{ ble.last_error }}</p>

      <button v-if="controls" type="button" class="btn btn-danger btn-sm" :disabled="busy" @click="stop">
        <AppIcon name="stop" /> {{ $t('actions.stop') }}
      </button>
    </div>
    <p v-if="error" class="note note-danger">{{ error }}</p>
  </div>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { bridgeUrl, engineError, lslApi } from '@/services/engineApi'
import { deviceLabel, streamLabel } from '@/utils/signals/lsl'
import { useI18n } from 'vue-i18n'

const props = defineProps({
  source: { type: Object, required: true },
  lanAddresses: { type: Array, default: () => [] },
  controls: { type: Boolean, default: true }
})
const emit = defineEmits(['changed'])
const { t } = useI18n()

const fields = props.source.config_fields || []
const config = reactive(Object.fromEntries(fields.map(field => [field.key, field.default ?? ''])))
const candidates = ref([])
const discovering = ref(false)
const busy = ref(false)
const error = ref('')

const status = computed(() => props.source.status || {})
const connections = computed(() => status.value.info?.connections || [])
const pairing = computed(() => status.value.info?.pairing || { required: false, code: null })
const ble = computed(() => status.value.info?.ble || null)
const stateText = computed(() => {
  if (!props.source.running) return t('lsl.sources.state_off')
  return status.value.state === 'error' ? t('lsl.sources.state_error') : t('lsl.sources.state_running')
})
const wayOut = computed(() => {
  if (!props.source.publishes_lsl) return 'device_stream'
  return status.value.lsl_outlet ? 'published' : 'live_only'
})
const stateClass = computed(() => {
  if (!props.source.running) return 'badge-neutral'
  return status.value.state === 'error' ? 'badge-danger' : 'badge-success'
})

const discover = async () => {
  discovering.value = true
  error.value = ''
  try {
    candidates.value = (await lslApi.discover(props.source.kind)).items
  } catch (problem) {
    error.value = engineError(problem)
  } finally {
    discovering.value = false
  }
}
const hasDeviceField = fields.some(field => field.type === 'device')
const canDiscover = fields.some(field => ['stream', 'device'].includes(field.type))
if (props.controls && canDiscover && props.source.available && !props.source.running) discover()

const start = async () => {
  busy.value = true
  error.value = ''
  try {
    await lslApi.startSource(props.source.kind, { ...config })
    emit('changed')
  } catch (problem) {
    error.value = engineError(problem)
  } finally {
    busy.value = false
  }
}

const newCode = async () => {
  busy.value = true
  error.value = ''
  try {
    await lslApi.newPairingCode()
    emit('changed')
  } catch (problem) {
    error.value = engineError(problem)
  } finally {
    busy.value = false
  }
}

const stop = async () => {
  busy.value = true
  error.value = ''
  try {
    await lslApi.stopSource(props.source.kind)
    emit('changed')
  } catch (problem) {
    error.value = engineError(problem)
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.pairing { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2) var(--space-3); padding: var(--space-2) var(--space-3);
  margin-bottom: var(--space-3); border: 1px solid var(--accent-border); border-radius: var(--radius); background: var(--accent-subtle); }
.pairing-label { font-size: var(--fs-sm); color: var(--text-2); }
.pairing-code { font-family: var(--font-mono); font-size: var(--fs-xl); letter-spacing: 0.2em; color: var(--accent-text); }
.pairing .hint { flex-basis: 100%; }
.source-card { border: 1px solid var(--border); border-radius: var(--radius); padding: var(--space-4); background: var(--surface); }
.source-card.running { border-color: var(--success-border); }
.source-head { margin-bottom: var(--space-3); }
.source-head .badge { margin-left: var(--space-2); }
.stream-pick { display: flex; gap: var(--space-2); }
.facts { display: grid; grid-template-columns: max-content 1fr; gap: 4px var(--space-3); margin: 0 0 var(--space-3); font-size: var(--fs-sm); }
.facts dt { color: var(--text-2); }
.facts dd { margin: 0; word-break: break-word; }
.addresses { margin: 4px 0 var(--space-3); padding-left: 18px; font-size: var(--fs-sm); }
.mini-table { width: 100%; font-size: var(--fs-sm); border-collapse: collapse; margin-bottom: var(--space-3); }
.mini-table th, .mini-table td { text-align: left; padding: 4px 6px; border-bottom: 1px solid var(--border); }
.text-muted { color: var(--text-muted); }
</style>
