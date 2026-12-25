<template>
  <div class="recording-source">
    <div class="form-columns">
      <div class="form-group flex-2">
        <label :for="`rec-addon-${step.id}`">{{ $t('builder.recording.which') }}</label>
        <select :id="`rec-addon-${step.id}`" v-model="step.addon" class="form-control" data-testid="recording-addon">
          <option value="">{{ $t('actions.select') }}</option>
          <option v-for="entry in addons" :key="entry.id" :value="String(entry.id)">{{ entry.name }}</option>
        </select>
      </div>
      <div class="form-group flex-2">
        <label :for="`rec-event-${step.id}`">{{ $t('analysis.study') }}</label>
        <select :id="`rec-event-${step.id}`" :value="step.sample ? SAMPLE : step.event" class="form-control" data-testid="recording-study"
                @change="chooseStudy($event.target.value)">
          <option value="">{{ $t('analysis.choose_study') }}</option>
          <option :value="SAMPLE">{{ $t('builder.recording.sample') }}</option>
          <option v-for="event in events" :key="event.id" :value="String(event.id)">
            {{ event.name }}{{ event.is_practice ? ` (${$t('tour.practice_badge')})` : '' }}
          </option>
        </select>
      </div>
      <template v-if="!step.sample">
        <div class="form-group">
          <label :for="`rec-group-${step.id}`">{{ $t('analysis.group') }}</label>
          <select :id="`rec-group-${step.id}`" v-model="step.group" class="form-control" :disabled="!step.event">
            <option value="">{{ $t('analysis.all_groups') }}</option>
            <option v-for="group in groups" :key="group.id" :value="String(group.id)">{{ group.name }}</option>
          </select>
        </div>
        <div class="form-group">
          <label :for="`rec-phase-${step.id}`">{{ $t('analysis.phase') }}</label>
          <select :id="`rec-phase-${step.id}`" v-model="step.page_group" class="form-control" :disabled="!step.event">
            <option value="">{{ $t('analysis.all_phases') }}</option>
            <option v-for="phase in phases" :key="phase.id" :value="String(phase.id)">{{ phase.name }}</option>
          </select>
        </div>
      </template>
    </div>

    <div v-if="!addons.length" class="no-addon" data-testid="recording-no-addon">
      <p class="hint-text m-0">{{ $t('builder.recording.none') }}</p>
      <button v-for="example in examples" :key="example.key" type="button" class="btn-secondary btn-sm" :data-example="example.key"
              @click="$emit('install', example.key)"><AppIcon name="plus" :size="14" /> {{ example.name }}</button>
      <router-link to="/sessions/analysis/builder#addons">{{ $t('builder.addons.manage') }}</router-link>
    </div>

    <template v-if="addon">
      <p v-if="addon.description" class="hint-text m-0">{{ addon.description }}</p>
      <AddonSettingsForm :manifest="addon.manifest" :modelValue="step.settings" :markers="offer.markers" :channels="offer.channels"
                         :idPrefix="`rec-set-${step.id}`" @update:modelValue="value => (step.settings = value)" />

      <p v-if="offer.loading" class="loading-state m-0">{{ $t('builder.recording.searching') }}</p>
      <p v-else-if="offer.error" class="error-text m-0" role="alert">{{ offer.error }}</p>
      <p v-else-if="step.event && !step.sample && !offer.recordings.length" class="hint-text warning-text m-0" data-testid="recording-none-found">
        {{ $t(`builder.recording.not_found.${signal}`) }}
      </p>
      <details v-if="offer.recordings.length && !step.sample" class="found" data-testid="recording-found">
        <summary>{{ $t('builder.recording.found', { n: offer.recordings.length }, offer.recordings.length) }}</summary>
        <ul>
          <li v-for="entry in offer.recordings.slice(0, 100)" :key="entry.key">
            {{ entryLabel(entry) }} · {{ entry.file }} · {{ length(entry.duration_s) }}
          </li>
        </ul>
        <p v-if="offer.truncated" class="hint-text m-0">{{ $t('builder.recording.truncated', { n: offer.recordings.length }) }}</p>
      </details>

      <div class="run-line">
        <button v-if="!busy" type="button" class="btn-primary" :disabled="!offer.recordings.length || offer.loading" data-testid="recording-run"
                @click="run">
          <AppIcon :name="step.data ? 'refresh' : 'play'" /> {{ $t(step.data ? 'builder.recording.run_again' : 'builder.recording.run') }}
        </button>
        <button v-else type="button" class="btn-secondary" data-testid="recording-stop" @click="stop">
          <AppIcon name="stop" /> {{ $t('builder.recording.stop') }}
        </button>
        <template v-if="busy">
          <progress class="run-progress" :max="progress.total" :value="progress.index"
                    :aria-label="$t('builder.recording.progress_label')"></progress>
          <span class="hint-text" role="status" data-testid="recording-progress">{{ progressText }}</span>
        </template>
        <span v-else-if="step.data && changed" class="hint-text warning-text" data-testid="recording-changed">
          {{ $t('builder.recording.changed') }}
        </span>
      </div>

      <template v-if="error">
        <p class="error-text m-0" role="alert" data-testid="recording-error"><AppIcon name="alert" /> {{ errorText(error) }}</p>
        <PythonPackCard v-if="error.code === 'python_missing'" @ready="error = null" />
      </template>

      <template v-if="step.data && step.run && !busy">
        <p class="hint-text m-0" data-testid="recording-provenance">{{ provenance }}</p>
        <details v-if="step.run.failed?.length" class="found warning-text" data-testid="recording-failed">
          <summary>{{ $t('builder.recording.failed', { n: step.run.failed.length }, step.run.failed.length) }}</summary>
          <ul><li v-for="entry in step.run.failed" :key="entry.label">{{ entry.label }}: {{ errorText(entry.error) }}</li></ul>
        </details>
        <div v-if="step.data.tables?.length > 1" class="form-group table-choice">
          <label :for="`rec-table-${step.id}`">{{ $t('builder.recording.table') }}</label>
          <select :id="`rec-table-${step.id}`" v-model="step.table" class="form-control" data-testid="recording-table">
            <option v-for="(table, index) in step.data.tables" :key="table.name" :value="table.name">
              {{ table.name || $t('builder.recording.main_table', { n: index + 1 }) }}
            </option>
          </select>
        </div>
      </template>
    </template>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import AddonSettingsForm from '@/components/domain/AddonSettingsForm.vue'
