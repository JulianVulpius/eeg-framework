<template>
  <div class="step-body">
    <div class="form-columns">
      <div class="form-group flex-2">
        <label :for="`j-kind-${step.id}`">{{ $t('builder.join.kind') }}</label>
        <select :id="`j-kind-${step.id}`" v-model="step.kind" class="form-control" data-testid="builder-join-kind" @change="startAgain">
          <option v-for="kind in JOIN_KINDS" :key="kind" :value="kind">
            {{ $t(kind === 'analysis' ? 'builder.join.kind_analysis' : `builder.source.kinds.${kind}`) }}
          </option>
        </select>
      </div>
      <div v-if="step.kind === 'analysis'" class="form-group flex-2">
        <label :for="`j-recipe-${step.id}`">{{ $t('builder.join.analysis') }}</label>
        <select :id="`j-recipe-${step.id}`" v-model="step.recipe" class="form-control" data-testid="builder-join-analysis" @change="startAgain">
          <option value="">{{ $t('actions.select') }}</option>
          <option v-for="other in second.otherChoices.value" :key="other.id" :value="String(other.id)">{{ other.name }}</option>
        </select>
      </div>
      <div v-else-if="step.kind === 'practice'" class="form-group flex-2">
        <label :for="`j-practice-${step.id}`">{{ $t('builder.practice.which') }}</label>
        <select :id="`j-practice-${step.id}`" v-model="step.practice" class="form-control" data-testid="builder-join-practice" @change="startAgain">
          <option v-for="name in PRACTICE_TABLES" :key="name" :value="name">{{ $t(`builder.practice.tables.${name}`) }}</option>
        </select>
      </div>
      <template v-else>
        <StudySelect :id="`j-event-${step.id}`" v-model="step.event" class="flex-2" testId="builder-join-study"
                     :empty="source.event ? 'builder.join.same_study' : 'analysis.choose_study'" @update:modelValue="step.page_group = ''" />
        <div class="form-group">
          <label :for="`j-phase-${step.id}`">{{ $t('analysis.phase') }}</label>
          <select :id="`j-phase-${step.id}`" v-model="step.page_group" class="form-control" :disabled="!event">
            <option value="">{{ $t('analysis.all_phases') }}</option>
            <option v-for="phase in lists.phasesOf(event)" :key="phase.id" :value="String(phase.id)">{{ phase.name }}</option>
          </select>
        </div>
      </template>
      <div v-if="step.kind === 'eeg'" class="form-group">
        <label :for="`j-band-${step.id}`">{{ $t('builder.source.band') }}</label>
        <select :id="`j-band-${step.id}`" v-model="step.band" class="form-control">
          <option v-for="band in bands.bands.value" :key="band.key" :value="band.key">{{ bands.labelWithRange(band) }}</option>
        </select>
      </div>
    </div>

    <template v-if="other">
      <p class="field-label">{{ $t('builder.join.on') }}</p>
      <div v-for="(pair, slot) in pairs" :key="slot" class="form-columns join-pair">
        <ColumnSelect :id="`j-left-${step.id}-${slot}`" class="flex-2" :modelValue="pair.left" :label="$t('builder.join.left')" :columns="columns"
                      :empty="slot ? 'builder.chart.none' : 'actions.select'" :testId="`builder-join-left-${slot}`"
                      @update:modelValue="key => setPair(slot, { left: key })" />
        <span class="join-equals" aria-hidden="true">=</span>
        <ColumnSelect :id="`j-right-${step.id}-${slot}`" class="flex-2" :modelValue="pair.right" :label="$t('builder.join.right')"
                      :columns="other.columns" :empty="slot ? 'builder.chart.none' : 'actions.select'" :testId="`builder-join-right-${slot}`"
                      @update:modelValue="key => setPair(slot, { right: key })" />
      </div>
      <div class="form-columns">
        <div class="form-group flex-2">
          <label :for="`j-how-${step.id}`">{{ $t('builder.join.how') }}</label>
          <select :id="`j-how-${step.id}`" v-model="step.how" class="form-control">
            <option v-for="how in JOIN_HOW" :key="how" :value="how">{{ $t(`builder.join.hows.${how}`) }}</option>
          </select>
        </div>
      </div>
      <details class="join-take">
        <summary>{{ $t('builder.join.take', { n: step.take?.length || offered.length }) }}</summary>
        <ColumnChecks v-model="step.take" :columns="offered" />
        <p class="hint-text m-0">{{ $t('builder.join.take_hint') }}</p>
      </details>
    </template>
    <p class="hint-text m-0">{{ $t(step.kind === 'analysis' ? 'builder.join.note_analysis' : 'builder.join.note') }}</p>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useBlock, useBuilder } from '@/composables/builder/context'
import { JOIN_HOW, JOIN_KINDS, MAX_JOIN_KEYS, PRACTICE_TABLES, defaultJoinKeys, joinOffered } from '@/utils/analysisBuilder'
import ColumnChecks from './ColumnChecks.vue'
import ColumnSelect from './ColumnSelect.vue'
import StudySelect from './StudySelect.vue'

const { source, second, lists, bands } = useBuilder()
const { step, columns, tableAbove } = useBlock()
const event = computed(() => second.eventOf(step))
const other = computed(() => second.tableOf(step))

const pairs = computed(() => {
  const chosen = (step.on || []).filter(pair => pair && (pair.left || pair.right))
  const suggested = tableAbove.value && other.value ? defaultJoinKeys(tableAbove.value, other.value) : []
  return [...(chosen.length ? chosen : suggested), { left: '', right: '' }].slice(0, MAX_JOIN_KEYS)
})
const offered = computed(() => {
  if (!other.value || !tableAbove.value) return []
  return joinOffered(tableAbove.value, other.value, pairs.value.filter(pair => pair.left && pair.right))
})

const setPair = (slot, change) => {
  const changed = pairs.value.map((pair, index) => ({ ...pair, ...(index === slot && change) }))
  step.on = changed.filter(pair => pair.left || pair.right)
}
const startAgain = () => Object.assign(step, { on: [], take: [] })
</script>

<style scoped>
.join-pair { align-items: flex-end; }
.join-equals { align-self: center; font-weight: 600; color: var(--text-muted); padding-top: var(--space-4); }
.join-take { margin: var(--space-2) 0; }
.join-take summary { cursor: pointer; color: var(--text-muted); margin-bottom: var(--space-2); }
</style>
