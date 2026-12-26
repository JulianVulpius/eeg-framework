<template>
  <p v-if="label" class="field-label">{{ label }}</p>
  <SearchableCheckboxGroup v-model="limited" :options="options" />
</template>

<script setup>
import { computed } from 'vue'
import SearchableCheckboxGroup from '@/components/ui/SearchableCheckboxGroup.vue'
import { useBuilder } from '@/composables/analysis/context'

const props = defineProps({
  columns: { type: Array, required: true },
  label: { type: String, default: '' },
  max: { type: Number, default: 0 }
})
const chosen = defineModel({ type: Array, default: () => [] })
const limited = computed({
  get: () => chosen.value || [],
  set: (keys) => { chosen.value = props.max ? keys.slice(0, props.max) : keys }
})
const { texts } = useBuilder()
const options = computed(() => props.columns.map(column => ({ id: column.key, name: texts.columnLabel(column) })))
</script>
