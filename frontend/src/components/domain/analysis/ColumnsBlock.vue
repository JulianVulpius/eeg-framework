<template>
  <div class="step-body">
    <ColumnChecks v-model="step.keep" :label="$t('builder.columns.keep')" :columns="columns" />
    <details v-if="kept.length" class="rename" data-testid="builder-rename">
      <summary>{{ $t('builder.columns.rename') }}</summary>
      <div class="rename-grid">
        <div v-for="column in kept" :key="column.key" class="form-group">
          <label :for="`r-${step.id}-${column.key}`">{{ texts.columnLabel(column) }}</label>
          <input :id="`r-${step.id}-${column.key}`" :value="step.rename?.[column.key] || ''" class="form-control" maxlength="80"
                 :placeholder="$t('builder.columns.rename_same')" @input="rename(column.key, $event.target.value)" />
        </div>
      </div>
    </details>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useBlock, useBuilder } from '@/composables/analysis/context'
import ColumnChecks from './ColumnChecks.vue'

const { texts } = useBuilder()
const { step, columns } = useBlock()
const kept = computed(() => columns.value.filter(column => step.keep?.includes(column.key)))

const rename = (key, name) => {
  const names = { ...step.rename, [key]: name }
  if (!name.trim()) delete names[key]
  step.rename = names
}
</script>

<style scoped>
.rename { margin-top: var(--space-2); }
.rename summary { cursor: pointer; color: var(--text-muted); margin-bottom: var(--space-2); }
.rename-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr)); gap: var(--space-2) var(--space-3); }
.rename-grid .form-group { margin: 0; }
</style>
