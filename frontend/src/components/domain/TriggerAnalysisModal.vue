<template>
  <BaseModal :isOpen="isOpen" :title="$t('views.trigger_analysis.title', { file: recording?.name || '' })" :confirmDiscard="false"
             customClass="large-modal" @close="$emit('close')">
    <p class="intro">{{ $t('views.trigger_analysis.intro') }}</p>

    <form class="settings" @submit.prevent="load">
      <div class="form-group">
        <label for="ta-rate">{{ $t('views.trigger_analysis.sampling_rate') }}</label>
        <input id="ta-rate" v-model.number="samplingRate" type="number" min="1" step="any" class="form-control" />
      </div>
      <div class="form-group">
        <label for="ta-tolerance">{{ $t('views.trigger_analysis.tolerance') }}</label>
        <input id="ta-tolerance" v-model.number="toleranceMs" type="number" min="1" max="5000" class="form-control" />
      </div>
      <button type="submit" class="btn-secondary" :disabled="isLoading">{{ $t('views.trigger_analysis.recalculate') }}</button>
    </form>
    <p v-if="summary && summary.estimated_rate && Math.abs(summary.estimated_rate - summary.sampling_rate) > 2" class="hint warn">
      {{ $t('views.trigger_analysis.rate_hint', { rate: summary.estimated_rate }) }}
    </p>

    <div v-if="isLoading" class="text-muted state">{{ $t('views.trigger_analysis.loading') }}</div>

    <div v-else-if="error" class="dialog-message is-warning" role="alert">
      <div class="dialog-message-icon"><AppIcon name="alert" :size="28" /></div>
      <div class="dialog-message-text">
        <p class="m-0">{{ error.text }}</p>
        <p v-if="error.columns" class="columns">{{ $t('views.trigger_analysis.columns_found') }} {{ error.columns.join(', ') }}</p>
      </div>
    </div>

    <template v-else-if="summary">
      <div class="verdict" :class="`verdict-${state}`" role="status">{{ $t(`views.trigger_analysis.verdict_${state}`) }}</div>

      <dl class="summary-grid">
        <div><dt>{{ $t('views.trigger_analysis.found') }}</dt><dd>{{ summary.matched }} / {{ summary.log_sent }}</dd></div>
        <div><dt>{{ $t('views.trigger_analysis.missing') }}</dt><dd :class="{ bad: summary.missing }">{{ summary.missing }}</dd></div>
        <div><dt>{{ $t('views.trigger_analysis.extra') }}</dt><dd :class="{ bad: summary.extra }">{{ summary.extra }}</dd></div>
        <div><dt>{{ $t('views.trigger_analysis.not_sent') }}</dt><dd>{{ summary.not_sent }}</dd></div>
        <div>
          <dt>{{ $t('views.trigger_analysis.deviation') }}</dt><dd>{{ ms(summary.deviation_mean_ms) }} / {{ ms(summary.deviation_max_ms) }}</dd>
        </div>
        <div><dt>{{ $t('views.trigger_analysis.drift') }}</dt><dd>{{ summary.drift_ppm ?? '-' }} ppm</dd></div>
        <div><dt>{{ $t('views.trigger_analysis.file_start') }}</dt><dd>{{ summary.file_start ? formatDate(summary.file_start) : '-' }}</dd></div>
        <div>
          <dt>
            {{ $t('views.trigger_analysis.file_info') }}
          </dt><dd>{{ formatFileTime(summary.duration_s) }} · {{ summary.file_triggers }} {{ $t('views.trigger_analysis.triggers') }}</dd>
        </div>
      </dl>
      <p v-if="summary.unclear" class="hint warn">{{ $t('views.trigger_analysis.unclear', summary.unclear) }}</p>
      <p class="hint">{{ $t('views.trigger_analysis.resolution_hint', { ms: summary.sample_ms }) }}</p>

      <div class="table-tools">
        <label class="checkbox-label only-problems">
          <input v-model="onlyProblems" type="checkbox" /> {{ $t('views.trigger_analysis.only_problems') }}
        </label>
        <button type="button" class="btn-secondary" :disabled="isDownloading" @click="download">
          {{ $t('views.trigger_analysis.download') }}
        </button>
      </div>

      <div class="table-wrap">
        <table class="report-table">
          <thead>
            <tr>
              <th>{{ $t('views.trigger_analysis.col_time') }}</th>
              <th>{{ $t('views.trigger_analysis.col_value') }}</th>
              <th>{{ $t('views.trigger_analysis.col_result') }}</th>
              <th>{{ $t('views.trigger_analysis.col_deviation') }}</th>
              <th>{{ $t('views.trigger_analysis.col_stimulus') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="!rows.length"><td colspan="5" class="text-muted">{{ $t('common.no_data') }}</td></tr>
            <tr v-for="(row, i) in rows" :key="i">
              <td class="mono">
                {{ formatFileTime(row.file_time_s) }}<span v-if="row.result === 'missing' || row.result === 'not_sent'"
                                    class="expected"> ({{ $t('views.trigger_analysis.expected') }})</span>
              </td>
              <td class="mono">{{ row.trigger_value }}</td>
              <td><span class="badge" :class="badgeClass(row.result)">{{ $t(`views.trigger_analysis.result_${row.result}`) }}</span></td>
              <td class="mono">
                {{ row.deviation_ms === null || row.deviation_ms === undefined ? '-' : `${row.deviation_ms > 0 ? '+' : ''}${row.deviation_ms} ms` }}
              </td>
              <td>
                <span v-if="row.sequence">{{ row.playlist || '-' }} · #{{ row.sequence }}</span>
                <span v-if="row.message" class="message">{{ row.message }}</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
  </BaseModal>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import BaseModal from '@/components/ui/BaseModal.vue'
import { useFormatters } from '@/composables/useFormatters'
import { formatFileTime, verdict, visibleRows } from '@/utils/triggerAnalysis'
import { downloadBlob } from '@/utils/files'
import { latestOnly } from '@/utils/latest'

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  recording: { type: Object, default: null }
})
defineEmits(['close'])

