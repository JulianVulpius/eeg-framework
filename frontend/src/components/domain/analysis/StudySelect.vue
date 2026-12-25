<template>
  <div class="form-group">
    <label :for="id">{{ $t('analysis.study') }}</label>
    <select :id="id" v-model="chosen" class="form-control" :data-tour="tour" :data-testid="testId">
      <option value="">{{ $t(empty) }}</option>
      <option v-for="event in lists.events.value" :key="event.id" :value="String(event.id)">
        {{ event.name }}{{ event.is_practice ? ` (${$t('tour.practice_badge')})` : '' }}
      </option>
    </select>
  </div>
</template>

<script setup>
import { useBuilder } from '@/composables/analysis/context'

defineProps({
  id: { type: String, required: true },
  empty: { type: String, default: 'analysis.choose_study' },
  testId: { type: String, default: undefined },
  tour: { type: String, default: undefined }
})
const chosen = defineModel({ type: String, default: '' })
const { lists } = useBuilder()
</script>
