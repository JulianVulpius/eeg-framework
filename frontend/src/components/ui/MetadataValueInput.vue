<template>
  <div class="metadata-value-input">
    <input
      v-if="type === 'STRING'"
      :id="inputId"
      type="text"
      :value="modelValue"
      :maxlength="def.max_length || null"
      :required="required"
      :disabled="disabled"
      class="form-control"
      :class="{ 'input-invalid': invalid }"
      :aria-invalid="invalid ? 'true' : null"
      @input="update($event.target.value)"
    />

    <input
      v-else-if="type === 'INTEGER' || type === 'FLOAT'"
      :id="inputId"
      type="number"
      :step="type === 'INTEGER' ? 1 : 'any'"
      :value="modelValue"
      :min="def.min_value ?? null"
      :max="def.max_value ?? null"
      :required="required"
      :disabled="disabled"
      class="form-control"
      :class="{ 'input-invalid': invalid }"
      :aria-invalid="invalid ? 'true' : null"
      @input="updateNumber($event.target.value)"
    />

    <label v-else-if="type === 'BOOLEAN'" class="checkbox-label inline-check">
      <input :id="inputId" type="checkbox" :checked="!!modelValue" :disabled="disabled" @change="update($event.target.checked)" />
      {{ $t('common.yes') }}
    </label>

    <div v-else-if="type === 'SCALE' && slider" class="slider" :class="{ 'is-invalid': invalid, 'is-empty': !answered }" data-testid="scale-slider">
      <div class="slider-row">
        <span class="scale-end">{{ def.scale_min_label || range.min }}</span>
        <input
          :id="inputId || null"
          type="range"
          class="slider-input"
          :min="range.min"
          :max="range.max"
          step="1"
          :value="answered ? Number(modelValue) : sliderStart(def)"
          :disabled="disabled"
          :aria-labelledby="labelId || null"
          :aria-valuetext="answered ? String(modelValue) : $t('views.runner.slider_empty')"
          :aria-invalid="invalid ? 'true' : null"
          @input="update(Number($event.target.value))"
          @click="update(Number($event.target.value))"
          @keydown.enter.prevent="update(Number($event.target.value))"
        />
        <span class="scale-end">{{ def.scale_max_label || range.max }}</span>
        <output class="slider-value" aria-hidden="true">{{ answered ? modelValue : '–' }}</output>
      </div>
      <p v-if="!answered" class="slider-hint">{{ $t('views.runner.slider_hint') }}</p>
    </div>

    <div
      v-else-if="type === 'SCALE'"
      class="scale"
      role="radiogroup"
      :aria-labelledby="labelId || null"
      :class="{ 'is-invalid': invalid }"
    >
      <span v-if="def.scale_min_label" class="scale-end">{{ def.scale_min_label }}</span>
      <label v-for="point in points" :key="point" class="scale-point" :class="{ 'is-selected': Number(modelValue) === point }">
        <input
          type="radio"
          :name="groupName"
          :value="point"
          :checked="Number(modelValue) === point"
          :disabled="disabled"
          @change="update(point)"
        />
        <span>{{ point }}</span>
      </label>
      <span v-if="def.scale_max_label" class="scale-end">{{ def.scale_max_label }}</span>
    </div>

    <div
      v-else-if="type === 'CHOICE'"
      class="choice-list"
      role="radiogroup"
      :aria-labelledby="labelId || null"
      :class="{ 'is-invalid': invalid }"
    >
      <label v-for="choice in choices" :key="choice" class="choice-option">
        <input
          type="radio"
          :name="groupName"
          :value="choice"
          :checked="modelValue === choice"
          :disabled="disabled"
          @change="update(choice)"
        />
        {{ choice }}
      </label>
    </div>

    <div
      v-else-if="type === 'MULTI_CHOICE'"
      class="choice-list"
      role="group"
      :aria-labelledby="labelId || null"
      :class="{ 'is-invalid': invalid }"
    >
      <label v-for="choice in choices" :key="choice" class="choice-option" :class="{ 'choice-exclusive': isExclusive(choice) }">
        <input
          type="checkbox"
          :value="choice"
          :checked="multiValue.includes(choice)"
          :disabled="disabled"
          @change="update(toggle(multiValue, choice, def))"
        />
        {{ choice }}
      </label>
      <small v-if="multiHint" class="multi-hint">{{ multiHint }}</small>
    </div>

    <input
      v-else-if="type === 'DATE' || type === 'DATETIME'"
      :id="inputId"
      :type="type === 'DATE' ? 'date' : 'datetime-local'"
      :value="modelValue"
      :required="required"
      :disabled="disabled"
      class="form-control date-input"
      :class="{ 'input-invalid': invalid }"
      :aria-invalid="invalid ? 'true' : null"
      @input="update($event.target.value)"
    />

    <ol v-else-if="type === 'RANKING'" class="ranking-list" :aria-labelledby="labelId || null">
      <li v-for="(choice, index) in rankingValue" :key="choice" class="ranking-item">
        <span class="ranking-pos">{{ index + 1 }}.</span>
        <span class="ranking-label">{{ choice }}</span>
        <button
          type="button" class="btn-icon" :disabled="disabled || index === 0"
          :aria-label="$t('views.runner.rank_up', { item: choice })"
          @click="update(move(rankingValue, index, -1))"
        ><AppIcon name="chevronUp" /></button>
        <button
          type="button" class="btn-icon" :disabled="disabled || index === rankingValue.length - 1"
          :aria-label="$t('views.runner.rank_down', { item: choice })"
          @click="update(move(rankingValue, index, 1))"
        ><AppIcon name="chevronDown" /></button>
      </li>
    </ol>

    <textarea
      v-else
      :id="inputId"
      :value="modelValue"
      rows="3"
      :disabled="disabled"
      class="form-control"
      :class="{ 'input-invalid': invalid }"
      @input="update($event.target.value)"
    ></textarea>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import { choicesOf, isExclusiveChoice, isSliderScale, moveRanking, scalePoints, scaleRange, sliderStart, toggleMulti } from '@/utils/metadataValues'

