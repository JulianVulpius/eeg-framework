<template>
  <div class="scale-matrix" :class="{ 'has-error': hasError }">
    <table>
      <thead>
        <tr v-if="minLabel || maxLabel" class="end-labels">
          <td></td>
          <th :colspan="Math.ceil(points.length / 2)" scope="colgroup" class="end-left">{{ minLabel }}</th>
          <th :colspan="Math.floor(points.length / 2)" scope="colgroup" class="end-right">{{ maxLabel }}</th>
        </tr>
        <tr>
          <td></td>
          <th v-for="point in points" :key="point" scope="col" class="point-head">{{ point }}</th>
        </tr>
      </thead>
      <tbody>
        <template v-for="def in defs" :key="def.id">
          <tr
            class="matrix-row"
            :class="{ 'row-invalid': !!errors[def.id] }"
          >
            <th scope="row" class="question">
              <span :id="labelId(def)">{{ def.name }}</span><span v-if="isRequired(def)" class="required-mark"
                                  :title="$t('views.runner.required_title')"> *</span>
              <span v-if="def.description" class="question-desc">{{ def.description }}</span>
            </th>
            <td v-for="point in points" :key="point" class="cell">
              <label class="cell-label">
                <input
                  type="radio"
                  :name="`m-${idPrefix}-${def.id}`"
                  :value="point"
                  :checked="isSelected(def, point)"
                  :aria-label="`${def.name}: ${point}`"
                  :aria-invalid="errors[def.id] ? 'true' : null"
                  @change="select(def, point)"
                />
              </label>
            </td>
          </tr>
          <tr v-if="errors[def.id]" class="error-row">
            <td :colspan="points.length + 1"><BaseInputError :message="errors[def.id]" /></td>
          </tr>
        </template>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import { isGiven } from '@/utils/values'

const props = defineProps({
  defs: { type: Array, required: true },
  points: { type: Array, required: true },
  minLabel: { type: String, default: '' },
  maxLabel: { type: String, default: '' },
  modelValue: { type: Object, required: true },
  errors: { type: Object, default: () => ({}) },
  isRequired: { type: Function, default: () => true },
  idPrefix: { type: [String, Number], default: 'f' }
})
const emit = defineEmits(['select'])

const labelId = (question) => `ql-${props.idPrefix}-${question.id}`
const hasError = computed(() => props.defs.some(question => !!props.errors[question.id]))
const isSelected = (question, point) => {
  const value = props.modelValue[question.id]
  return isGiven(value) && Number(value) === point
}
const select = (question, point) => emit('select', question.id, point)
</script>

<style scoped>
.scale-matrix { overflow-x: auto; margin-bottom: var(--space-4); }
table { width: 100%; border-collapse: collapse; }
.end-labels th { font-size: var(--fs-sm); font-weight: normal; color: var(--text-muted); padding-bottom: 2px; }
.end-left { text-align: left; }
.end-right { text-align: right; }
.point-head { font-size: var(--fs-sm); color: var(--text-2); text-align: center; padding: 4px; min-width: 40px; }
.matrix-row th, .matrix-row td { border-top: 1px solid var(--border); padding: 8px 4px; }
.matrix-row:nth-of-type(even) { background: var(--surface-2); }
.question { text-align: left; font-weight: normal; color: var(--text); width: 45%; }
.question-desc { display: block; font-size: var(--fs-sm); color: var(--text-muted); margin-top: 2px; }
.required-mark { color: var(--danger-text); }
.cell { text-align: center; }
.cell-label { display: flex; justify-content: center; align-items: center; min-height: 32px; cursor: pointer; margin: 0; }
.cell-label input { width: 18px; height: 18px; cursor: pointer; margin: 0; }
.row-invalid th { color: var(--danger-text); }
.error-row td { padding: 0 4px 6px; }
</style>
