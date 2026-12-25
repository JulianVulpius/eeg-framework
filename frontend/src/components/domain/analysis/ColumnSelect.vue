<template>
  <div class="form-group">
    <label :for="id">{{ label }}</label>
    <select :id="id" v-model="chosen" class="form-control" :data-testid="testId">
      <option value="">{{ $t(empty) }}</option>
      <option v-for="column in columns" :key="column.key" :value="column.key">{{ texts.columnLabel(column) }}</option>
    </select>
  </div>
</template>

<script setup>
import { useBuilder } from '@/composables/analysis/context'

defineProps({
  id: { type: String, required: true },
  label: { type: String, required: true },
  columns: { type: Array, required: true },
  empty: { type: String, default: 'actions.select' },
  testId: { type: String, default: undefined }
})
const chosen = defineModel({ type: String, default: '' })
const { texts } = useBuilder()
</script>
