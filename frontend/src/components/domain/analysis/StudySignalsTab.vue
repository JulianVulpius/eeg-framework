<template>
  <section class="card">
    <p class="hint bio-intro">{{ $t('analysis.bio_intro') }}</p>
    <div class="form-row">
      <div class="form-group flex-1">
        <label for="bio-type">{{ $t('analysis.stream_type') }}</label>
        <select id="bio-type" v-model="state.streamType" class="form-control" @change="startWithStream">
          <option value="">{{ state.available.length ? $t('analysis.choose_stream') : $t('analysis.no_streams') }}</option>
          <option v-for="entry in state.available" :key="entry.type" :value="entry.type">
            {{ entry.type }} ({{ $t('analysis.files', entry.files) }})
          </option>
        </select>
      </div>
      <div class="form-group flex-1">
        <label for="bio-channel">{{ $t('analysis.channel') }}</label>
        <select id="bio-channel" v-model="state.channel" class="form-control" :disabled="!state.streamType">
          <option v-for="(name, i) in channelNames" :key="i" :value="String(i)">{{ name || `ch${i + 1}` }}</option>
        </select>
      </div>
      <div v-if="bandsPossible" class="form-group flex-1">
        <label for="bio-measure">{{ $t('analysis.measure') }}</label>
        <select id="bio-measure" v-model="state.measure" class="form-control">
          <option value="mean">{{ $t('analysis.measure_mean') }}</option>
          <option v-for="band in bands" :key="band.key" :value="`band:${band.key}`">
            {{ $t('analysis.measure_band', { band: lab.label(band), range: bandRange(band, $t) }) }}
          </option>
        </select>
      </div>
      <div v-if="bandsPossible && state.measure !== 'mean'" class="form-group">
        <label for="bio-scale">{{ $t('analysis.scale') }}</label>
        <select id="bio-scale" v-model="state.relative" class="form-control">
          <option :value="true">{{ $t('analysis.scale_relative') }}</option>
          <option :value="false">{{ $t('analysis.scale_absolute') }}</option>
        </select>
      </div>
      <div v-if="state.questions.length" class="form-group flex-1" data-tour="bio-condition">
        <label for="bio-condition">{{ $t('analysis.group_by') }}</label>
        <select id="bio-condition" v-model="state.condition" class="form-control">
          <option value="">{{ $t('analysis.group_by_stimulus') }}</option>
          <option v-for="question in state.questions" :key="question.id" :value="String(question.id)">{{ $t('analysis.group_by_question', { name: question.name }) }}</option>
        </select>
      </div>
      <div class="form-group bio-button">
        <button type="button" class="btn-primary" :disabled="!state.streamType || state.loading" @click="compute">
          {{ state.loading ? $t('analysis.computing') : $t('analysis.compute') }}
        </button>
      </div>
    </div>
    <template v-if="state.result">
      <div class="section-head">
        <span class="hint m-0">{{ $t('analysis.bio_files', state.result.files) }}</span>
        <button type="button" class="btn-secondary btn-sm" :disabled="!state.result.rows.length" @click="saveCsv">
          <AppIcon name="download" /> CSV
        </button>
      </div>
      <p v-for="(warning, i) in state.result.warnings" :key="i" class="note note-warning">{{ warning }}</p>
      <p v-if="!state.result.summary.length" class="hint">{{ $t('analysis.bio_empty') }}</p>
      <p v-else class="hint" data-testid="bio-measured">{{ measuredText }}</p>
      <table v-if="state.result.summary.length" class="report-table">
        <thead>
          <tr>
            <th>{{ state.result.grouped_by ? state.result.grouped_by.name : $t('analysis.stimulus') }}</th>
            <th>{{ $t('analysis.group_phase') }}</th>
            <th class="num">n</th><th class="num">M</th><th class="num">SD</th><th class="num">{{ $t('analysis.range') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(entry, i) in state.result.summary" :key="i">
            <td>{{ entry.label || (state.result.grouped_by ? '-' : $t('analysis.before_first')) }}</td>
            <td>{{ phaseLabel(entry) }}</td>
            <td class="num mono">{{ entry.n }}</td>
            <td class="num mono">{{ formatMeasure(entry.mean, state.result, formatNumber) }}</td>
            <td class="num mono">{{ formatMeasure(entry.sd, state.result, formatNumber) }}</td>
            <td class="num mono">
              {{ $t('common.range', { from: formatMeasure(entry.min, state.result, formatNumber),
                to: formatMeasure(entry.max, state.result, formatNumber) }) }}
            </td>
          </tr>
        </tbody>
      </table>
      <p class="hint-text">{{ $t('analysis.bio_hint') }}</p>
      <p v-if="state.result.measure === 'band'" class="hint-text">{{ $t('analysis.bio_band_hint') }}</p>
    </template>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import { formatNumber, phaseLabel } from '@/utils/analysis/studyAnalysis'
import { bandRange, formatMeasure } from '@/utils/signals/eegBands'

const props = defineProps({ signals: { type: Object, required: true } })
const { state, lab, channelNames, bandsPossible, startWithStream, compute, saveCsv } = props.signals
const { bands } = lab
const { t } = useI18n()

const measureText = ({ measure, band: key, relative }) => {
  if (measure !== 'band') return t('analysis.measure_mean')
  const band = bands.value.find(entry => entry.key === key)
  return `${t('analysis.measure_band', { band: lab.label(band), range: bandRange(band, t) })}, ${t(relative ? 'analysis.scale_relative' : 'analysis.scale_absolute')}`
}
const measuredText = computed(() => {
  const { result } = state
  return [result.stream_type, [...new Set(result.rows.map(row => row.channel))].join(', '), measureText(result)].join(' · ')
})
</script>

<style scoped>
.section-head { display: flex; align-items: center; justify-content: space-between; gap: var(--space-3); flex-wrap: wrap;
  margin-bottom: var(--space-3); }
.bio-button { align-self: end; }
.bio-intro { margin: 0 0 var(--space-3); }
.mono { font-variant-numeric: tabular-nums; }
.num { text-align: right; }
</style>
