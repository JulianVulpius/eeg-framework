<template>
  <div class="report-display">
    <div class="card meta-card">
      <div class="meta-grid">
        <div><label>{{ $t('views.report.session_id') }}</label><div class="val">{{ report.session_id }}</div></div>
        <div><label>{{ $t('views.report.event') }}</label><div class="val">{{ report.event_name }}</div></div>
        <div v-if="report.page_group_name">
          <label>{{ $t('views.report.page_group') }}</label>
          <div class="val">
            {{ report.phase_order ? `${report.phase_order}. ` : '' }}{{ report.page_group_name }}
            <span v-if="report.event_group_name" class="group-name">· {{ report.event_group_name }}</span>
          </div>
        </div>
        <div><label>{{ $t('views.report.subject') }}</label><div class="val">{{ report.subject_identifier }}</div></div>
        <div><label>{{ $t('common.date') }}</label><div class="val">{{ formatDate(report.start_time) }}</div></div>
        <div v-if="report.location_name"><label>{{ $t('views.report.location') }}</label><div class="val">{{ report.location_name }}</div></div>
        <div v-if="report.performed_by"><label>{{ $t('views.history.performed_by') }}</label><div class="val">{{ report.performed_by }}</div></div>
        <div v-if="report.subject_entry">
          <label>{{ $t('views.report.entry') }}</label>
          <div class="val"><AppIcon name="signature" /> {{ $t('views.report.entry_subject') }}</div>
          <button
            v-if="report.subject_has_account && canNotify" type="button" class="trigger-check"
            :disabled="notifying" :title="report.subject_has_email ? '' : $t('mail.no_address_hint')" @click="notifySubject"
          ><AppIcon name="mail" /> {{ $t('mail.notify_subject_again') }}</button>
        </div>
        <div v-if="report.take_home">
          <label>{{ $t('views.report.take_home') }}</label>
          <div class="val"><AppIcon name="mail" /> {{ takeHomeText(report.take_home) }}</div>
        </div>
        <div v-if="report.snapshot_captured_at">
          <label>{{ $t('views.report.content_version') }}</label>
          <div class="val" :title="$t('views.report.content_version_hint')">{{ formatDate(report.snapshot_captured_at) }}</div>
        </div>
      </div>
      <div v-if="report.notes" class="report-notes">
        <label>{{ $t('views.history.notes') }}</label>
        <div class="val">{{ report.notes }}</div>
      </div>
    </div>

    <div v-if="isEmpty" class="card empty-state">
       {{ $t('views.report.no_data') }}
    </div>

    <div v-if="report.documents?.length" class="card group-card">
      <h3><AppIcon name="file" /> {{ $t('views.report.documents_title') }}</h3>
      <div class="table-scroll">
        <table class="report-table">
          <thead>
            <tr>
              <th class="col-30">{{ $t('views.report.document') }}</th>
              <th class="col-40">{{ $t('views.report.document_confirmation') }}</th>
              <th class="col-30">{{ $t('views.report.document_by') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="doc in report.documents" :key="`${doc.component_id}:${doc.repeat}`">
              <td>
                <strong>{{ doc.document_name || '-' }}</strong><small v-if="doc.component_name"
                                    class="d-block text-2">{{ doc.component_name }}</small>
              </td>
              <td>
                <span v-if="doc.confirmed_at" class="badge badge-success"><AppIcon name="check" /> {{ formatDate(doc.confirmed_at) }}</span>
                <span v-else-if="doc.require_confirm" class="badge badge-warning">{{ $t('views.report.document_not_confirmed') }}</span>
                <span v-else class="text-2">{{ $t('views.report.document_shown_only') }}</span>
              </td>
              <td>
                <template v-if="doc.confirmed_at">
                  {{ doc.confirmed_by || '-' }}<small v-if="doc.by_subject"
                                      class="d-block text-2">{{ $t('views.report.document_by_subject') }}</small>
                </template>
                <span v-else>-</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div v-if="report.devices?.length" class="card group-card">
      <h3><AppIcon name="plug" /> {{ $t('views.report.devices_title') }}</h3>
      <div class="table-scroll">
        <table class="report-table">
          <thead>
            <tr>
              <th class="col-20">{{ $t('views.report.device') }}</th>
              <th class="col-15">{{ $t('views.report.device_set_up') }}</th>
              <th class="col-25">{{ $t('views.report.device_channels') }}</th>
              <th class="col-30">{{ $t('views.report.device_settings') }}</th>
              <th class="col-10">{{ $t('views.report.device_recordings') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="device in report.devices" :key="device.id">
              <td><strong>{{ device.name }}</strong></td>
              <td>{{ formatDate(device.set_up_at) }}</td>
              <td>
                <span v-if="!Object.keys(device.channel_status_counts).length" class="text-muted">-</span>
                <span v-for="(count, status) in device.channel_status_counts" :key="status" class="badge channel-badge"
                      :class="status === 'GOOD' ? 'badge-success' : 'badge-warning'">
                  {{ count }} × {{ channelStatusLabel(status) }}
                </span>
                <span v-if="device.problem_channels.length" class="device-problems">{{ device.problem_channels.join(', ') }}</span>
              </td>
              <td>
                <span v-if="!device.settings.length" class="text-muted">-</span>
                <ul v-else class="settings-list">
                  <li v-for="setting in device.settings" :key="setting.question">
                    {{ setting.question }}: <strong>{{ formatAnswer(setting) }}</strong>
                  </li>
                </ul>
              </td>
              <td>{{ device.recording_count }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div v-if="report.uploaded_files?.length" class="card group-card">
      <h3><AppIcon name="folder" /> {{ $t('views.report.files_title') }}</h3>
      <div class="table-scroll">
        <table class="report-table">
          <thead>
            <tr>
              <th class="col-15">{{ $t('views.report.file_slot') }}</th>
              <th class="col-15">{{ $t('views.report.file_type') }}</th>
              <th class="col-20">{{ $t('views.report.file_name') }}</th>
              <th class="col-15">{{ $t('views.report.device') }}</th>
              <th class="col-20">{{ $t('common.description') }}</th>
            </tr>
          </thead>
          <tbody>
            <template v-for="(file, idx) in report.uploaded_files" :key="idx">
            <tr>
              <td>{{ file.slot || '-' }}</td>
              <td>
                <span class="badge">{{ $t(`views.runner.upload_type_${FILE_TYPES[file.recording_type]}`) }}</span>
                <span v-if="file.category" class="file-category">
                  {{ file.category }}
                </span>
              </td>
              <td>
                <a v-if="file.url" :href="getAbsoluteUrl(file.url)" target="_blank" class="file-name">{{ file.name || file.url.split('/').pop() }}</a>
                <strong v-else>{{ file.name || '-' }}</strong>
                <button
                  v-if="file.url && isAnalysable(file.name)"
                  type="button" class="btn-link trigger-check"
                  :aria-label="`${$t('views.trigger_analysis.button')}: ${file.name}`"
                  @click="analysisFile = file"
                ><AppIcon name="flag" /> {{ $t('views.trigger_analysis.button') }}</button>
              </td>
              <td>{{ file.device || '-' }}</td>
              <td>{{ file.description || '-' }}</td>
            </tr>
            <tr v-if="file.lsl" class="lsl-row">
              <td colspan="5">
                <p v-if="file.lsl.error" class="lsl-error">{{ $t('lsl.report.unreadable') }}: {{ file.lsl.error }}</p>
                <template v-else>
                  <span v-for="entry in file.lsl.streams" :key="entry.name + entry.type" class="stream-chip">
                    {{ streamLabel(entry, $t('lsl.irregular')) }} ·
                    {{ entry.marker_count != null ? $t('lsl.markers_n', { n: entry.marker_count }) : $t('lsl.samples_n', { n: entry.sample_count }) }}
                  </span>
                  <LslTriggerCheck :check="file.lsl.trigger_check" />
                  <small v-for="warning in file.lsl.warnings" :key="warning" class="lsl-warning"><AppIcon name="alert" /> {{ warning }}</small>
                  <button
                    v-if="hasValues(file)" type="button" class="trigger-check"
                    :aria-label="`${$t('lsl.viewer.button')}: ${file.name}`" @click="viewerFile = file"
                  ><AppIcon name="search" /> {{ $t('lsl.viewer.button') }}</button>
                </template>
              </td>
            </tr>
            </template>
          </tbody>
        </table>
      </div>
    </div>

    <div v-if="report.presentation_runs?.length" class="card group-card">
      <h3>{{ $t('views.report.runs_title') }}</h3>
      <div class="table-scroll">
        <table class="report-table">
          <thead>
            <tr>
              <th class="col-25">{{ $t('views.report.run_playlist') }}</th>
              <th class="col-25">{{ $t('views.report.run_time') }}</th>
              <th class="col-15">{{ $t('common.status') }}</th>
              <th class="col-20">{{ $t('views.report.run_triggers') }}</th>
              <th class="col-15">{{ $t('views.report.file_link') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="run in report.presentation_runs" :key="run.id">
              <td>
                <strong>{{ run.playlist_name || '-' }}</strong>
                <small v-if="run.place" class="d-block text-2">{{ run.place }}</small>
                <small v-if="run.changes?.length" class="d-block run-changed" data-testid="run-changes">
                  <AppIcon name="alert" :size="13" />
                  {{ $t('views.report.run_changed',
                    { changes: run.changes.map(changeText).join(', ') }) }}
                </small>
                <details v-if="run.shuffled" class="run-order">
                  <summary>{{ $t('views.report.run_shuffled') }}</summary>
                  {{ run.order.join(', ') }}
                </details>
              </td>
              <td>{{ formatPeriod(run.started_at, run.ended_at) }}</td>
              <td><span class="badge" :class="RUN_BADGES[run.status] || 'badge-warning'">{{ $t(`views.report.run_states.${run.status}`) }}</span></td>
              <td>
                {{ run.trigger_count }}
                <span v-if="run.problem_count > 0" class="run-problems">({{ $t('views.report.run_problems', { count: run.problem_count }) }})</span>
              </td>
              <td><a :href="getAbsoluteUrl(run.export_url)" target="_blank" class="run-link">CSV</a></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div v-if="report.biosignals?.length" class="card group-card">
      <h3><AppIcon name="heart" /> {{ $t('views.biosignal.report_title') }}</h3>
      <section v-for="stream in report.biosignals" :key="stream.id" class="biosignal-stream">
        <div class="stream-head">
          <strong>{{ modalityName(stream.modality, $t) }}</strong>
          <span v-if="stream.source" class="text-2"> · {{ stream.source }}</span>
          <span v-if="stream.device" class="text-2"> · {{ stream.device }}</span>
          <span class="stream-time">{{ formatPeriod(stream.started_at, stream.ended_at) }}</span>
        </div>
        <div class="stream-stats">
          <span>{{ $t('views.biosignal.stat_samples') }}: <strong>{{ stream.summary.count }}</strong></span>
          <span v-if="stream.summary.duration_s !== null">
            {{ $t('views.biosignal.stat_duration') }}: <strong>{{ formatElapsed(stream.summary.duration_s) }}</strong>
          </span>
          <span v-if="stream.summary.mean !== null">
            {{ $t('views.biosignal.stat_mean') }}: <strong>{{ shownNumber(stream.summary.mean) }} {{ stream.unit }}</strong>
          </span>
          <span v-if="stream.summary.min !== null">
            {{ $t('views.biosignal.stat_range') }}:
            <strong>{{ $t('common.range', { from: shownNumber(stream.summary.min), to: shownNumber(stream.summary.max) }) }}
              {{ stream.unit }}</strong>
          </span>
        </div>
        <p v-if="stream.notes" class="stream-notes">{{ stream.notes }}</p>
        <BiosignalChart v-if="stream.summary.count > 0" :stream="stream" />
      </section>
    </div>

    <div v-for="(group, idx) in report.metadata_groups" :key="idx" class="card group-card">
      <h3>{{ group.group_name }}</h3>
      <p v-if="group.entered_by" class="entered-by">
        {{ group.entered_by_subject ? $t('views.report.entered_by_subject', { name: group.entered_by })
          : $t('views.report.entered_by', { name: group.entered_by }) }}
      </p>
      <div class="table-scroll">
        <table class="report-table">
          <thead>
            <tr>
              <th class="col-50">{{ $t('views.report.question') }}</th>
              <th class="col-50">{{ $t('views.report.answer') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(ans, aIdx) in group.answers" :key="aIdx">
              <td>{{ ans.question }}</td>
              <td>
                <span v-if="ans.type === 'BOOLEAN' && ans.answer" class="badge" :class="ans.answer === 'true' ? 'badge-yes' : 'badge-no'">
                  {{ ans.answer === 'true' ? $t('common.yes') : $t('common.no') }}
                </span>
                <span v-else><strong>{{ formatAnswer(ans) }}</strong></span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <TriggerAnalysisModal :isOpen="!!analysisFile" :recording="analysisFile" @close="analysisFile = null" />
    <XdfViewerModal :isOpen="!!viewerFile" :recording="viewerFile" @close="viewerFile = null" />
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import { modalityName } from '@/utils/signals/modalities'
import { useFormatters } from '@/composables/useFormatters'
import { formatAnswer as formatAnswerValue } from '@/utils/forms/metadataValues'
import { shownNumber } from '@/utils/numberText'
import { formatElapsed } from '@/utils/signals/biosignal'
import BiosignalChart from '@/components/domain/signals/BiosignalChart.vue'
import TriggerAnalysisModal from '@/components/domain/triggers/TriggerAnalysisModal.vue'
import { isAnalysable } from '@/utils/analysis/triggerAnalysis'
import { streamLabel } from '@/utils/signals/lsl'
import LslTriggerCheck from '@/components/domain/signals/LslTriggerCheck.vue'
import XdfViewerModal from '@/components/domain/signals/XdfViewerModal.vue'
import { numericStreams } from '@/utils/signals/xdfViewer'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useToast } from '@/composables/useToast'
import { mailStatusText, mailToastType } from '@/utils/system/mail'

const props = defineProps({
  report: { type: Object, required: true }
})

const { formatDate, formatPeriod, getAbsoluteUrl } = useFormatters()
const RUN_BADGES = { COMPLETED: 'badge-success', RUNNING: 'badge-accent' }
const analysisFile = ref(null)
const viewerFile = ref(null)
const hasValues = (file) => numericStreams(file.lsl?.streams).length > 0

const FILE_TYPES = { EEG: 'eeg', HEART_RATE: 'hr', LSL: 'lsl', GENERIC: 'generic' }
const PARTS = ['metadata_groups', 'uploaded_files', 'presentation_runs', 'devices', 'biosignals', 'documents']
const isEmpty = computed(() => !PARTS.some(part => props.report[part]?.length))
const { t, te, locale } = useI18n()

const takeHomeText = ({ created_at: created, imported_at: imported, answered_at: answered }) => (imported
  ? t('views.report.take_home_answered', { date: formatDate(answered || imported) })
  : t('views.report.take_home_waiting', { date: formatDate(created) }))
const changeText = (change) => t(`presentation_flow.change_${change.name}`, {
  state: t(change.used === true ? 'presentation_flow.on' : 'presentation_flow.off'), planned: shownNumber(change.planned),
  used: shownNumber(change.used)
})
const channelStatusLabel = (status) => {
  const key = `views.runner.status_${String(status).toLowerCase()}`
  return te(key) ? t(key) : status
}

const auth = useAuth()
const { showToast } = useToast()
const notifying = ref(false)
const canNotify = auth.canSomewhere('sessions', 'edit')
const notifySubject = async () => {
  notifying.value = true
  try {
    const response = await api.post(`sessions/${props.report.session_id}/notify-subject/`, null, { hideToast: true })
    showToast(mailStatusText(response.data.mail, t), mailToastType(response.data.mail))
  } catch (error) {
    reportApiError(error)
  } finally {
    notifying.value = false
  }
}

const formatAnswer = (answer) => formatAnswerValue(answer.type, answer.answer, t, null, locale.value)
</script>

<style scoped>
.report-display { margin-bottom: 40px; }
.report-display > .empty-state { margin-top: -10px; }
.group-name { color: var(--text-muted); }
.file-category { display: block; margin-top: 4px; font-size: var(--fs-xs); color: var(--text-muted); }
.text-2 { color: var(--text-2); }
.run-problems { color: var(--danger-text); font-size: var(--fs-sm); }
.trigger-check { display: block; background: none; border: none; padding: 0; margin-top: 4px; color: var(--accent-text); cursor: pointer;
  font-size: var(--fs-sm); }
.trigger-check:hover { text-decoration: underline; }
.run-changed { color: var(--warning-text); }
.run-order { font-size: var(--fs-sm); color: var(--text-2); }
.run-order summary { cursor: pointer; }
.run-link { color: var(--accent-text); text-decoration: none; font-size: var(--fs-base); }
.report-notes { margin-top: var(--space-4); }
.report-notes label { display: block; font-size: var(--fs-xs); color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.04em;
  margin-bottom: 4px; }
.report-notes .val { white-space: pre-wrap; color: var(--text); }
.channel-badge { margin: 0 4px 4px 0; display: inline-block; }
.device-problems { display: block; font-size: var(--fs-xs); color: var(--text-muted); margin-top: 2px; }
.biosignal-stream + .biosignal-stream { margin-top: var(--space-5); padding-top: var(--space-4); border-top: 1px solid var(--border); }
.stream-head { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px; }
.stream-head .text-2 { color: var(--text-2); }
.stream-time { margin-left: auto; font-size: var(--fs-sm); color: var(--text-muted); }
.stream-stats { display: flex; flex-wrap: wrap; gap: var(--space-4); font-size: var(--fs-sm); margin: var(--space-2) 0 var(--space-3); }
.stream-notes { font-size: var(--fs-sm); color: var(--text-2); white-space: pre-wrap; margin: 0 0 var(--space-3); }
.settings-list { margin: 0; padding-left: var(--space-4); font-size: var(--fs-sm); line-height: 1.5; }
.entered-by { margin: -6px 0 var(--space-2); color: var(--text-muted); font-size: var(--fs-xs); }
.lsl-row td { background: var(--surface-2); font-size: var(--fs-sm); }
.stream-chip { display: inline-block; font-size: var(--fs-xs); background: var(--surface); border: 1px solid var(--border);
  border-radius: var(--radius); padding: 2px 8px; margin: 0 6px 4px 0; }
.lsl-warning { display: block; color: var(--warning-text); font-size: var(--fs-xs); }
.lsl-error { color: var(--danger-text); margin: 0; }
@media print {
  .report-table .badge { white-space: normal; }
  .file-name { overflow-wrap: anywhere; }
}
</style>
