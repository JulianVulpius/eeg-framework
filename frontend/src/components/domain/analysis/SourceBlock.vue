<template>
  <div class="step-body form-columns">
    <div class="form-group">
      <label :for="`src-kind-${step.id}`">{{ $t('builder.source.kind') }}</label>
      <select :id="`src-kind-${step.id}`" v-model="step.kind" class="form-control" data-testid="builder-source-kind">
        <option v-for="kind in kinds" :key="kind" :value="kind">{{ $t(`builder.source.kinds.${kind}`) }}</option>
      </select>
    </div>
    <RecordingSource v-if="step.kind === 'recording'" :step="step" :addons="addons.recordings.value" :examples="addons.recordingExamples.value"
                     :events="lists.events.value" :groups="lists.groupsOf(step.event)" :phases="lists.phasesOf(step.event)"
                     :errorText="texts.errorText" @install="addons.install" @result="found => keepPictures(step, found)" />
    <SourceAddon v-else-if="step.kind === 'addon'" />
    <div v-else-if="step.kind === 'practice'" class="form-group flex-2">
      <label :for="`src-practice-${step.id}`">{{ $t('builder.practice.which') }}</label>
      <select :id="`src-practice-${step.id}`" v-model="step.practice" class="form-control" data-testid="builder-practice">
        <option v-for="name in PRACTICE_TABLES" :key="name" :value="name">{{ $t(`builder.practice.tables.${name}`) }}</option>
      </select>
    </div>
    <SourceStudy v-else />
    <p class="hint-text full-width m-0">{{ $t(`builder.source.kinds_help.${step.kind}`) }}</p>
    <p v-if="['heartrate', 'eeg'].includes(step.kind) && step.exclude" class="hint-text full-width m-0">{{ $t('builder.source.exclude_help') }}</p>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import RecordingSource from '@/components/domain/analysis/RecordingSource.vue'
import { useBlock, useBuilder } from '@/composables/analysis/context'
import { useAuth } from '@/composables/useAuth'
import { PRACTICE_TABLES, SOURCE_KINDS } from '@/utils/analysis'
import SourceAddon from './SourceAddon.vue'
import SourceStudy from './SourceStudy.vue'

const auth = useAuth()
const { addons, lists, texts, keepPictures } = useBuilder()
const { step } = useBlock()
const kinds = computed(() => (
  auth.can('recording_addons', 'view') || step.kind === 'recording' ? SOURCE_KINDS : SOURCE_KINDS.filter(kind => kind !== 'recording')))
</script>
