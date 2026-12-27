<template>
  <div class="lsl-settings" data-testid="lsl-tech">
    <form @submit.prevent="saveSettings">
      <fieldset class="mode-choice">
        <legend>{{ $t('lsl.status.mode') }}</legend>
        <label v-for="mode in ['local', 'lab']" :key="mode" class="radio-row">
          <input v-model="form.mode" type="radio" :value="mode" :disabled="!canChange" />
          <span><strong>{{ $t(`lsl.modes.${mode}`) }}</strong><small class="d-block text-muted">{{ $t(`lsl.mode_desc.${mode}`) }}</small></span>
        </label>
      </fieldset>
      <div v-if="form.mode === 'lab'" class="form-group">
        <label for="lsl-peers">{{ $t('lsl.settings.peers') }}</label>
        <textarea id="lsl-peers" v-model="form.peers" class="form-control" rows="3" :placeholder="'192.168.1.21\n192.168.1.22'"
                  :disabled="!canChange"></textarea>
        <small class="hint">{{ $t('lsl.settings.peers_hint') }}</small>
      </div>
      <div class="form-row">
        <div class="form-group grow">
          <label for="lsl-lr-host">{{ $t('lsl.settings.labrecorder_host') }}</label>
          <input id="lsl-lr-host" v-model="form.labrecorder_host" class="form-control" :disabled="!canChange" />
        </div>
        <div class="form-group port">
          <label for="lsl-lr-port">{{ $t('lsl.settings.port') }}</label>
          <input id="lsl-lr-port" v-model.number="form.labrecorder_port" type="number" min="1" max="65535" class="form-control"
                 :disabled="!canChange" />
        </div>
      </div>
      <div class="form-group">
        <label for="lsl-lr-path">{{ $t('lsl.settings.labrecorder_path') }}</label>
        <input id="lsl-lr-path" v-model="form.labrecorder_path" class="form-control"
               :placeholder="status?.labrecorder?.app || $t('lsl.settings.labrecorder_path_auto')" :disabled="!canChange" />
        <small class="hint">{{ $t('lsl.settings.labrecorder_path_hint') }}</small>
      </div>
      <div class="form-group">
        <label for="lsl-dir">{{ $t('lsl.settings.folder') }}</label>
        <input id="lsl-dir" v-model="form.recording_dir" class="form-control" :placeholder="$t('lsl.settings.folder_default')"
               :disabled="!canChange" />
        <small class="hint">{{ $t('lsl.settings.folder_hint') }}</small>
      </div>
      <label class="check-row">
        <input v-model="form.markers" type="checkbox" :disabled="!canChange" /> {{ $t('lsl.settings.markers') }}
      </label>
      <div v-if="form.markers" class="form-group">
        <label for="lsl-marker-name">{{ $t('lsl.settings.marker_name') }}</label>
        <input id="lsl-marker-name" v-model="form.marker_stream_name" class="form-control" :disabled="!canChange" />
      </div>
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
    <details class="more">
      <summary>{{ $t('lsl.status.title') }}</summary>
      <dl class="facts">
        <dt>LSL</dt>
        <dd>
          <span class="badge" :class="status.available ? 'badge-success' : 'badge-danger'">
            {{ status.available ? $t('lsl.status.available') : $t('lsl.status.not_available') }}
          </span>
          <small v-if="status.available"
                 class="d-block text-muted">pylsl {{ status.versions.pylsl || '?' }} · liblsl {{ status.versions.liblsl || '?' }}</small>
          <small v-else class="d-block text-muted">{{ status.error }}. {{ $t('lsl.status.install_hint') }}</small>
        </dd>
        <dt>{{ $t('lsl.status.mode') }}</dt>
        <dd>
          {{ $t(`lsl.modes.${status.active_mode}`) }}
          <small v-if="status.restart_needed" class="d-block warning-text">
            <AppIcon name="alert" /> {{ $t('lsl.status.restart_needed', { mode: $t(`lsl.modes.${status.mode}`) }) }}
          </small>
          <small v-if="status.cfg_external" class="d-block warning-text">{{ $t('lsl.status.cfg_external', { file: status.cfg_external }) }}</small>
        </dd>
        <dt>{{ $t('lsl.status.markers') }}</dt>
        <dd>
          <template v-if="status.markers.active">
            <AppIcon name="check" tone="ok" />
            {{ status.markers.name }} <small class="text-muted">({{ $t('lsl.status.pushed', { n: status.markers.pushed }) }})</small>
          </template>
          <template v-else>
            {{ $t('lsl.status.markers_off') }} <small v-if="status.markers.error" class="d-block text-muted">{{ status.markers.error }}</small>
          </template>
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
          <template v-else>-</template>
        </dd>
        <dt>{{ $t('lsl.status.computer') }}</dt>
        <dd>{{ status.hostname }} <small class="d-block text-muted">{{ status.lan_addresses.join(', ') || $t('lsl.sources.no_lan') }}</small></dd>
        <dt>{{ $t('lsl.status.folder') }}</dt>
        <dd><code>{{ status.recording_dir }}</code></dd>
      </dl>
    </details>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useAuth } from '@/composables/useAuth'