import PythonPackCard from '@/components/domain/PythonPackCard.vue'
import api, { apiErrorMessage } from '@/services/api'
import { addonSettings } from '@/utils/analysisAddons'
import { entryLabel, provenanceOf, runRecordings } from '@/utils/recordingRun'
import { encodeRecording, fittingSettings, markerNames, sampleEntry } from '@/utils/sampleRecording'

const SAMPLE = 'sample'

const props = defineProps({
  step: { type: Object, required: true },
  addons: { type: Array, default: () => [] },
  examples: { type: Array, default: () => [] },
  events: { type: Array, default: () => [] },
  groups: { type: Array, default: () => [] },
  phases: { type: Array, default: () => [] },
  errorText: { type: Function, required: true }
})
const emit = defineEmits(['install', 'result'])
const { t, locale } = useI18n()

const step = props.step
const addon = computed(() => props.addons.find(entry => String(entry.id) === String(step.addon)) || null)
const signal = computed(() => addon.value?.manifest?.signal || 'any')

const offer = reactive({ recordings: [], markers: [], channels: [], loading: false, error: '', truncated: false })
const wanted = computed(() =>
  JSON.stringify([addon.value ? signal.value : '', step.sample ? SAMPLE : step.event, step.group, step.page_group, locale.value])
)
const fit = (choose) => {
  const next = fittingSettings(addon.value.manifest, step.settings, offer, choose)
  if (JSON.stringify(next) !== JSON.stringify(step.settings || {})) step.settings = next
}
const search = async () => {
  Object.assign(offer, { recordings: [], markers: [], channels: [], error: '', loading: false, truncated: false })
  if (!addon.value) return
  if (step.sample) {
    const entry = sampleEntry(signal.value, locale.value)
    Object.assign(offer, { recordings: [entry], markers: markerNames(entry.recording.markers), channels: entry.channels })
    fit(true)
    return
  }
  if (!step.event) return
  offer.loading = true
  const key = wanted.value
  try {
    const params = {
      event: step.event,
      signal: signal.value,
      ...(step.group ? { group: step.group } : {}),
      ...(step.page_group ? { page_group: step.page_group } : {})
    }
    const { data } = await api.get('analysis/recordings/', { params, timeout: 0, hideToast: true })
    if (key === wanted.value)
      Object.assign(offer, { recordings: data.recordings, markers: data.markers, channels: data.channels, truncated: data.truncated })
    if (key === wanted.value) fit(false)
  } catch (problem) {
    if (key === wanted.value) offer.error = t('builder.errors.source_failed', { message: apiErrorMessage(problem, t('common.error')) })
  } finally {
    if (key === wanted.value) offer.loading = false
  }
}
watch(wanted, search, { immediate: true })

const chooseStudy = (value) => {
  step.sample = value === SAMPLE
  step.event = step.sample ? '' : value
  step.group = ''
  step.page_group = ''
}

