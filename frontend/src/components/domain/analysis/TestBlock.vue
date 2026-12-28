<template>
  <div class="step-body">
    <div class="form-columns">
      <div class="form-group flex-2">
        <label :for="`t-kind-${step.id}`">{{ $t('builder.test.kind') }}</label>
        <select :id="`t-kind-${step.id}`" v-model="step.kind" class="form-control" data-testid="builder-test-kind">
          <option v-for="kind in TEST_KINDS" :key="kind" :value="kind">{{ $t(`builder.test.kinds.${kind}`) }}</option>
        </select>
      </div>
      <template v-if="COLUMN_TESTS.includes(step.kind) || step.kind === 'chi2'">
        <ColumnSelect v-for="slot in ['first', 'second']" :id="`t-${slot}-${step.id}`" :key="slot" v-model="step[slot]" class="flex-2"
                      :label="$t(step.kind === 'chi2' ? `builder.test.cat_${slot}` : `builder.test.${slot}`)"
                      :columns="step.kind === 'chi2' ? columns : numberColumns" :testId="`builder-test-${slot}`" />
      </template>
      <ColumnSelect v-if="step.kind === 'onesample' || GROUP_TESTS.includes(step.kind)" :id="`t-value-${step.id}`" v-model="step.value"
                    class="flex-2" :label="$t('builder.test.value')" :columns="numberColumns" testId="builder-test-value" />
      <div v-if="step.kind === 'onesample'" class="form-group">
        <label :for="`t-mu-${step.id}`">{{ $t('builder.test.mu') }}</label>
        <NumberInput :id="`t-mu-${step.id}`" v-model="step.mu" keep-text :class="{ 'input-invalid': result.error?.code === 'enter_value' }"
                     data-testid="builder-test-mu" />
      </div>
      <template v-if="GROUP_TESTS.includes(step.kind)">
        <ColumnSelect :id="`t-group-${step.id}`" class="flex-2" :modelValue="step.group" testId="builder-test-group" :columns="columns"
                      :label="$t(step.kind === 'anova' ? 'builder.test.groups' : 'builder.test.group')"
                      @update:modelValue="key => Object.assign(step, { group: key, a: '', b: '' })" />
        <template v-if="step.kind !== 'anova' && (groups.length > 2 || step.a || step.b)">
          <div v-for="side in ['a', 'b']" :key="side" class="form-group">
            <label :for="`t-${side}-${step.id}`">{{ $t(`builder.test.side_${side}`) }}</label>
            <select :id="`t-${side}-${step.id}`" v-model="step[side]" class="form-control" :data-testid="`builder-test-${side}`">
              <option value="">{{ $t('actions.select') }}</option>
              <option v-for="name in groups" :key="name" :value="name">{{ name }}</option>
            </select>
          </div>
        </template>
      </template>
    </div>
    <ColumnChecks v-if="step.kind === 'cronbach'" v-model="step.columns" :label="$t('builder.test.items')" :columns="numberColumns" />
    <p class="hint-text m-0">{{ $t(`builder.test.notes.${step.kind}`) }}</p>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import NumberInput from '@/components/ui/NumberInput.vue'
import { useBlock } from '@/composables/analysis/context'
import { COLUMN_TESTS, GROUP_TESTS, TEST_KINDS, testGroups } from '@/utils/analysis'
import ColumnChecks from './ColumnChecks.vue'
import ColumnSelect from './ColumnSelect.vue'

const { step, columns, numberColumns, tableAbove, result } = useBlock()
const groups = computed(() => {
  const isThere = columns.value.some(column => column.key === step.group)
  return step.value && isThere ? testGroups(tableAbove.value, step) : []
})
</script>
