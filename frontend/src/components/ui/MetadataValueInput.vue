<template>
  <div ref="root" class="metadata-value-input">
    <input
      v-if="type === 'STRING'"
      :id="inputId"
      type="text"
      :value="modelValue"
      :maxlength="def.max_length || null"
      :required="required"
      class="form-control"
      :class="{ 'input-invalid': invalid }"
      :aria-invalid="invalid ? 'true' : null"
      @input="update($event.target.value)"
    />

    <input
      v-else-if="type === 'INTEGER' || type === 'FLOAT'"
      :id="inputId"
      type="text"
      autocomplete="off"
      :inputmode="inputMode"
      :value="typed"
      :required="required"
      class="form-control"
      :class="{ 'input-invalid': invalid }"
      :aria-invalid="invalid ? 'true' : null"
      @input="updateNumber($event.target.value)"
      @change="showAsUnderstood"
    />

    <div
      v-else-if="type === 'BOOLEAN'"
      :id="inputId || null"
      class="yes-no"
      role="radiogroup"
      :aria-labelledby="labelId || null"
      :class="{ 'is-invalid': invalid }"
      data-testid="yes-no"
    >
      <label v-for="option in [true, false]" :key="String(option)" class="yes-no-option"
             :class="{ 'is-selected': modelValue === option }">
        <input
          type="radio"
          class="tile-input"
          :name="groupName"
          :checked="modelValue === option"
          @click="clearAgain(option)"
          @change="update(option)"
        />
        {{ $t(option ? 'common.yes' : 'common.no') }}
      </label>
    </div>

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
          :aria-labelledby="labelId || null"
          :aria-valuetext="answered ? String(modelValue) : $t('views.runner.slider_empty')"
          :aria-invalid="invalid ? 'true' : null"
          @input="update(Number($event.target.value))"
          @click="update(Number($event.target.value))"
          @keydown.enter.prevent="update(Number($event.target.value))"
        />
        <span class="scale-end">{{ def.scale_max_label || range.max }}</span>
        <output class="slider-value" aria-hidden="true">{{ answered ? modelValue : '-' }}</output>
      </div>
      <p v-if="!answered" class="slider-hint">{{ $t('views.runner.slider_hint') }}</p>
    </div>

    <div
      v-else-if="type === 'SCALE'"
      class="scale"
      role="radiogroup"
      :aria-labelledby="labelId || null"
      :class="{ 'is-invalid': invalid, 'is-long': points.length > 7 }"
      :style="{ '--points': points.length, '--half': Math.ceil(points.length / 2), '--rest': Math.ceil(points.length / 2) + 1 }"
    >
      <span v-if="def.scale_min_label" class="scale-end">{{ def.scale_min_label }}</span>
      <label v-for="point in points" :key="point" class="scale-point" :class="{ 'is-selected': isChosen(point) }">
        <input
          type="radio"
          class="tile-input"
          :name="groupName"
          :value="point"
          :checked="isChosen(point)"
          @change="update(point)"
        />
        <span>{{ point }}</span>
      </label>
      <span v-if="def.scale_max_label" class="scale-end is-last">{{ def.scale_max_label }}</span>
    </div>

    <div
      v-else-if="type === 'CHOICE'"
      class="choice-list"
      role="radiogroup"
      :aria-labelledby="labelId || null"
      :class="{ 'is-invalid': invalid }"
    >
      <label v-for="choice in choices" :key="choice" class="choice-option" :class="{ 'is-selected': modelValue === choice }">
        <input
          type="radio"
          :name="groupName"
          :value="choice"
          :checked="modelValue === choice"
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
      <label v-for="choice in choices" :key="choice" class="choice-option"
             :class="{ 'choice-exclusive': isExclusive(choice), 'is-selected': multiValue.includes(choice) }">
        <input
          type="checkbox"
          :value="choice"
          :checked="multiValue.includes(choice)"
          @change="update(toggle(multiValue, choice, def))"
        />
        {{ choice }}
      </label>
      <small v-if="multiHint" class="multi-hint">{{ multiHint }}</small>
    </div>

    <DateInput
      v-else-if="type === 'DATE' || type === 'DATETIME'"
      :id="inputId"
      :kind="type === 'DATE' ? 'date' : 'datetime'"
      :model-value="modelValue"
      :required="required"
      keep-text
      :hint="!invalid"
      class="date-input"
      :class="{ 'input-invalid': invalid }"
      :aria-invalid="invalid ? 'true' : null"
      @update:model-value="update"
    />

    <div v-else-if="type === 'RANKING'" class="ranking" :class="{ 'is-invalid': invalid, 'is-empty': !answered }">
    <ol class="ranking-list" :aria-labelledby="labelId || null">
      <li v-for="(choice, index) in rankingValue" :key="choice" class="ranking-item">
        <span class="ranking-pos">{{ index + 1 }}.</span>
        <span class="ranking-label">{{ choice }}</span>
        <button
          type="button" class="btn-icon" :disabled="index === 0"
          :aria-label="$t('views.runner.rank_up', { item: choice })"
          @click="update(withSwapped(rankingValue, index, -1))"
        ><AppIcon name="chevronUp" /></button>
        <button
          type="button" class="btn-icon" :disabled="index === rankingValue.length - 1"
          :aria-label="$t('views.runner.rank_down', { item: choice })"
          @click="update(withSwapped(rankingValue, index, 1))"
        ><AppIcon name="chevronDown" /></button>
      </li>
    </ol>
    <p v-if="!answered && choices.length" class="ranking-hint">
      {{ $t('views.runner.rank_hint') }}
      <button type="button" class="btn-secondary btn-sm" data-testid="ranking-keep" @click="update([...choices])">
        {{ $t('views.runner.rank_keep') }}
      </button>
    </p>
    </div>

    <textarea
      v-else
      :id="inputId"
      :value="modelValue"
      rows="3"
      class="form-control"
      :class="{ 'input-invalid': invalid }"
      @input="update($event.target.value)"
    ></textarea>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import DateInput from '@/components/ui/DateInput.vue'
