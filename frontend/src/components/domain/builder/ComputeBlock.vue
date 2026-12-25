<template>
  <div class="step-body">
    <div class="form-columns">
      <div class="form-group flex-2">
        <label :for="`c-kind-${step.id}`">{{ $t('builder.compute.kind') }}</label>
        <select :id="`c-kind-${step.id}`" v-model="step.kind" class="form-control">
          <option v-for="kind in COMPUTE_KINDS" :key="kind" :value="kind">{{ $t(`builder.compute.kinds.${kind}`) }}</option>
        </select>
      </div>
      <div class="form-group flex-2">
        <label :for="`c-name-${step.id}`">{{ $t('builder.compute.name') }}</label>
        <input :id="`c-name-${step.id}`" v-model="step.name" class="form-control" maxlength="80" />
      </div>
    </div>

    <template v-if="['mean', 'sum'].includes(step.kind)">
      <ColumnChecks v-model="step.columns" :label="$t('builder.compute.columns')" :columns="numberColumns" />
      <div v-if="step.kind === 'mean' && step.columns?.length > 1" class="form-group min-valid">
        <label :for="`c-min-${step.id}`">{{ $t('builder.compute.min_valid') }}</label>
        <input :id="`c-min-${step.id}`" v-model="step.min_valid" type="number" min="1" :max="step.columns.length" class="form-control"
               :placeholder="$t('builder.compute.min_valid_all', { n: step.columns.length })" data-testid="builder-min-valid" />
        <p class="hint-text m-0">{{ $t('builder.compute.min_valid_hint') }}</p>
      </div>
    </template>

    <div v-else class="form-columns">
      <ColumnSelect v-for="slot in slots" :id="`c-col-${step.id}-${slot}`" :key="slot" class="flex-2" :modelValue="step.columns[slot] || ''"
                    :label="$t(slot === 0 ? 'builder.compute.first' : 'builder.compute.second')"
                    :columns="step.kind === 'recode' ? columns : numberColumns" testId="builder-compute-column"
                    @update:modelValue="key => setColumn(slot, key)" />
      <template v-if="step.kind === 'reverse'">
        <div class="form-group">
          <label :for="`c-low-${step.id}`">{{ $t('builder.compute.low') }}</label>
          <input :id="`c-low-${step.id}`" v-model.number="step.low" type="number" class="form-control" />
        </div>
        <div class="form-group">
          <label :for="`c-high-${step.id}`">{{ $t('builder.compute.high') }}</label>
          <input :id="`c-high-${step.id}`" v-model.number="step.high" type="number" class="form-control" />
        </div>
      </template>
      <div v-if="step.kind === 'rank'" class="form-group flex-2">
        <label :for="`c-dir-${step.id}`">{{ $t('builder.compute.direction') }}</label>
        <select :id="`c-dir-${step.id}`" v-model="step.direction" class="form-control">
          <option value="desc">{{ $t('builder.compute.rank_desc') }}</option>
          <option value="asc">{{ $t('builder.compute.rank_asc') }}</option>
        </select>
      </div>
      <template v-if="step.kind === 'baseline'">
        <ColumnSelect :id="`c-cond-${step.id}`" v-model="step.condition" class="flex-2" :label="$t('builder.compute.condition')"
                      :columns="columns" testId="builder-baseline-condition" />
        <div class="form-group">
          <label :for="`c-ref-${step.id}`">{{ $t('builder.compute.reference') }}</label>
          <input :id="`c-ref-${step.id}`" v-model="step.reference" class="form-control" :list="`c-refs-${step.id}`"
                 data-testid="builder-baseline-reference" />
          <datalist :id="`c-refs-${step.id}`">
            <option v-for="value in valuesOf(step.condition)" :key="value" :value="value" />
          </datalist>
        </div>
        <div class="form-group">
          <label :for="`c-mode-${step.id}`">{{ $t('builder.compute.mode') }}</label>
          <select :id="`c-mode-${step.id}`" v-model="step.mode" class="form-control">
            <option value="difference">{{ $t('builder.compute.mode_difference') }}</option>
            <option value="percent">{{ $t('builder.compute.mode_percent') }}</option>
          </select>
        </div>
      </template>
      <div v-if="step.kind === 'bins'" class="form-group flex-2">
        <label :for="`c-cuts-${step.id}`">{{ $t('builder.compute.cuts') }}</label>
        <input :id="`c-cuts-${step.id}`" v-model="step.cuts" class="form-control" placeholder="18 30 50" data-testid="builder-cuts" />
      </div>
      <div v-if="step.kind === 'recode'" class="form-group full-width">
        <label :for="`c-map-${step.id}`">{{ $t('builder.compute.map') }}</label>
        <input :id="`c-map-${step.id}`" v-model="step.map" class="form-control" :placeholder="$t('builder.compute.map_example')"
               data-testid="builder-map" />
      </div>
    </div>

    <ColumnChecks v-if="GROUPED.includes(step.kind)" v-model="step.by" :columns="columns" :max="3"
                  :label="$t(`builder.compute.by.${step.kind === 'baseline' ? 'baseline' : 'other'}`)" />
    <p v-if="te(`builder.compute.notes.${step.kind}`)" class="hint-text m-0">{{ $t(`builder.compute.notes.${step.kind}`) }}</p>
    <p class="hint-text m-0">{{ $t('builder.compute.note') }}</p>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useBlock } from '@/composables/builder/context'
import { COMPUTE_KINDS, GROUPED } from '@/utils/analysisBuilder'
import ColumnChecks from './ColumnChecks.vue'
import ColumnSelect from './ColumnSelect.vue'

const { te } = useI18n()
const { step, columns, numberColumns, valuesOf } = useBlock()
const slots = computed(() => (['difference', 'ratio'].includes(step.kind) ? [0, 1] : [0]))

const setColumn = (slot, key) => {
  const [first = '', ...others] = step.columns || []
  step.columns = slot === 0 ? [key, ...others] : [first, key]
}
</script>

<style scoped>
.min-valid { max-width: 26rem; margin-top: var(--space-3); }
</style>