import { engineError, lslApi } from '@/services/engineApi'
import { parsePeers } from '@/utils/signals/lsl'

const props = defineProps({ status: { type: Object, required: true } })
const emit = defineEmits(['changed'])
const { t } = useI18n()
const auth = useAuth()
const engineControl = computed(() => props.status.control !== false)
const canChange = computed(() => auth.can('biosignals', 'edit') && engineControl.value)

const form = reactive({ mode: 'local', peers: '', labrecorder_host: '127.0.0.1', labrecorder_port: 22345, labrecorder_path: '',
                        recording_dir: '', markers: true, marker_stream_name: 'EEGFramework-Markers', user_cfg: false })
const saving = ref(false)
const settingsError = ref('')
const settingsSaved = ref(false)

watch(() => props.status.settings, (settings, before) => {
  if (!settings || before) return
  Object.assign(form, {
    mode: settings.mode, peers: (settings.known_peers || []).join('\n'),
    labrecorder_host: settings.labrecorder_host, labrecorder_port: settings.labrecorder_port,
    labrecorder_path: settings.labrecorder_path || '', recording_dir: settings.recording_dir || '', markers: settings.markers,
    marker_stream_name: settings.marker_stream_name, user_cfg: settings.user_cfg
  })
}, { immediate: true })

const saveSettings = async () => {
  saving.value = true
  settingsError.value = ''
  settingsSaved.value = false
  try {
    const answer = await lslApi.saveSettings({
      mode: form.mode,
      known_peers: parsePeers(form.peers),
      labrecorder_host: form.labrecorder_host.trim(),
      labrecorder_port: form.labrecorder_port,
      labrecorder_path: form.labrecorder_path.trim(),
      recording_dir: form.recording_dir.trim(),
      markers: form.markers,
      marker_stream_name: form.marker_stream_name.trim(),
      user_cfg: form.user_cfg
    })
    settingsSaved.value = true
    if (answer.written?.user_cfg_error) settingsError.value = answer.written.user_cfg_error
    emit('changed', answer)
  } catch (error) {
    settingsError.value = engineError(error, t('errors.save_failed'))
  } finally {
    saving.value = false
  }
}

const forget = async () => {
  settingsError.value = ''
  try {
    await lslApi.forgetRecording()
    emit('changed', null)
  } catch (error) {
    settingsError.value = engineError(error)
  }
}
</script>

<style scoped>
.mode-choice { border: none; padding: 0; margin: 0 0 var(--space-3); }
.mode-choice legend { font-weight: var(--fw-medium); margin-bottom: var(--space-2); }
.radio-row, .check-row { display: flex; gap: 8px; align-items: flex-start; font-weight: normal; margin-bottom: var(--space-2); cursor: pointer; }
.radio-row input, .check-row input { margin-top: 3px; }
.form-row { display: flex; gap: var(--space-3); flex-wrap: wrap; }
.form-row .grow { flex: 1; min-width: 150px; }
.form-row .port { width: 100px; }
.facts { display: grid; gap: 2px; margin: var(--space-3) 0 0; }
.facts dt { color: var(--text-muted); font-size: var(--fs-sm); margin-top: var(--space-2); }
.facts dd { margin: 0; word-break: break-word; }
.more { margin-top: var(--space-4); padding-top: var(--space-3); border-top: 1px solid var(--border); }
.more summary { cursor: pointer; font-weight: var(--fw-semibold); color: var(--text-2); }
.text-muted { color: var(--text-muted); }
.ml { margin-left: var(--space-2); }
</style>
