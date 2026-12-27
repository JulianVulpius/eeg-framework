<template>
  <details class="mapping" :open="open" data-testid="column-mapping">
    <summary>
      {{ title }}
    </summary>
    <p v-if="remembered" class="note note-info">{{ $t('data_import.mapping.remembered') }}</p>
    <p class="hint">
      {{ $t(`data_import.mapping.${hint}`) }}
      <template v-if="info.columns.some(column => column.suggested)">{{ $t('data_import.mapping.suggested') }}</template>
    </p>
    <p v-if="info.study_needed" class="note note-info">{{ $t('data_import.mapping.study_needed') }}</p>

    <div v-if="info.phases.length" class="form-group phase">
      <label for="mapping-phase">{{ $t('data_import.mapping.phase') }}</label>
      <select id="mapping-phase" class="form-control" :value="phase" @change="$emit('update:phase', $event.target.value)">
        <option value="">{{ $t('data_import.mapping.phase_choose') }}</option>
        <option v-for="entry in info.phases" :key="entry.id" :value="String(entry.id)">{{ entry.name }}</option>
      </select>
    </div>

    <div v-if="info.columns.length" class="table-wrap">
      <table class="report-table">
        <thead>
          <tr>
            <th>
              {{ $t('data_import.mapping.column') }}
            </th><th>{{ $t('data_import.mapping.example') }}</th><th>{{ $t('data_import.mapping.meaning') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="column in info.columns" :key="column.name">
            <td><strong>{{ column.name }}</strong></td>
            <td class="text-muted">{{ column.example || '-' }}</td>
            <td>
              <select class="form-control" :value="modelValue[column.name] || ''"
                      :aria-label="$t('data_import.mapping.meaning_of', { column: column.name })" @change="choose(column.name, $event.target.value)">
                <option value="">{{ $t('data_import.mapping.unused') }}</option>
                <optgroup :label="$t('data_import.mapping.fields')">
                  <option v-for="field in info.fields" :key="field" :value="field">{{ fieldLabel(field) }}</option>
                </optgroup>
                <optgroup v-for="form in forms" :key="form.name" :label="form.name">
                  <option v-for="question in form.questions" :key="question.value" :value="question.value">
                    {{ question.whole ? $t('data_import.mapping.whole', { question: question.label }) : question.label }}
                  </option>
                </optgroup>
              </select>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <button type="button" class="btn-primary" :disabled="busy" data-testid="mapping-check" @click="$emit('check')">
      {{ $t('data_import.mapping.check') }}
    </button>
  </details>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { fieldName } from '@/utils/files/dataImport'

const props = defineProps({
  info: { type: Object, required: true },
  modelValue: { type: Object, required: true },
  phase: { type: String, default: '' },
  open: { type: Boolean, default: false },
  remembered: { type: Boolean, default: false },
  busy: { type: Boolean, default: false }
})
const emit = defineEmits(['update:modelValue', 'update:phase', 'check'])
const { t, te } = useI18n()

const NAMES_SHOWN = 3
const title = computed(() => {
  const names = props.info.columns.map(column => column.name)
  if (!names.length) return t('data_import.mapping.title_phase')
  const more = names.length > NAMES_SHOWN ? ' …' : ''
  return `${t('data_import.mapping.title')}: ${names.slice(0, NAMES_SHOWN).join(', ')}${more}`
})
const hint = computed(() => {
  if (props.info.missing) return 'hint_missing'
  return props.info.columns.length ? 'hint' : 'hint_phase'
})
const fieldLabel = (field) => fieldName(field, t, te)
const forms = computed(() => {
  const found = new Map()
  for (const question of props.info.questions) {
    if (!found.has(question.form)) found.set(question.form, { name: question.form, questions: [] })
    found.get(question.form).questions.push(question)
  }
  return [...found.values()]
})
const choose = (column, target) => {
  const next = { ...props.modelValue }
  if (target) for (const other of Object.keys(next)) if (next[other] === target) next[other] = ''
  emit('update:modelValue', { ...next, [column]: target })
}
</script>

<style scoped>
.mapping { margin: var(--space-3) 0; padding: var(--space-3); border: 1px solid var(--border); border-radius: var(--radius);
  background: var(--surface-2); }
.mapping summary { cursor: pointer; font-weight: 600; }
.mapping .form-control { min-width: 200px; }
.phase { max-width: 360px; }
.table-wrap { overflow-x: auto; margin-bottom: var(--space-3); }
</style>