const props = defineProps({
  def: { type: Object, required: true },
  modelValue: { type: [String, Number, Boolean, Array], default: '' },
  required: { type: Boolean, default: false },
  invalid: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  inputId: { type: String, default: '' },
  labelId: { type: String, default: '' }
})
const emit = defineEmits(['update:modelValue', 'input'])

const type = computed(() => props.def.expected_data_type || 'STRING')
const points = computed(() => scalePoints(props.def))
const slider = computed(() => isSliderScale(props.def))
const range = computed(() => scaleRange(props.def))
const answered = computed(() => props.modelValue !== '' && props.modelValue !== null && props.modelValue !== undefined)
const choices = computed(() => choicesOf(props.def))
const rankingValue = computed(() => (Array.isArray(props.modelValue) ? props.modelValue : choices.value))
const groupName = computed(() => `q-${props.inputId || props.def.id}-${Math.random().toString(36).slice(2, 7)}`)
const move = moveRanking
const toggle = toggleMulti
const isExclusive = (choice) => isExclusiveChoice(props.def, choice)
const multiValue = computed(() => (Array.isArray(props.modelValue) ? props.modelValue : []))
const { t } = useI18n()
const multiHint = computed(() => {
  const min = props.def.min_value
  const max = props.def.max_value
  const has = (v) => v !== null && v !== undefined && v !== ''
  if (has(min) && has(max)) return t('views.runner.multi_between', { min, max })
  if (has(min)) return t('views.runner.multi_min', { min })
  if (has(max)) return t('views.runner.multi_max', { max })
  return ''
})

const update = (value) => {
  emit('update:modelValue', value)
  emit('input')
}
const updateNumber = (raw) => update(raw === '' ? '' : Number(raw))
</script>

<style scoped>
.inline-check { display: flex; align-items: center; gap: 8px; font-weight: normal; cursor: pointer; margin-top: 4px; }
.scale { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2); }
.scale.is-invalid .scale-point, .choice-list.is-invalid .choice-option { border-color: var(--danger-text); }
.scale-end { font-size: var(--fs-sm); color: var(--text-muted); }
.scale-point {
  display: inline-flex; flex-direction: column; align-items: center; gap: 2px;
  min-width: 44px; padding: 6px 8px; border: 1px solid var(--border); border-radius: var(--radius);
  cursor: pointer; font-weight: normal;
}
.scale-point.is-selected { border-color: var(--accent); background: var(--accent-subtle); }
.scale-point input { margin: 0; }
.slider-row { display: flex; align-items: center; gap: var(--space-3); }
.slider-input { flex: 1; min-width: 8rem; accent-color: var(--accent); height: 2rem; }
.slider.is-empty .slider-input { opacity: 0.55; }
.slider.is-invalid .slider-input { outline: 1px solid var(--danger-text); outline-offset: 4px; border-radius: var(--radius); }
.slider-value { min-width: 2.5rem; text-align: right; font-weight: var(--fw-semibold); font-variant-numeric: tabular-nums; }
.slider-hint { margin: var(--space-1) 0 0; font-size: var(--fs-sm); color: var(--text-muted); }
.choice-list { display: flex; flex-direction: column; gap: 6px; }
.choice-option { display: flex; align-items: center; gap: 8px; font-weight: normal; cursor: pointer; padding: 4px 8px; border: 1px solid transparent; border-radius: var(--radius); }
.ranking-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 6px; }
.ranking-item {
  display: flex; align-items: center; gap: var(--space-2);
  padding: 6px 10px; border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2);
}
.ranking-pos { font-weight: var(--fw-semibold); min-width: 24px; }
.multi-hint { color: var(--text-muted); font-size: var(--fs-xs); }
.choice-option:not(.choice-exclusive) + .choice-exclusive { border-top: 1px dashed var(--border); padding-top: var(--space-2); }
.date-input { max-width: 260px; }
.ranking-label { flex: 1; }
</style>