const { t, te } = useI18n()
const { formatDate } = useFormatters()

const samplingRate = ref(null)
const toleranceMs = ref(100)
const isLoading = ref(false)
const isDownloading = ref(false)
const error = ref(null)
const result = ref(null)
const onlyProblems = ref(false)

const summary = computed(() => result.value?.summary || null)
const state = computed(() => verdict(summary.value))
const rows = computed(() => visibleRows(result.value?.rows, onlyProblems.value))

const params = () => ({ sampling_rate: samplingRate.value || undefined, tolerance_ms: toleranceMs.value || undefined })
const ms = (value) => (value === null || value === undefined ? '-' : `${value} ms`)
const badgeClass = (response) => ({ ok: 'badge-success', missing: 'badge-danger', extra: 'badge-warning', not_sent: '' }[response] || '')

const ask = latestOnly()
const load = async () => {
  const isLatest = ask()
  if (!props.recording) return
  isLoading.value = true
  error.value = null
  try {
    const response = await api.get(`recordings/${props.recording.id}/trigger-analysis/`, { params: params(), timeout: 120000 })
    if (!isLatest()) return
    result.value = response.data
    samplingRate.value = response.data.summary?.sampling_rate ?? samplingRate.value
  } catch (problem) {
    if (!isLatest()) return
    const data = problem.response?.data
    result.value = null
    if (data?.error_code) {
      const key = `views.trigger_analysis.error_${String(data.error_code).toLowerCase()}`
      error.value = { text: te(key) ? t(key) : (data.detail || t('common.error')), columns: data.columns || null }
    } else {
      error.value = { text: t('common.error_loading') }
    }
  } finally {
    if (isLatest()) isLoading.value = false
  }
}

const download = async () => {
  isDownloading.value = true
  try {
    const response = await api.get(`recordings/${props.recording.id}/trigger-analysis/`, {
      params: { ...params(), download: 1 }, responseType: 'blob', timeout: 120000
    })
    downloadBlob(response.data, `trigger_analysis_${(props.recording.name || 'recording').replace(/\.[^.]+$/, '')}.csv`)
  } catch (problem) {
    reportApiError(problem)
  } finally {
    isDownloading.value = false
  }
}

watch(() => [props.isOpen, props.recording?.id], ([open]) => {
  if (open) {
    onlyProblems.value = false
    samplingRate.value = null
    load()
  }
}, { immediate: true })
</script>

<style scoped>
.intro { color: var(--text-2); font-size: var(--fs-sm); margin: 0 0 var(--space-4); }
.settings { display: flex; align-items: flex-end; gap: var(--space-3); flex-wrap: wrap; }
.settings .form-group { margin-bottom: 0; width: 170px; }
.hint { font-size: var(--fs-xs); color: var(--text-muted); margin: var(--space-2) 0 0; }
.hint.warn { color: var(--warning-text, var(--danger-text)); }
.state { padding: var(--space-4) 0; }
.columns { font-size: var(--fs-sm); margin-top: var(--space-2); word-break: break-word; }
.verdict { margin: var(--space-4) 0 var(--space-3); padding: 10px 14px; border-radius: var(--radius); font-weight: var(--fw-semibold); }
.verdict-ok { background: var(--success-subtle, var(--surface-2)); color: var(--success-text); }
.verdict-problems, .verdict-unaligned { background: var(--warning-subtle); color: var(--danger-text); }
.verdict-empty { background: var(--surface-2); color: var(--text-muted); }
.summary-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: var(--space-3); margin: 0; }
.summary-grid dt { font-size: var(--fs-xs); color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.04em; }
.summary-grid dd { margin: 2px 0 0; font-weight: var(--fw-semibold); font-variant-numeric: tabular-nums; }
.summary-grid dd.bad { color: var(--danger-text); }
.table-tools { display: flex; justify-content: space-between; align-items: center; margin: var(--space-4) 0 var(--space-2); gap: var(--space-3); }
.only-problems { display: flex; align-items: center; gap: 6px; font-weight: normal; cursor: pointer; }
.table-wrap { max-height: 45vh; overflow-y: auto; }
.mono { font-variant-numeric: tabular-nums; white-space: nowrap; }
.expected { color: var(--text-muted); font-size: var(--fs-xs); }
.message { display: block; font-size: var(--fs-xs); color: var(--text-muted); }
</style>
