<template>
  <span class="date-field" :class="`is-${kind}`">
    <input
      ref="field" type="text" class="form-control" :class="{ 'input-invalid': unreadable }" :value="text" :placeholder="$t(`date_input.${kind}`)"
      inputmode="numeric" autocomplete="off" :disabled="disabled" :aria-invalid="unreadable ? 'true' : null"
      @input="onType" @blur="onLeave" @keydown.enter="onLeave" v-bind="$attrs"
    />
    <span v-if="kind !== 'time' && !disabled" class="date-picker" :title="$t('date_input.pick')">
      <AppIcon name="calendar" :size="15" />
      <input
        :type="kind === 'date' ? 'date' : 'datetime-local'" class="native" tabindex="-1" aria-hidden="true" :value="readable" :min="min || null"
        :max="max || null"
        @click="openPicker" @input.stop="onPick"
      />
    </span>
    <small v-if="unreadable && hint" class="date-problem" role="alert">{{ problem }}</small>
  </span>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import { dateText, noSuchDay, parseDateText } from '@/utils/ui/dateInput'

defineOptions({ inheritAttrs: false })
const props = defineProps({
  modelValue: { type: String, default: '' },
  kind: { type: String, default: 'date' },
  min: { type: String, default: '' },
  max: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
  keepText: { type: Boolean, default: false },
  hint: { type: Boolean, default: true }
})
const emit = defineEmits(['update:modelValue', 'change'])

const { t, locale } = useI18n()
const field = ref(null)
const text = ref(dateText(props.modelValue, props.kind, locale.value))
const unreadable = ref(false)
let sent = props.modelValue || ''
let changed = false

const readable = computed(() => (/^\d{4}-\d{2}-\d{2}/.test(props.modelValue || '') ? props.modelValue : ''))
const isTooEarly = (value) => Boolean(props.min && value < props.min)
const isTooLate = (value) => Boolean(props.max && value > props.max)
const isOutside = (value) => Boolean(value) && (isTooEarly(value) || isTooLate(value))
const problem = computed(() => {
  const parsed = parseDateText(text.value, props.kind, locale.value)
  if (isOutside(parsed)) {
    const [key, limit] = isTooEarly(parsed) ? ['too_early', props.min] : ['too_late', props.max]
    return t(`date_input.${key}`, { day: dateText(limit, props.kind, locale.value) })
  }
  return t(noSuchDay(text.value) ? 'date_input.no_such_day' : 'date_input.unreadable', { form: t(`date_input.${props.kind}`) })
})

const send = (value) => {
  if (value === sent) return
  sent = value
  changed = true
  emit('update:modelValue', value)
}
const judge = (bad) => {
  unreadable.value = bad
  field.value?.setCustomValidity(bad ? problem.value : '')
}
const complete = (value) => value !== null && (props.kind === 'time' ? /^\d{1,2}:\d{2}$/ : /\d{4}/).test(text.value.trim())

const onType = (event) => {
  text.value = event.target.value
  const value = parseDateText(text.value, props.kind, locale.value)
  if (value === '' || complete(value)) {
    judge(isOutside(value))
    send(value)
  } else {
    unreadable.value = false
    field.value?.setCustomValidity(problem.value)
    send(props.keepText ? text.value : '')
  }
}
const onLeave = () => {
  const value = parseDateText(text.value, props.kind, locale.value)
  if (value !== null) {
    text.value = dateText(value, props.kind, locale.value)
    send(value)
  }
  judge(value === null || isOutside(value))
  if (changed) {
    changed = false
    emit('change', sent)
  }
}
const onPick = (event) => {
  text.value = dateText(event.target.value, props.kind, locale.value)
  judge(false)
  send(event.target.value)
  changed = false
  emit('change', event.target.value)
}
const openPicker = (event) => { try { event.target.showPicker?.() } catch {} }

watch(() => props.modelValue, (value) => {
  if ((value || '') === sent) return
  sent = value || ''
  text.value = dateText(sent, props.kind, locale.value)
  judge(false)
})
watch(locale, () => { if (!unreadable.value) text.value = dateText(sent, props.kind, locale.value) })
onMounted(() => { if (sent && parseDateText(text.value, props.kind, locale.value) === null) judge(true) })

defineExpose({ focus: () => field.value?.focus() })
</script>

<style scoped>
.date-field { position: relative; display: block; width: 100%; min-width: 0; }
.date-field > .form-control { width: 100%; font-variant-numeric: tabular-nums; }
.date-field:not(.is-time) > .form-control { padding-right: 36px; }
.date-field.is-time { max-width: 130px; }
.date-picker { position: absolute; top: 0; right: 0; width: 34px; height: min(100%, var(--answer-height, var(--control-height)));
  display: inline-flex;
  align-items: center; justify-content: center; color: var(--text-muted); border-radius: var(--radius); overflow: hidden; }
.date-picker:hover { color: var(--text); background: var(--surface-3); }
.native { position: absolute; inset: 0; width: 100%; height: 100%; min-height: 0; margin: 0; padding: 0; border: 0; opacity: 0; cursor: pointer; }
.native::-webkit-calendar-picker-indicator { position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; padding: 0; cursor: pointer; }
.date-problem { display: block; margin-top: 4px; font-size: var(--fs-xs); color: var(--danger-text); text-transform: none; letter-spacing: normal;
  font-weight: normal; }
</style>
