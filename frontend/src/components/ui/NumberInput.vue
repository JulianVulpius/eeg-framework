<template>
  <span class="number-field">
    <input
      ref="field" type="text" class="form-control" :class="{ 'input-invalid': isMarked }" :value="typed" autocomplete="off"
      :inputmode="inputMode" :aria-invalid="isMarked ? 'true' : null" v-bind="$attrs" @input="onType" @change="onLeave"
    />
    <small v-if="isMarked" class="number-problem" role="alert">{{ problem }}</small>
  </span>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { validateValue } from '@/utils/forms/metadataValues'
import { numberIn } from '@/utils/forms/numbers'
import { shownNumber } from '@/utils/numberText'

defineOptions({ inheritAttrs: false })
const props = defineProps({
  modelValue: { type: [Number, String], default: '' },
  whole: { type: Boolean, default: false },
  min: { type: Number, default: null },
  max: { type: Number, default: null },
  lazy: { type: Boolean, default: false },
  keepText: { type: Boolean, default: false }
})
const emit = defineEmits(['update:modelValue'])

const { t, locale } = useI18n()
const field = ref(null)
const typed = ref(shownNumber(props.modelValue, locale.value))
const isLeft = ref(false)
let sent = props.modelValue

const kind = computed(() => (props.whole ? 'INTEGER' : 'FLOAT'))
const inputMode = computed(() => {
  if (props.min === null || props.min < 0) return 'text'
  return props.whole ? 'numeric' : 'decimal'
})
const problem = computed(() => (props.keepText
  ? '' : validateValue({ expected_data_type: kind.value, min_value: props.min, max_value: props.max }, typed.value, false, t)))
const isMarked = computed(() => isLeft.value && Boolean(problem.value))

const textItself = () => (props.keepText ? typed.value.trim() : '')
const send = () => emit('update:modelValue', sent)
const read = () => {
  const number = numberIn(typed.value, kind.value)
  sent = Number.isNaN(number) ? textItself() : number
}
const onType = (event) => {
  typed.value = event.target.value
  isLeft.value = false
  read()
  if (!props.lazy) send()
}
const showAsUnderstood = () => { if (sent !== '') typed.value = shownNumber(sent, locale.value) }
const onLeave = () => {
  isLeft.value = true
  showAsUnderstood()
  if (props.lazy) send()
}

watch(locale, showAsUnderstood)
watch(kind, () => { read(); send() })
watch(problem, (text) => field.value?.setCustomValidity(text))
watch(() => props.modelValue, (value) => {
  if (value === sent) return
  sent = value
  isLeft.value = false
  typed.value = shownNumber(value, locale.value)
})
</script>

<style scoped>
.number-field { display: block; min-width: 0; }
.number-problem { display: block; margin-top: 4px; font-size: var(--fs-xs); color: var(--danger-text); text-transform: none; letter-spacing: normal;
  font-weight: normal; }
</style>
