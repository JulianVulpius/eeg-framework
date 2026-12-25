<template>
  <div class="test-result" data-testid="builder-test-result">
    <p class="test-sentence">{{ tests.sentence(result.test, step, titleOf) }}</p>
    <p class="test-verdict" :class="{ 'is-found': tests.isFound(result.test) }">{{ tests.verdict(result.test) }}</p>
    <BuilderTable :table="tables.sides" :count="false" />
    <BuilderTable :table="tables.result" :count="false" />
    <details class="chart-table">
      <summary>{{ $t('builder.test.show_table') }}</summary>
      <BuilderTable :table="result.table" />
    </details>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import BuilderTable from '@/components/domain/analysis/BuilderTable.vue'
import { useBlock } from '@/composables/analysis/context'
import { useTestTexts } from '@/composables/analysis/useTestTexts'

const { step, result, titleOf } = useBlock()
const tests = useTestTexts()
const tables = computed(() => tests.tables(result.value.test, step, titleOf))
</script>

<style scoped>
.test-sentence { margin: var(--space-2) 0 var(--space-1); font-weight: var(--fw-medium); }
.test-verdict { margin: 0 0 var(--space-2); padding: var(--space-2) var(--space-3); border-left: 3px solid var(--border);
  background: var(--surface-2);
  border-radius: var(--radius); }
.test-verdict.is-found { border-left-color: var(--accent); }
</style>
