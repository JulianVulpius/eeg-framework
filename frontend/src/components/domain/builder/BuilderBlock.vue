<template>
  <li class="card builder-step" :class="{ 'has-error': result.error }" :data-type="step.type" :data-testid="`builder-step-${index}`">
    <header class="step-head">
      <span class="step-number" aria-hidden="true">{{ index + 1 }}</span>
      <span class="step-icon" aria-hidden="true"><AppIcon :name="BLOCK_ICONS[step.type] || 'blocks'" :size="18" /></span>
      <div class="step-title-box">
        <h2 class="step-title">{{ builder.titleOf(step) }}</h2>
        <p class="step-desc">{{ builder.descriptionOf(step) }}</p>
      </div>
      <div v-if="index > 0" class="step-tools">
        <button type="button" class="btn-icon" :disabled="index === 1" :title="$t('builder.move_up')" :aria-label="$t('builder.move_up')"
                @click="$emit('move', -1)"><AppIcon name="arrowUp" /></button>
        <button type="button" class="btn-icon" :disabled="isLast" :title="$t('builder.move_down')" :aria-label="$t('builder.move_down')"
                @click="$emit('move', 1)"><AppIcon name="arrowDown" /></button>
        <button type="button" class="btn-icon danger" :title="$t('builder.remove')" :aria-label="$t('builder.remove')" data-testid="builder-remove"
                @click="$emit('remove')"><AppIcon name="x" /></button>
      </div>
    </header>
    <component :is="SETTINGS[step.type]" v-if="SETTINGS[step.type]" />
    <div v-else class="step-body"><p class="hint-text m-0">{{ $t('builder.errors.unknown_block') }}</p></div>
    <BlockResult />
  </li>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'
import { provideBlock, useBuilder } from '@/composables/builder/context'
import { BLOCK_ICONS } from '@/utils/analysisBuilder'
import AddonBlock from './AddonBlock.vue'
import BlockResult from './BlockResult.vue'
import ChartBlock from './ChartBlock.vue'
import ColumnsBlock from './ColumnsBlock.vue'
import ComputeBlock from './ComputeBlock.vue'
import FilterBlock from './FilterBlock.vue'
import JoinBlock from './JoinBlock.vue'
import ReshapeBlock from './ReshapeBlock.vue'
import SortBlock from './SortBlock.vue'
import SourceBlock from './SourceBlock.vue'
import SummarizeBlock from './SummarizeBlock.vue'
import TestBlock from './TestBlock.vue'

const SETTINGS = {
  source: SourceBlock, filter: FilterBlock, columns: ColumnsBlock, compute: ComputeBlock, reshape: ReshapeBlock,
  summarize: SummarizeBlock, join: JoinBlock, sort: SortBlock, chart: ChartBlock, test: TestBlock, addon: AddonBlock
}

const props = defineProps({
  step: { type: Object, required: true },
  index: { type: Number, required: true },
  isLast: { type: Boolean, default: false }
})
defineEmits(['move', 'remove'])
const builder = useBuilder()
const { result } = provideBlock(props)
</script>

<style scoped>
.builder-step { position: relative; min-width: 0; }
.builder-step + .builder-step::before {
  content: ''; position: absolute; top: calc(-1 * var(--space-3) - 0.25rem); left: 1.5rem; width: 0.85rem; height: 0.85rem;
  background-color: var(--text-faint);
  -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 4v16'/%3E%3Cpath d='M6 14l6 6 6-6'/%3E%3C/svg%3E") no-repeat center / contain;
  mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 4v16'/%3E%3Cpath d='M6 14l6 6 6-6'/%3E%3C/svg%3E") no-repeat center / contain;
}
.builder-step.has-error { border-color: var(--danger-border); }
.step-head { display: flex; gap: var(--space-3); align-items: flex-start; }
.step-number { flex: none; width: 1.75rem; height: 1.75rem; border-radius: var(--radius-full); background: var(--accent); color: var(--on-accent);
  display: inline-flex; align-items: center; justify-content: center; font-weight: var(--fw-semibold); font-size: var(--fs-sm); }
.step-icon { display: inline-flex; align-items: center; height: 1.75rem; color: var(--accent-text); }
.step-title-box { flex: 1; min-width: 0; }
.step-title { font-size: var(--fs-md); margin: 0; }
.step-desc { margin: var(--space-1) 0 0; color: var(--text-muted); font-size: var(--fs-sm); }
.step-tools { display: flex; gap: var(--space-1); }
.btn-icon { border: 1px solid var(--border); background: var(--surface); border-radius: var(--radius-sm); min-width: 2rem; min-height: 2rem;
  cursor: pointer; color: var(--text); }
.btn-icon:disabled { opacity: 0.4; cursor: default; }
.btn-icon.danger:hover { color: var(--danger-text); border-color: var(--danger-border); }
</style>
<style>
.builder-step .step-body { margin-top: var(--space-3); }
.builder-step .form-columns { display: flex; flex-wrap: wrap; gap: var(--space-3); align-items: flex-end; }
.builder-step .form-columns .form-group { flex: 1 1 10rem; margin: 0; }
.builder-step .form-columns .flex-2 { flex: 2 1 14rem; }
.builder-step .full-width { flex-basis: 100%; }
.builder-step .form-columns .form-group.full-width { flex: 1 1 100%; }
.builder-step .field-label { margin: var(--space-3) 0 var(--space-1); font-weight: var(--fw-medium); }
</style>
