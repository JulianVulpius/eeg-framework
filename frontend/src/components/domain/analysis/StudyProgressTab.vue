<template>
  <section class="card">
    <div class="section-head">
      <div class="summary-chips">
        <span class="chip">{{ $t('analysis.planned', progress.totals.planned || 0) }}</span>
        <span v-for="entry in PROGRESS_STATES" :key="entry" class="chip" :class="`state-${entry}`">
          <AppIcon :name="stateIcon(entry).name" :tone="stateIcon(entry).tone" :size="14" />
          {{ $t(`analysis.state_${entry}`) }}: {{ progress.totals[entry] || 0 }}
        </span>
      </div>
      <button type="button" class="btn-secondary btn-sm" @click="$emit('download')"><AppIcon name="download" /> CSV</button>
    </div>
    <div v-if="progressShares(progress.totals).length" class="progress-stack total-stack" role="img"
         :aria-label="progressLabel(progress.totals)" :title="progressLabel(progress.totals)">
      <span v-for="part in progressShares(progress.totals)" :key="part.state" :class="`stack-${part.state}`"
            :style="{ width: `${part.pct}%` }"></span>
    </div>
    <p v-if="!progress.groups.length" class="hint">{{ $t('analysis.no_groups') }}</p>
    <div v-for="group in progress.groups" :key="group.id" class="group-block">
      <h3 class="group-title">
        {{ group.name }} <small class="text-muted">· {{ $t('analysis.subjects', group.subjects.length) }}</small>
      </h3>
      <div v-if="progressShares(groupCounts(group)).length" class="progress-stack" role="img"
           :aria-label="progressLabel(groupCounts(group))" :title="progressLabel(groupCounts(group))">
        <span v-for="part in progressShares(groupCounts(group))" :key="part.state" :class="`stack-${part.state}`"
              :style="{ width: `${part.pct}%` }"></span>
      </div>
      <div class="table-wrap">
        <table class="report-table progress-table">
          <thead>
            <tr>
              <th>{{ $t('analysis.subject') }}</th>
              <th v-for="phase in group.phases" :key="phase.id">
                {{ phase.order }}. {{ phase.name }}
                <small class="d-block text-muted">
                  <span v-for="c in phaseCounts(phase.counts)" :key="c.state"
                        class="count"><AppIcon :name="stateIcon(c.state).name" :tone="stateIcon(c.state).tone"
                                            :label="$t(`analysis.state_${c.state}`)" :size="14" /> {{ c.count }}</span>
                </small>
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in group.subjects" :key="row.subject_id">
              <th scope="row">{{ row.identifier }}</th>
              <td v-for="cell in row.cells" :key="cell.phase_id" :class="`state-${cell.state}`">
                <button v-if="cell.session_id" type="button" class="cell-link" :title="cellTitle(cell)" @click="$emit('open', cell, row)">
                  <AppIcon :name="stateIcon(cell.state).name" :tone="stateIcon(cell.state).tone" :size="14" />
                  {{ $t(`analysis.state_${cell.state}`) }}
                  <small class="d-block">
                    {{ formatDay(cell.date) }}<span v-if="cell.pages_total"> · {{ cell.pages_complete }}/{{ cell.pages_total }}</span>
                  </small>
                </button>
                <span v-else class="text-muted"><AppIcon name="minus" tone="muted" :size="14" /> {{ $t('analysis.state_missing') }}</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
    <p class="hint-text">{{ $t('analysis.progress_hint') }}</p>
  </section>
</template>

<script setup>
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useFormatters } from '@/composables/useFormatters'
import { groupCounts, phaseCounts, PROGRESS_STATES, progressShares, stateIcon } from '@/utils/analysis/studyAnalysis'

defineProps({ progress: { type: Object, required: true } })
defineEmits(['open', 'download'])

const { t } = useI18n()
const { formatDay } = useFormatters()

const progressLabel = (counts) => t('analysis.progress_bar', {
  complete: counts?.complete || 0, started: counts?.started || 0, empty: counts?.empty || 0, missing: counts?.missing || 0
})
const cellTitle = (cell) => [
  formatDay(cell.date), cell.pages_total ? t('analysis.pages', { done: cell.pages_complete, total: cell.pages_total }) : '',
  cell.recordings ? t('analysis.recordings', cell.recordings) : '',
  cell.documents_open ? t('analysis.documents_open', cell.documents_open) : '',
  cell.trigger_check ? t(`analysis.trigger_${cell.trigger_check}`) : ''
].filter(Boolean).join(' · ')
</script>

<style scoped>
.section-head { display: flex; align-items: center; justify-content: space-between; gap: var(--space-3); flex-wrap: wrap;
  margin-bottom: var(--space-3); }
.summary-chips { display: flex; flex-wrap: wrap; gap: var(--space-2); }
.chip { padding: 2px 10px; border-radius: 999px; border: 1px solid var(--border); background: var(--surface-2); font-size: var(--fs-sm); }
.group-block { margin-bottom: var(--space-4); }
.group-title { font-size: var(--fs-md); margin: var(--space-3) 0 var(--space-2); }
.table-wrap { overflow: auto; max-height: 60vh; }
.progress-table th, .progress-table td { white-space: nowrap; }
.count { margin-right: 6px; }
.cell-link { background: none; border: 0; padding: 0; cursor: pointer; text-align: left; color: inherit; font: inherit; }
.cell-link:hover, .cell-link:focus-visible { text-decoration: underline; }
td.state-complete { color: var(--success-text); }
td.state-started { color: var(--warning-text); }
td.state-empty, td.state-missing { color: var(--text-muted); }
.progress-stack { display: flex; height: 10px; border-radius: 5px; overflow: hidden; background: var(--surface-2); margin: 0 0 var(--space-2);
  max-width: 640px; }
.progress-stack span { display: block; height: 100%; }
.total-stack { height: 14px; border-radius: 7px; margin-bottom: var(--space-3); }
.stack-complete { background: var(--success, #16a34a); }
.stack-started { background: var(--warning, #d97706); }
.stack-empty { background: var(--text-muted, #94a3b8); opacity: 0.55; }
.stack-missing { background: var(--border, #cbd5e1); }
</style>
