<template>
  <div class="lsl-view">
    <h1 class="page-title">{{ $t('nav.lsl') }}</h1>
    <p class="page-lead">{{ $t('lsl.page_hint') }}</p>

    <p v-if="engineDown" class="note note-danger">{{ $t('lsl.card.engine_unreachable') }} <small class="d-block">{{ engineDown }}</small></p>
    <p v-if="status && !engineControl" class="note note-info" role="status">{{ $t('lsl.status.view_only') }}</p>

    <div v-if="status" class="lsl-state" data-tour="lsl-state" data-testid="lsl-state">
      <span class="state-chip" :class="status.available ? 'is-ok' : 'is-bad'">
        <AppIcon :name="status.available ? 'check' : 'x'" :size="14" /> {{ status.available ? $t('lsl.state.lsl_ok') : $t('lsl.state.lsl_missing') }}
      </span>
      <span class="state-chip" :class="status.labrecorder.reachable ? 'is-ok' : 'is-warn'">
        <AppIcon :name="status.labrecorder.reachable ? 'check' : 'alert'" :size="14" />
        {{ status.labrecorder.reachable ? $t('lsl.state.recorder_ok') : $t('lsl.state.recorder_missing') }}
      </span>
      <LabRecorderStart v-if="!status.labrecorder.reachable" :info="status.labrecorder" :control="engineControl" @started="loadStatus()" />
      <span v-if="status.markers.active" class="state-chip is-ok"><AppIcon name="check" :size="14" /> {{ $t('lsl.state.markers_ok') }}</span>
      <span v-if="status.recording.recording" class="state-chip is-rec"><AppIcon name="dot" tone="error" filled :size="14" /> {{ $t('lsl.state.recording', { file: status.recording.current.filename }) }}</span>
      <span v-if="status.restart_needed" class="state-chip is-warn"><AppIcon name="alert" :size="14" /> {{ $t('lsl.state.restart') }}</span>
    </div>

    <section v-if="status && status.available" class="card block" data-testid="lsl-step-1">
      <h2 class="block-title step-title"><span class="step-no">1</span> {{ $t('lsl.steps.connect') }}</h2>
      <p class="hint">{{ $t('lsl.steps.connect_hint') }}</p>
      <template v-if="sources.length">
      <div class="source-grid">
        <LslSourceCard v-for="s in sources" :key="s.kind + (s.running ? '-on' : '-off')" :source="s"
                       :lan-addresses="status?.lan_addresses || []" :controls="engineControl" @changed="refreshAll" />
      </div>
      <p v-for="(err, name) in loadErrors" :key="name" class="note note-danger">{{ $t('lsl.sources.load_error', { name }) }}: {{ err }}</p>
    
      </template>
      <div class="block-head sub-head">
        <h3 class="sub-title">{{ $t('lsl.streams.title') }}</h3>
        <button type="button" class="btn btn-secondary btn-sm" :disabled="loadingStreams" @click="loadStreams"><AppIcon name="refresh" /> {{ $t('lsl.incoming.refresh') }}</button>
      </div>
      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th>{{ $t('common.name') }}</th><th>{{ $t('lsl.streams.type') }}</th><th>{{ $t('lsl.live.channels') }}</th>
              <th>{{ $t('lsl.streams.rate') }}</th><th>{{ $t('lsl.streams.format') }}</th><th>{{ $t('lsl.streams.host') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="!streams.length"><td colspan="6" class="empty-state">{{ loadingStreams ? $t('common.loading') : $t('lsl.streams.none') }}</td></tr>
            <tr v-for="s in streams" :key="s.uid">
              <td>{{ s.name }} <span v-if="s.duplicate" class="badge badge-warning">{{ $t('lsl.streams.duplicate') }}</span></td>
              <td>{{ s.type }}</td>
              <td>{{ s.channel_count }}</td>
              <td>{{ s.nominal_srate > 0 ? `${s.nominal_srate} Hz` : $t('lsl.irregular') }}</td>
              <td>{{ s.channel_format }}</td>
              <td>{{ s.hostname }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="hint">{{ $t('lsl.streams.hint') }}</p>
    
    </section>

    <section v-if="status && status.available" class="card block" data-testid="lsl-step-2">
      <h2 class="block-title step-title"><span class="step-no">2</span> {{ $t('lsl.steps.check') }}</h2>
      <p v-if="!liveStreams.length" class="hint" data-testid="lsl-no-live">{{ $t('lsl.steps.check_empty') }}</p>
      <template v-else>
        <p class="hint">{{ $t('lsl.live.hint') }}</p>
      <div class="live-list">
        <LiveSignalChart v-for="s in liveStreams" :key="s.key" :stream="s" :buffer="buffers[s.key]" :tick="ticks[s.key] || 0"
                         :quality="qualities[s.key] || null" />
      </div>
    
      </template>
    </section>

    <section class="card block" data-testid="lsl-step-3">
      <h2 class="block-title step-title"><span class="step-no">3</span> {{ $t('lsl.steps.record') }}</h2>
      <p class="hint">
        {{ $t('lsl.steps.record_hint') }}
        <router-link v-if="auth.offers('/sessions/control')" to="/sessions/control">{{ $t('nav.unicorn_sync') }}</router-link>
      </p>
      <LslRecordingCard v-if="status && status.available" plain quiet />
      <h3 class="sub-title import-title">{{ $t('lsl.incoming.title') }}</h3>
      <p class="hint">{{ $t('lsl.incoming.hint') }}</p>
      <LslIncomingPanel ref="incoming" />
    </section>

    <details v-if="status" class="card block lsl-tech" data-testid="lsl-tech">
      <summary class="block-title">{{ $t('lsl.steps.settings') }}</summary>
      <div class="lsl-grid">
      <section class="card block">
        <h2 class="block-title">{{ $t('lsl.status.title') }}</h2>
        <dl class="facts">
          <dt>LSL</dt>
          <dd>
            <span class="badge" :class="status.available ? 'badge-success' : 'badge-danger'">
              {{ status.available ? $t('lsl.status.available') : $t('lsl.status.not_available') }}
            </span>
            <small v-if="status.available" class="d-block text-muted">pylsl {{ status.versions.pylsl || '?' }} · liblsl {{ status.versions.liblsl || '?' }}</small>
            <small v-else class="d-block text-muted">{{ status.error }} – {{ $t('lsl.status.install_hint') }}</small>
          </dd>
          <dt>{{ $t('lsl.status.mode') }}</dt>
          <dd>
            {{ $t(`lsl.modes.${status.active_mode}`) }}
            <small v-if="status.restart_needed" class="d-block warning-text"><AppIcon name="alert" /> {{ $t('lsl.status.restart_needed', { mode: $t(`lsl.modes.${status.mode}`) }) }}</small>
            <small v-if="status.cfg_external" class="d-block warning-text">{{ $t('lsl.status.cfg_external', { file: status.cfg_external }) }}</small>
          </dd>
          <dt>{{ $t('lsl.status.markers') }}</dt>
          <dd>
            <template v-if="status.markers.active"><AppIcon name="check" tone="ok" /> {{ status.markers.name }} <small class="text-muted">({{ $t('lsl.status.pushed', { n: status.markers.pushed }) }})</small></template>
            <template v-else>{{ $t('lsl.status.markers_off') }} <small v-if="status.markers.error" class="d-block text-muted">{{ status.markers.error }}</small></template>
          </dd>
          <dt>LabRecorder</dt>
          <dd>
            <span class="badge" :class="status.labrecorder.reachable ? 'badge-success' : 'badge-warning'">
              {{ status.labrecorder.reachable ? $t('lsl.status.reachable') : $t('lsl.status.not_reachable') }}
            </span>
            <code class="ml">{{ status.labrecorder.host }}:{{ status.labrecorder.port }}</code>
          </dd>
          <dt>{{ $t('lsl.status.recording') }}</dt>
          <dd>
            <template v-if="status.recording.recording">
              <AppIcon name="dot" tone="error" filled /> {{ status.recording.current.filename }}
              <button v-if="engineControl" type="button" class="btn btn-secondary btn-sm ml" @click="forget">{{ $t('lsl.status.forget') }}</button>
            </template>
            <template v-else>–</template>
          </dd>
          <dt>{{ $t('lsl.status.computer') }}</dt>
          <dd>{{ status.hostname }} <small class="d-block text-muted">{{ status.lan_addresses.join(', ') || $t('lsl.sources.no_lan') }}</small></dd>
          <dt>{{ $t('lsl.status.folder') }}</dt>
          <dd><code>{{ status.recording_dir }}</code></dd>
        </dl>
      </section>

      <section class="card block">
        <h2 class="block-title">{{ $t('lsl.settings.title') }}</h2>
        <form @submit.prevent="saveSettings">
          <fieldset class="mode-choice">
            <legend>{{ $t('lsl.status.mode') }}</legend>
            <label v-for="m in ['local', 'lab']" :key="m" class="radio-row">
              <input v-model="form.mode" type="radio" :value="m" :disabled="!canChange" />
              <span><strong>{{ $t(`lsl.modes.${m}`) }}</strong><small class="d-block text-muted">{{ $t(`lsl.mode_desc.${m}`) }}</small></span>
            </label>
          </fieldset>
          <div v-if="form.mode === 'lab'" class="form-group">
            <label for="lsl-peers">{{ $t('lsl.settings.peers') }}</label>
            <textarea id="lsl-peers" v-model="form.peers" class="form-control" rows="3" :placeholder="'192.168.1.21\n192.168.1.22'" :disabled="!canChange"></textarea>
            <small class="hint">{{ $t('lsl.settings.peers_hint') }}</small>
          </div>
          <div class="form-row">
            <div class="form-group grow">
              <label for="lsl-lr-host">{{ $t('lsl.settings.labrecorder_host') }}</label>
              <input id="lsl-lr-host" v-model="form.labrecorder_host" class="form-control" :disabled="!canChange" />
            </div>
            <div class="form-group port">
              <label for="lsl-lr-port">{{ $t('lsl.settings.port') }}</label>
              <input id="lsl-lr-port" v-model.number="form.labrecorder_port" type="number" min="1" max="65535" class="form-control" :disabled="!canChange" />
            </div>
          </div>
          <div class="form-group">
            <label for="lsl-lr-path">{{ $t('lsl.settings.labrecorder_path') }}</label>
            <input id="lsl-lr-path" v-model="form.labrecorder_path" class="form-control" :placeholder="status?.labrecorder?.app || $t('lsl.settings.labrecorder_path_auto')" :disabled="!canChange" />
            <small class="hint">{{ $t('lsl.settings.labrecorder_path_hint') }}</small>
          </div>
          <div class="form-group">
            <label for="lsl-dir">{{ $t('lsl.settings.folder') }}</label>
            <input id="lsl-dir" v-model="form.recording_dir" class="form-control" :placeholder="$t('lsl.settings.folder_default')" :disabled="!canChange" />
            <small class="hint">{{ $t('lsl.settings.folder_hint') }}</small>
          </div>
          <label class="check-row">
            <input v-model="form.markers" type="checkbox" :disabled="!canChange" /> {{ $t('lsl.settings.markers') }}
          </label>
          <div v-if="form.markers" class="form-group">
            <label for="lsl-marker-name">{{ $t('lsl.settings.marker_name') }}</label>
            <input id="lsl-marker-name" v-model="form.marker_stream_name" class="form-control" :disabled="!canChange" />
          </div>
          <p v-if="auth.offers('/sessions/control')" class="hint">
            {{ $t('lsl.settings.markers_recorder') }} <router-link to="/sessions/control">{{ $t('nav.unicorn_sync') }}</router-link>
          </p>
          <label class="check-row">
            <input v-model="form.user_cfg" type="checkbox" :disabled="!canChange" />
            <span>{{ $t('lsl.settings.user_cfg') }}<small class="d-block text-muted">{{ status.user_cfg_file }}</small></span>
          </label>
          <p v-if="settingsError" class="note note-danger">{{ settingsError }}</p>
          <p v-if="settingsSaved" class="note" :class="status.restart_needed ? 'note-warning' : 'note-success'">
            {{ status.restart_needed ? $t('lsl.settings.saved_restart') : $t('lsl.settings.saved') }}
          </p>
          <button type="submit" class="btn btn-primary" :disabled="saving || !canChange">{{ $t('actions.save') }}</button>
        </form>
      </section>
    </div>
    </details>
  </div>
</template>

<script setup>
import LabRecorderStart from '@/components/domain/lsl/LabRecorderStart.vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { computed, onBeforeUnmount, onMounted, reactive, ref, shallowRef } from 'vue'
import { useI18n } from 'vue-i18n'
import { connectLive, engineError, lslApi } from '@/services/engineApi'
import { useAuth } from '@/composables/useAuth'
import { createLiveBuffer, parsePeers } from '@/utils/lsl'
import LiveSignalChart from '@/components/domain/lsl/LiveSignalChart.vue'
import LslSourceCard from '@/components/domain/lsl/LslSourceCard.vue'
import LslIncomingPanel from '@/components/domain/lsl/LslIncomingPanel.vue'
import LslRecordingCard from '@/components/domain/lsl/LslRecordingCard.vue'

const { t } = useI18n()
const auth = useAuth()
const canEdit = computed(() => auth.can('biosignals', 'edit'))
const engineControl = computed(() => status.value?.control !== false)
const canChange = computed(() => canEdit.value && engineControl.value)

const status = ref(null)
const engineDown = ref('')
const streams = ref([])
const loadingStreams = ref(false)
const sources = ref([])
const loadErrors = ref({})
const form = reactive({ mode: 'local', peers: '', labrecorder_host: '127.0.0.1', labrecorder_port: 22345, labrecorder_path: '',
                        recording_dir: '', markers: true, marker_stream_name: 'EEGFramework-Markers', user_cfg: false })
const saving = ref(false)
const settingsError = ref('')
const settingsSaved = ref(false)

const liveStreams = shallowRef([])
const buffers = {}
const ticks = reactive({})
const qualities = reactive({})
let live = null
let statusTimer = null
let sourcesTimer = null

const fillForm = (settings) => {
  Object.assign(form, {
    mode: settings.mode, peers: (settings.known_peers || []).join('\n'),
    labrecorder_host: settings.labrecorder_host, labrecorder_port: settings.labrecorder_port,
    labrecorder_path: settings.labrecorder_path || '', recording_dir: settings.recording_dir || '', markers: settings.markers,
    marker_stream_name: settings.marker_stream_name, user_cfg: settings.user_cfg
  })
}

const loadStatus = async (fill = false) => {
  try {
    status.value = await lslApi.status()
    engineDown.value = ''
    if (fill) fillForm(status.value.settings)
  } catch (err) {
    engineDown.value = engineError(err)
  }
}

const loadStreams = async () => {
  loadingStreams.value = true
  try {
    streams.value = (await lslApi.streams(1)).streams
  } catch (err) {
    engineDown.value = engineError(err)
  } finally {
    loadingStreams.value = false
  }
}

const loadSources = async () => {
  try {
    const res = await lslApi.sources()
    sources.value = res.sources
    loadErrors.value = res.load_errors || {}
  } catch {}
}

const refreshAll = async () => {
  await loadSources()
  loadStreams()
}

const saveSettings = async () => {
  saving.value = true
  settingsError.value = ''
  settingsSaved.value = false
  try {
    status.value = { ...status.value, ...(await lslApi.saveSettings({
      mode: form.mode, known_peers: parsePeers(form.peers), labrecorder_host: form.labrecorder_host.trim(),
      labrecorder_port: form.labrecorder_port, labrecorder_path: form.labrecorder_path.trim(), recording_dir: form.recording_dir.trim(), markers: form.markers,
      marker_stream_name: form.marker_stream_name.trim(), user_cfg: form.user_cfg
    })) }
    settingsSaved.value = true
    if (status.value.written?.user_cfg_error) settingsError.value = status.value.written.user_cfg_error
    loadStatus()
  } catch (err) {
    settingsError.value = engineError(err, t('errors.save_failed'))
  } finally {
    saving.value = false
  }
}

const forget = async () => {
  try {
    await lslApi.forgetRecording()
    loadStatus()
  } catch (err) {
    engineDown.value = engineError(err)
  }
}

const onLive = (msg) => {
  if (msg.meta) {
    for (const s of msg.meta) if (!buffers[s.key]) buffers[s.key] = createLiveBuffer()
    liveStreams.value = msg.meta
  }
  for (const [key, chunk] of Object.entries(msg.streams || {})) {
    if (!buffers[key]) buffers[key] = createLiveBuffer()
    buffers[key].push(chunk)
    if (chunk.quality) qualities[key] = chunk.quality
    ticks[key] = (ticks[key] || 0) + 1
  }
}

onMounted(async () => {
  await loadStatus(true)
  if (!engineDown.value) {
    loadSources()
    if (status.value?.available) loadStreams()
    live = connectLive(onLive)
  }
  statusTimer = setInterval(() => loadStatus(false), 5000)
  sourcesTimer = setInterval(() => { if (sources.value.some(s => s.running)) loadSources() }, 2000)
})
onBeforeUnmount(() => {
  clearInterval(statusTimer)
  clearInterval(sourcesTimer)
  if (live) live.close()
})
</script>

<style scoped>
.lsl-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: var(--space-5); margin-bottom: var(--space-5); }
.block { padding: var(--space-5); margin-bottom: var(--space-5); }
.lsl-grid .block { margin-bottom: 0; }
.block-title { font-size: var(--fs-lg); margin: 0 0 var(--space-3); }
.block-head { display: flex; justify-content: space-between; align-items: baseline; gap: var(--space-3); }
.facts { display: grid; grid-template-columns: max-content 1fr; gap: 8px var(--space-4); margin: 0; }
.facts dt { color: var(--text-2); font-size: var(--fs-sm); }
.facts dd { margin: 0; word-break: break-word; }
.mode-choice { border: none; padding: 0; margin: 0 0 var(--space-3); }
.mode-choice legend { font-weight: var(--fw-medium); margin-bottom: var(--space-2); }
.radio-row, .check-row { display: flex; gap: 8px; align-items: flex-start; font-weight: normal; margin-bottom: var(--space-2); cursor: pointer; }
.radio-row input, .check-row input { margin-top: 3px; }
.form-row { display: flex; gap: var(--space-3); flex-wrap: wrap; }
.form-row .grow { flex: 1; min-width: 180px; }
.form-row .port { width: 120px; }
.source-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: var(--space-4); }
.live-list { display: grid; gap: var(--space-4); }
.hint { display: block; font-size: var(--fs-xs); color: var(--text-muted); margin: var(--space-2) 0; }
.note { font-size: var(--fs-sm); padding: 6px 10px; border-radius: var(--radius); margin: var(--space-3) 0; }
.text-muted { color: var(--text-muted); }
.ml { margin-left: var(--space-2); }
.lsl-state { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2); margin: 0 0 var(--space-5); }
.state-chip {
  display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 999px;
  border: 1px solid var(--border); background: var(--surface); font-size: var(--fs-sm); color: var(--text-2);
}
.state-chip.is-ok { border-color: var(--success-border); background: var(--success-subtle); color: var(--success-text); }
.state-chip.is-warn { border-color: var(--warning-border); background: var(--warning-subtle); color: var(--warning-text); }
.state-chip.is-bad, .state-chip.is-rec { border-color: var(--danger-border); background: var(--danger-subtle); color: var(--danger-text); }
.step-title { display: flex; align-items: center; gap: var(--space-3); }
.step-no {
  display: inline-flex; align-items: center; justify-content: center; width: 28px; height: 28px; flex-shrink: 0;
  border-radius: 50%; background: var(--accent); color: var(--on-accent); font-size: var(--fs-base); font-weight: var(--fw-bold);
}
.sub-head { margin-top: var(--space-5); align-items: center; }
.sub-title { font-size: var(--fs-md); margin: 0; }
.import-title { margin-top: var(--space-6); padding-top: var(--space-4); border-top: 1px solid var(--border); }
.lsl-tech > summary { cursor: pointer; margin: 0; }
.lsl-tech[open] > summary { margin-bottom: var(--space-4); }
.lsl-tech .lsl-grid { margin-bottom: 0; }
.lsl-tech .lsl-grid .block { padding: 0; border: none; box-shadow: none; background: none; }
</style>
