<template>
  <section class="card" data-tour="analysis-questions">
    <div class="section-head">
      <div class="form-group m-0 search-box">
        <label for="analysis-search" class="sr-only">{{ $t('common.search') }}</label>
        <input id="analysis-search" v-model="search" type="search" class="form-control" :placeholder="$t('analysis.search_question')" />
      </div>
      <div v-if="conditionOptions.length" class="form-group m-0 split-box" data-tour="analysis-split">
        <label for="analysis-split">{{ $t('analysis.split_by') }}</label>
        <select id="analysis-split" v-model="split" class="form-control" @change="$emit('split')">
          <option value="">{{ $t('analysis.split_group_phase') }}</option>
          <optgroup v-for="group in conditionOptions" :key="group.source" :label="$t(`analysis.condition_${group.source}_forms`)">
            <option v-for="question in group.questions" :key="question.id" :value="`${group.source}:${question.id}`">
              {{ $t('analysis.group_by_question', { name: question.name }) }}
            </option>
          </optgroup>
        </select>
      </div>
      <span class="hint m-0">{{ $t('analysis.sessions_counted', questions.sessions) }}</span>
      <button type="button" class="btn-secondary btn-sm" @click="$emit('download')"><AppIcon name="download" /> CSV</button>
    </div>
    <template v-if="questions.grouped_by">
      <p class="hint">
        {{ $t('analysis.condition_hint', { name: questions.grouped_by.name, missing: questions.grouped_by.without_answer }) }}
      </p>
      <p v-if="questions.grouped_by.answers > MANY_CONDITIONS" class="note note-warning">
        {{ $t('analysis.condition_many', { name: questions.grouped_by.name, n: questions.grouped_by.answers }) }}
      </p>
    </template>
    <p v-if="!shownQuestions.length" class="hint">{{ $t('analysis.no_answers') }}</p>
    <article v-for="entry in shownQuestions" :key="`${entry.form}|${entry.question}`" class="question-card">
      <h3 class="question-title">
        {{ entry.question }} <small class="text-muted">· {{ entry.form }} · {{ $t(`analysis.type_${entry.total.kind}`) }}</small>
      </h3>
      <table class="report-table">
        <thead>
          <tr>
            <th>
              {{ questions.grouped_by ? $t('analysis.condition_phase', { name: questions.grouped_by.name })
                : $t('analysis.group_phase') }}
            </th>
            <th class="num">n</th>
            <template v-if="entry.total.kind === 'numeric'">
              <th class="num">M</th><th class="num">SD</th><th class="num">{{ $t('analysis.median') }}</th><th class="num">{{ $t('analysis.range') }}</th>
            </template>
            <th v-else-if="entry.total.kind === 'dates'">{{ $t('analysis.date_span') }}</th>
            <th v-else-if="entry.total.kind !== 'text'">{{ $t(distributionTitle(entry.total)) }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(cell, i) in [...entry.cells, { ...entry.total, group: '', phase: $t('common.all') }]" :key="i"
              :class="{ 'total-row': i === entry.cells.length }">
            <td>{{ questionCellLabel(cell, { noAnswer: $t('analysis.no_answer'), option: optionLabel }) }}</td>
            <td class="num mono">{{ cell.n }}</td>
            <template v-if="entry.total.kind === 'numeric'">
              <td class="num mono">{{ formatNumber(cell.mean) }}</td>
              <td class="num mono">{{ formatNumber(cell.sd) }}</td>
              <td class="num mono">{{ formatNumber(cell.median) }}</td>
              <td class="num mono">{{ $t('common.range', { from: formatNumber(cell.min), to: formatNumber(cell.max) }) }}</td>
            </template>
            <td v-else-if="entry.total.kind === 'categories'">
              <div v-for="choice in categoryRows(cell)" :key="choice.option" class="bar-line">
                <span class="bar-label">{{ optionLabel(choice.option) }}</span>
                <span class="bar" :style="{ width: `${Math.max(choice.pct, 1)}%` }" aria-hidden="true"></span>
                <span class="mono">{{ choice.count }} ({{ choice.pct }} %)</span>
              </div>
            </td>
            <td v-else-if="entry.total.kind === 'dates'" class="mono">
              {{ dayRange(cell, entry.data_type === 'DATETIME') }}
            </td>
            <td v-else-if="entry.total.kind === 'ranking'">
              <span v-for="ranked in rankRows(cell)" :key="ranked.option" class="rank-item">
                {{ ranked.option }}: {{ formatNumber(ranked.rank, 1) }}
              </span>
            </td>
          </tr>
        </tbody>
      </table>
    </article>
    <p class="hint-text">{{ $t('analysis.questions_hint') }}</p>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import { categoryRows, formatNumber, questionCellLabel, rankRows } from '@/utils/analysis/studyAnalysis'
import { formatDateValue } from '@/utils/forms/metadataValues'

const props = defineProps({ questions: { type: Object, required: true } })
const search = defineModel('search', { type: String, required: true })
const split = defineModel('split', { type: String, required: true })
defineEmits(['split', 'download'])

const MANY_CONDITIONS = 12
const YES_NO = { true: 'common.yes', false: 'common.no' }
const { t, locale } = useI18n()

const shownQuestions = computed(() => {
  const term = search.value.trim().toLowerCase()
  const items = props.questions.questions || []
  return term ? items.filter(item => `${item.form} ${item.question}`.toLowerCase().includes(term)) : items
})
const conditionOptions = computed(() => {
  const offered = props.questions.condition_questions || []
  return ['subject', 'session'].map(source => ({ source, questions: offered.filter(entry => entry.source === source) }))
    .filter(group => group.questions.length)
})

const dayRange = (cell, withTime) => {
  const day = (value) => formatDateValue(value, withTime, locale.value)
  if (!cell.min) return '-'
  return cell.max && cell.max !== cell.min ? t('common.range', { from: day(cell.min), to: day(cell.max) }) : day(cell.min)
}
const distributionTitle = (total) => {
  if (total.kind === 'ranking') return 'analysis.mean_rank'
  return total.multiple ? 'analysis.distribution_multi' : 'analysis.distribution'
}
const optionLabel = (option) => (YES_NO[option] ? t(YES_NO[option]) : option)
</script>

<style scoped>
.section-head { display: flex; align-items: center; justify-content: space-between; gap: var(--space-3); flex-wrap: wrap;
  margin-bottom: var(--space-3); }
.split-box { display: flex; align-items: center; gap: var(--space-2); }
.split-box label { margin: 0; white-space: nowrap; }
.question-title { font-size: var(--fs-md); margin: var(--space-3) 0 var(--space-2); }
.question-card { border-top: 1px solid var(--border); padding-top: var(--space-2); margin-bottom: var(--space-3); }
.search-box { min-width: 260px; }
.total-row td { font-weight: var(--fw-semibold); border-top: 2px solid var(--border); }
.bar-line { display: grid; grid-template-columns: minmax(80px, 160px) 1fr auto; align-items: center; gap: var(--space-2); font-size: var(--fs-sm); }
.bar { display: block; height: 8px; border-radius: 4px; background: var(--accent); min-width: 2px; }
.bar-label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.rank-item { display: inline-block; margin-right: var(--space-3); font-size: var(--fs-sm); }
.mono { font-variant-numeric: tabular-nums; }
.num { text-align: right; }
</style>
