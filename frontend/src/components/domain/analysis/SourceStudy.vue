<template>
  <StudySelect :id="`src-event-${step.id}`" v-model="step.event" class="flex-2" testId="builder-study" tour="builder-study"
               @update:modelValue="Object.assign(step, { group: '', page_group: '' })" />
  <div class="form-group">
    <label :for="`src-group-${step.id}`">{{ $t('analysis.group') }}</label>
    <select :id="`src-group-${step.id}`" v-model="step.group" class="form-control" :disabled="!step.event">
      <option value="">{{ $t('analysis.all_groups') }}</option>
      <option v-for="group in lists.groupsOf(step.event)" :key="group.id" :value="String(group.id)">{{ group.name }}</option>
    </select>
  </div>
  <div class="form-group">
    <label :for="`src-phase-${step.id}`">{{ $t('analysis.phase') }}</label>
    <select :id="`src-phase-${step.id}`" v-model="step.page_group" class="form-control" :disabled="!step.event">
      <option value="">{{ $t('analysis.all_phases') }}</option>
      <option v-for="phase in lists.phasesOf(step.event)" :key="phase.id" :value="String(phase.id)">{{ phase.name }}</option>
    </select>
  </div>
  <template v-if="step.kind !== 'answers'">
    <div class="form-group">
      <label :for="`src-stream-${step.id}`">{{ $t('builder.source.stream_type') }}</label>
      <input :id="`src-stream-${step.id}`" v-model.trim="step.stream_type" class="form-control" :list="`src-streams-${step.id}`" />
      <datalist :id="`src-streams-${step.id}`">
        <option v-for="entry in data.streams.value" :key="entry.type" :value="entry.type" />
      </datalist>
    </div>
    <div class="form-group">
      <label :for="`src-channel-${step.id}`">{{ $t('builder.source.channel') }}</label>
      <select :id="`src-channel-${step.id}`" v-model.number="step.channel" class="form-control">
        <option v-for="(channelName, number) in data.channelNames.value" :key="number" :value="number">{{ channelName }}</option>
      </select>
    </div>
    <template v-if="step.kind === 'eeg'">
      <div class="form-group">
        <label :for="`src-band-${step.id}`">{{ $t('builder.source.band') }}</label>
        <select :id="`src-band-${step.id}`" v-model="step.band" class="form-control" data-testid="builder-band">
          <option v-for="band in bands.bands.value" :key="band.key" :value="band.key">{{ bands.labelWithRange(band) }}</option>
          <option :value="ALL_BANDS">{{ $t('builder.source.all_bands') }}</option>
        </select>
      </div>
      <label class="checkbox-line">
        <input v-model="step.relative" type="checkbox" /> {{ $t('builder.source.relative') }}
      </label>
    </template>
    <div v-if="questions.length || step.condition_question" class="form-group flex-2">
      <label :for="`src-cond-${step.id}`">{{ $t('builder.source.condition') }}</label>
      <select :id="`src-cond-${step.id}`" v-model="step.condition_question" class="form-control" data-testid="builder-condition">
        <option value="">{{ $t('builder.chart.none') }}</option>
        <option v-for="question in questions" :key="question.id" :value="String(question.id)">{{ question.name }}</option>
      </select>
    </div>
    <div class="form-group flex-2">
      <label :for="`src-excl-${step.id}`">{{ $t('builder.source.exclude') }}</label>
      <input :id="`src-excl-${step.id}`" v-model.lazy.trim="step.exclude" class="form-control" maxlength="60"
             :placeholder="$t('builder.source.exclude_example')" data-testid="builder-exclude" />
    </div>
    <div v-if="step.exclude" class="form-group">
      <label :for="`src-buf-${step.id}`">{{ $t('builder.source.exclude_buffer') }}</label>
      <NumberInput :id="`src-buf-${step.id}`" v-model="step.exclude_buffer" lazy :min="0" :max="MAX_EXCLUDE_BUFFER"
                   data-testid="builder-exclude-buffer" />
    </div>
  </template>
</template>

<script setup>
import NumberInput from '@/components/ui/NumberInput.vue'
import { useBlock, useBuilder } from '@/composables/analysis/context'
import { ALL_BANDS, MAX_EXCLUDE_BUFFER } from '@/utils/analysis'
import StudySelect from './StudySelect.vue'

const { lists, bands, data } = useBuilder()
const { step } = useBlock()
const questions = data.stimulusQuestions
</script>

<style scoped>
.checkbox-line { display: flex; gap: var(--space-2); align-items: center; }
</style>