import { useI18n } from 'vue-i18n'
import { choicesOf, isExclusiveChoice, isSliderScale, scalePoints, scaleRange, sliderStart, toggleMulti } from '@/utils/forms/metadataValues'
import { numberIn } from '@/utils/forms/numbers'
import { shownNumber } from '@/utils/numberText'
import { tellChange } from '@/utils/ui/tellChange'
import { isGiven, withSwapped } from '@/utils/values'

const props = defineProps({
  def: { type: Object, required: true },
  modelValue: { type: [String, Number, Boolean, Array], default: '' },
  required: { type: Boolean, default: false },
  invalid: { type: Boolean, default: false },
  inputId: { type: String, default: '' },
  labelId: { type: String, default: '' }
})
const emit = defineEmits(['update:modelValue', 'input'])

const type = computed(() => props.def.expected_data_type || 'STRING')
const isNumber = computed(() => ['INTEGER', 'FLOAT'].includes(type.value))
const points = computed(() => scalePoints(props.def))
const slider = computed(() => isSliderScale(props.def))
const range = computed(() => scaleRange(props.def))
const answered = computed(() => isGiven(props.modelValue))
const isChosen = (point) => answered.value && Number(props.modelValue) === point
const choices = computed(() => choicesOf(props.def))
const rankingValue = computed(() => (Array.isArray(props.modelValue) ? props.modelValue : choices.value))
const groupName = computed(() => `q-${props.inputId || props.def.id}-${Math.random().toString(36).slice(2, 7)}`)
const toggle = toggleMulti
const isExclusive = (choice) => isExclusiveChoice(props.def, choice)
const multiValue = computed(() => (Array.isArray(props.modelValue) ? props.modelValue : []))
const { t, locale } = useI18n()
const multiHint = computed(() => {
  const min = props.def.min_value
  const max = props.def.max_value
  if (isGiven(min) && isGiven(max)) return t('views.runner.multi_between', { min, max })
  if (isGiven(min)) return t('views.runner.multi_min', { min })
  if (isGiven(max)) return t('views.runner.multi_max', { max })
  return ''
})

const root = ref(null)
const update = (value) => {
  emit('update:modelValue', value)
  emit('input')
  tellChange(root.value)
}
const clearAgain = (option) => { if (!props.required && props.modelValue === option) update('') }

const inputMode = computed(() => {
  if (props.def.min_value < 0) return 'text'
  return type.value === 'INTEGER' ? 'numeric' : 'decimal'
})
const typed = ref('')
watch(() => props.modelValue, (value) => {
  if (isNumber.value && value !== typed.value && value !== numberIn(typed.value, type.value)) typed.value = shownNumber(value, locale.value)
}, { immediate: true })
const updateNumber = (raw) => {
  typed.value = raw
  const number = numberIn(raw, type.value)
  update(Number.isNaN(number) ? raw.trim() : number)
}
const showAsUnderstood = () => { typed.value = shownNumber(props.modelValue, locale.value) }
</script>

