<template>
  <div class="builder-preview" data-testid="builder-preview">
    <p v-if="count" class="builder-preview-count">{{ $t('builder.size', { rows: table.rows.length, columns: table.columns.length }) }}</p>
    <div v-if="table.rows.length" class="table-wrap">
      <table class="report-table builder-table">
        <thead>
          <tr>
            <th v-for="column in table.columns" :key="column.key" scope="col" :class="{ 'is-number': column.type === 'number' }"
                :title="column.form ? `${column.form} · ${columnLabel(column)}` : columnLabel(column)">
              {{ columnLabel(column) }}
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, index) in shown" :key="index">
            <td v-for="column in table.columns" :key="column.key" :class="{ 'is-number': column.type === 'number' }">
              {{ formatCell(row[column.key], column.type, column) }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-else class="hint-text m-0">{{ $t('builder.no_rows') }}</p>
    <p v-if="table.rows.length > shown.length" class="hint-text m-0">{{ $t('builder.more_rows', { n: table.rows.length - shown.length }) }}</p>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { PREVIEW_ROWS, formatCell } from '@/utils/analysisBuilder'

const props = defineProps({
  table: { type: Object, required: true },
  rows: { type: Number, default: PREVIEW_ROWS },
  count: { type: Boolean, default: true }
})
const { t, te } = useI18n()
const shown = computed(() => props.table.rows.slice(0, props.rows))
const columnLabel = (column) => (column.labelKey && te(column.labelKey) ? t(column.labelKey) : column.label)
</script>

<style scoped>
.builder-preview { margin-top: var(--space-3); }
.builder-preview-count { margin: 0 0 var(--space-1); font-size: var(--fs-sm); color: var(--text-muted); }
.builder-table th, .builder-table td { white-space: nowrap; max-width: 16rem; overflow: hidden; text-overflow: ellipsis; }
.builder-table th { text-transform: none; letter-spacing: 0; font-size: var(--fs-sm); }
.is-number { text-align: right; font-variant-numeric: tabular-nums; }
</style>