const busy = ref(false)
const error = ref(null)
const progress = reactive({ index: 0, total: 1, label: '', step: '', done: 0, bytes: 0 })
const progressText = computed(() => {
  if (progress.step === 'files')
    return t('builder.python.loading_files', { done: Math.round(progress.done / 1e6), total: Math.round(progress.bytes / 1e6) })
  if (progress.step === 'start' || progress.step === 'libraries') return t(`builder.python.${progress.step}`)
  return t('builder.recording.progress', { n: progress.index + 1, total: progress.total, name: progress.label })
})

const using = () => ({
  addon: String(step.addon), checksum: addon.value?.checksum || '', event: step.sample ? SAMPLE : step.event,
  group: step.group, page_group: step.page_group, settings: { ...(step.settings || {}) }
})
const changed = computed(() => JSON.stringify(using()) !== JSON.stringify(step.run?.from || {}))

let abort = null
const stop = () => abort?.abort()
const refusal = (problem) => {
  try {
    return JSON.parse(new TextDecoder().decode(problem.response.data)).detail
  } catch {
    return problem.message
  }
}
const load = async (entry) => {
  if (entry.sample) return encodeRecording(entry.recording)
  try {
    return (await api.get(`analysis/recordings/${entry.key}/`, { responseType: 'arraybuffer', timeout: 0, hideToast: true })).data
  } catch (problem) {
    throw new Error(refusal(problem), { cause: problem })
  }
}
const run = async () => {
  const { settings, missing } = addonSettings(addon.value.manifest, step.settings, null)
  if (missing.length) {
    error.value = { code: 'addon_choose', params: { names: missing.join(', ') } }
    return
  }
  busy.value = true
  error.value = null
  abort = new AbortController()
  Object.assign(progress, { index: 0, total: offer.recordings.length, label: entryLabel(offer.recordings[0]), step: '', done: 0, bytes: 0 })
  const from = using()
  try {
    const answer = await runRecordings({
      addon: addon.value,
      settings,
      language: locale.value,
      entries: [...offer.recordings],
      load,
      t,
      signal: abort.signal,
      onProgress: (state) => Object.assign(progress, state),
      onStatus: ({ step: now, done = 0, total = 0 }) => Object.assign(progress, { step: now, done, bytes: total || progress.bytes })
    })
    if (answer.error) {
      if (answer.error.code !== 'addon_stopped') error.value = answer.error
      return
    }
    step.data = { tables: answer.tables }
    step.table = answer.tables.some(table => table.name === step.table) ? step.table : answer.tables[0].name
    step.warnings = answer.warnings
    step.run = {
      from,
      at: new Date().toISOString(),
      addon: addon.value.name,
      version: addon.value.manifest?.version || '',
      checksum: addon.value.checksum || '',
      count: answer.count,
      failed: answer.failed.slice(0, 50),
      libraries: await provenanceOf(addon.value.manifest)
    }
    step.read_at = step.run.at
    emit('result', answer.pictures)
  } finally {
    busy.value = false
    abort = null
  }
}
onBeforeUnmount(stop)

const provenance = computed(() => {
  const { at, addon: name, version, checksum, count, libraries = [] } = step.run
  const parts = [
    t('builder.recording.done', { n: count, date: new Date(at).toLocaleString(locale.value, { dateStyle: 'medium', timeStyle: 'short' }) }, count),
    `${name}${version ? `, ${t('builder.recording.version', { n: version })}` : ''}${checksum ? ` (${checksum})` : ''}`,
    ...libraries
  ]
  return parts.join(' · ')
})
const length = (seconds) => {
  const all = Math.round(Number(seconds) || 0)
  return `${Math.floor(all / 60)}:${String(all % 60).padStart(2, '0')} min`
}
</script>

<style scoped>
.recording-source { display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--space-3); flex-basis: 100%; min-width: 0; }
.form-columns { display: flex; flex-wrap: wrap; gap: var(--space-3); align-items: flex-end; }
.form-columns .form-group { flex: 1 1 10rem; margin: 0; }
.form-columns .flex-2 { flex: 2 1 14rem; }
.no-addon, .run-line { display: flex; flex-wrap: wrap; gap: var(--space-2) var(--space-3); align-items: center; }
.no-addon p { flex-basis: 100%; }
.run-progress { flex: 0 1 12rem; accent-color: var(--accent); }
.found summary { cursor: pointer; font-size: var(--fs-sm); }
.found ul { margin: var(--space-2) 0 0; padding-left: var(--space-5); font-size: var(--fs-sm); max-height: 14rem; overflow: auto; }
.table-choice { max-width: 24rem; margin: 0; }
.warning-text { color: var(--warning-text); }
.error-text { color: var(--danger-text); }
</style>
