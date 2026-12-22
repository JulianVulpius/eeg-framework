<template>
  <div v-if="settings.length" class="addon-settings">
    <div v-for="setting in settings" :key="setting.key" class="form-group" :class="{ 'is-check': setting.type === 'boolean' }">
      <template v-if="setting.type === 'boolean'">
        <label class="checkbox-line">
          <input type="checkbox" :checked="Boolean(value(setting))" @change="set(setting, $event.target.checked)" />
          {{ setting.label }}
        </label>
      </template>
      <template v-else>
        <label :for="`${idPrefix}-${setting.key}`">{{ setting.label }}</label>
        <select v-if="setting.type === 'column'" :id="`${idPrefix}-${setting.key}`" class="form-control" :value="value(setting)"
                :data-setting="setting.key" @change="set(setting, $event.target.value)">
          <option value="">{{ setting.optional ? $t('builder.chart.none') : $t('actions.select') }}</option>
          <option v-for="column in columnsFor(setting)" :key="column.key" :value="column.key">{{ label(column) }}</option>
        </select>
        <template v-else-if="setting.type === 'marker' || setting.type === 'channel'">
          <select v-if="offered(setting).length" :id="`${idPrefix}-${setting.key}`" class="form-control" :value="value(setting)"
                  :data-setting="setting.key" @change="set(setting, $event.target.value)">
            <option value="">{{ setting.optional ? $t('builder.chart.none') : $t('actions.select') }}</option>
            <option v-for="name in offered(setting)" :key="name" :value="name">{{ name }}</option>
          </select>
          <input v-else :id="`${idPrefix}-${setting.key}`" class="form-control" :value="value(setting)" maxlength="150"
                 :data-setting="setting.key" @change="set(setting, $event.target.value)" />
        </template>
        <select v-else-if="setting.type === 'choice'" :id="`${idPrefix}-${setting.key}`" class="form-control" :value="value(setting)"
                :data-setting="setting.key" @change="set(setting, $event.target.value)">
          <option v-for="option in setting.options" :key="option" :value="option">{{ option }}</option>
        </select>
        <input v-else-if="setting.type === 'integer' || setting.type === 'number'" :id="`${idPrefix}-${setting.key}`" type="number"
               class="form-control" :value="value(setting)" :min="setting.min ?? undefined" :max="setting.max ?? undefined"
               :step="setting.type === 'integer' ? 1 : 'any'" :data-setting="setting.key" @change="set(setting, $event.target.value)" />
        <input v-else :id="`${idPrefix}-${setting.key}`" class="form-control" :value="value(setting)" maxlength="500"
               :data-setting="setting.key" @change="set(setting, $event.target.value)" />
      </template>
      <p v-if="setting.help" class="hint-text m-0">{{ setting.help }}</p>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

const props = defineProps({
  manifest: { type: Object, default: null },
  modelValue: { type: Object, default: () => ({}) },
  columns: { type: Array, default: () => [] },
  markers: { type: Array, default: () => [] },
  channels: { type: Array, default: () => [] },
  idPrefix: { type: String, default: 'addon-setting' }
})
const emit = defineEmits(['update:modelValue'])
const { t, te } = useI18n()

const settings = computed(() => props.manifest?.settings || [])
const value = (setting) => {
  const given = props.modelValue?.[setting.key]
  return given === undefined || given === null ? setting.default ?? '' : given
}
const columnsFor = (setting) => props.columns.filter(column => !setting.numbers || column.type === 'number')
const offered = (setting) => {
  const names = setting.type === 'marker' ? props.markers : props.channels
  const chosen = value(setting)
  return names.length && chosen && !names.includes(chosen) ? [chosen, ...names] : names
}
const label = (column) => (column.labelKey && te(column.labelKey) ? t(column.labelKey) : column.label)
const set = (setting, raw) => {
  let next = raw
  if (setting.type === 'integer' || setting.type === 'number') next = raw === '' ? '' : Number(String(raw).replace(',', '.'))
  emit('update:modelValue', { ...(props.modelValue || {}), [setting.key]: next })
}
</script>

<style scoped>
.addon-settings { display: flex; flex-wrap: wrap; gap: var(--space-3); align-items: flex-end; margin-top: var(--space-3); }
.addon-settings .form-group { flex: 1 1 14rem; margin: 0; }
.addon-settings .is-check { flex-basis: 100%; }
.checkbox-line { display: flex; gap: var(--space-2); align-items: center; }
</style>
