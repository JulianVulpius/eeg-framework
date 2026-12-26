<template>
  <div class="table-wrap">
    <table class="report-table">
      <thead>
        <tr>
          <th>{{ $t('data_import.line') }}</th>
          <th>{{ $t('data_import.status') }}</th>
          <th>{{ $t('data_import.target') }}</th>
          <th class="num">{{ $t('data_import.change_count') }}</th>
          <th>{{ $t('data_import.issues') }}</th>
        </tr>
      </thead>
      <tbody>
        <template v-for="row in rows" :key="row.line">
        <tr :class="rowClass(row.status)">
          <td class="mono">{{ row.line }}</td>
          <td>
            {{ $t(`data_import.state_${row.status}`) }}<small v-if="row.action && row.status !== 'error'"
                                class="d-block text-muted">{{ $t(`data_import.action_${row.action}`) }}</small>
          </td>
          <td><IconText :text="row.target || '-'" /></td>
          <td class="num mono">
            <button v-if="row.status === 'ok' && row.details.length" type="button" class="btn-link count"
                    :class="{ 'is-replacing': row.replaced }" :aria-expanded="opened.has(row.line) ? 'true' : 'false'"
                    :aria-label="$t('data_import.show_values', { line: row.line })" @click="toggle(row.line)">
              {{ row.changes }} <AppIcon :name="opened.has(row.line) ? 'chevronUp' : 'chevronDown'" :size="12" />
            </button>
            <template v-else-if="row.status === 'ok'">{{ row.changes }}</template>
          </td>
          <td>
            <ul v-if="row.errors.length || row.notes.length" class="issue-list">
              <li v-for="(entry, i) in row.errors" :key="`e${i}`" class="error-text">{{ issueText(entry, t, te) }}</li>
              <li v-for="(note, i) in row.notes" :key="`n${i}`" class="text-muted">{{ issueText(note, t, te) }}</li>
            </ul>
          </td>
        </tr>
        <tr v-if="opened.has(row.line)" class="values-row">
          <td colspan="5">
            <table class="report-table values-table">
              <thead>
                <tr>
                  <th>{{ $t('data_import.value_name') }}</th><th>{{ $t('data_import.value_old') }}</th><th>{{ $t('data_import.value_new') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="entry in row.details" :key="entry.name" :class="{ 'is-replacing': entry.old }">
                  <td>{{ entry.field ? fieldName(entry.name, t, te) : entry.name }}</td>
                  <td>{{ entry.old ? shown(entry, entry.old) : '-' }}</td>
                  <td>{{ shown(entry, entry.new) }}</td>
                </tr>
              </tbody>
            </table>
          </td>
        </tr>
        </template>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import IconText from '@/components/ui/IconText.vue'
import { fieldName, issueText, rowClass, valueText, visibleRows } from '@/utils/files/dataImport'

const props = defineProps({
  result: { type: Object, required: true },
  onlyProblems: { type: Boolean, default: false },
  onlyReplaced: { type: Boolean, default: false }
})

const { t, te, locale } = useI18n()
const opened = ref(new Set())
const rows = computed(() => visibleRows(props.result, props.onlyProblems, props.onlyReplaced))

const shown = (entry, value) => valueText(value, t, entry.field ? entry.name : '', locale.value)
const toggle = (line) => {
  const next = new Set(opened.value)
  if (!next.delete(line)) next.add(line)
  opened.value = next
}

watch(() => props.result, () => { opened.value = new Set() })
</script>

<style scoped>
.count.is-replacing, .values-table .is-replacing td { color: var(--warning-text); }
.values-row > td { background: var(--surface-2); }
.values-table { margin: 0; }
.table-wrap { max-height: 55vh; overflow: auto; margin-top: var(--space-3); }
.issue-list { margin: 0; padding-left: 1.1em; font-size: var(--fs-sm); }
tr.is-error td { background: color-mix(in srgb, var(--danger, #dc2626) 8%, transparent); }
tr.is-unchanged td { color: var(--text-muted); }
.mono { font-variant-numeric: tabular-nums; }
.num { text-align: right; }
</style>