<style scoped>
.yes-no { display: grid; grid-template-columns: repeat(2, minmax(5.5rem, 9rem)); gap: var(--space-2); }
.yes-no-option {
  position: relative; display: flex; align-items: center; justify-content: center; min-height: var(--answer-height, 38px); padding: 0 var(--space-3);
  border: 1px solid var(--border-strong); border-radius: var(--radius); background: var(--surface); cursor: pointer; font-weight: normal;
}
.yes-no-option:hover { background: var(--surface-2); }
.yes-no-option:focus-within { outline: 2px solid var(--accent); outline-offset: 2px; }
.yes-no-option.is-selected { border-color: var(--accent); background: var(--accent-subtle); color: var(--accent-text);
  font-weight: var(--fw-semibold);
  }
.yes-no.is-invalid .yes-no-option, .ranking.is-invalid .ranking-item { border-color: var(--danger-text); }
.ranking .btn-icon { min-width: var(--answer-height, 30px); height: var(--answer-height, 30px); }
.ranking.is-empty .ranking-pos { color: var(--text-muted); }
.ranking-hint { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2); margin: var(--space-2) 0 0; font-size: var(--fs-sm);
  color: var(--text-muted); }
.scale { display: grid; grid-template-columns: repeat(var(--points), minmax(0, 1fr)); gap: 6px; max-width: calc(var(--points) * 84px); }
.scale.is-invalid .scale-point, .choice-list.is-invalid .choice-option { border-color: var(--danger-text); }
.scale-end { font-size: var(--fs-sm); color: var(--text-muted); }
.scale .scale-end { grid-row: 2; grid-column: 1 / span var(--half); }
.scale .scale-end.is-last { grid-column: var(--rest) / -1; text-align: right; }
.scale-point {
  position: relative; display: flex; align-items: center; justify-content: center;
  min-height: var(--answer-height, 38px); padding: 0 4px; border: 1px solid var(--border-strong); border-radius: var(--radius);
  background: var(--surface); cursor: pointer; font-weight: normal; font-variant-numeric: tabular-nums;
}
.scale-point:hover, .choice-option:hover { background: var(--surface-2); }
.scale-point:focus-within, .choice-option:focus-within { outline: 2px solid var(--accent); outline-offset: 2px; }
.scale-point.is-selected, .choice-option.is-selected { border-color: var(--accent); background: var(--accent-subtle); color: var(--accent-text); }
.scale-point.is-selected { font-weight: var(--fw-semibold); }
@media (max-width: 560px) {
  .scale.is-long { grid-template-columns: repeat(6, minmax(0, 1fr)); max-width: none; }
  .scale.is-long .scale-end { grid-row: auto; grid-column: 1 / -1; }
  .scale.is-long .scale-end.is-last { text-align: left; }
}
.slider-row { display: flex; align-items: center; gap: var(--space-3); }
.slider-input { flex: 1; min-width: 8rem; accent-color: var(--accent); height: 2rem; }
.slider.is-empty .slider-input { opacity: 0.55; }
.slider.is-invalid .slider-input { outline: 1px solid var(--danger-text); outline-offset: 4px; border-radius: var(--radius); }
.slider-value { min-width: 2.5rem; text-align: right; font-weight: var(--fw-semibold); font-variant-numeric: tabular-nums; }
.slider-hint { margin: var(--space-1) 0 0; font-size: var(--fs-sm); color: var(--text-muted); }
.choice-list { display: flex; flex-direction: column; gap: 6px; }
.choice-option { display: flex; align-items: center; gap: 8px; font-weight: normal; cursor: pointer; min-height: var(--answer-height, 34px);
  padding: 4px 12px; border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface); }
.ranking-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 6px; }
.ranking-item {
  display: flex; align-items: center; gap: var(--space-2);
  padding: 6px 10px; border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2);
}
.ranking-pos { font-weight: var(--fw-semibold); min-width: 24px; }
.multi-hint { color: var(--text-muted); font-size: var(--fs-xs); }
.choice-option:not(.choice-exclusive) + .choice-exclusive { margin-top: var(--space-2); }
.date-input { max-width: 260px; }
.ranking-label { flex: 1; }
</style>
