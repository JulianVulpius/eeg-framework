<template>
  <div v-for="question in shownOf(definitions, values)" :key="question.id" class="form-group">
    <label :id="`${idPrefix}-label-${question.id}`" :for="`${idPrefix}-${question.id}`">
      {{ question.name }}<span v-if="mustAnswer(question)" class="required-mark"> *</span>
    </label>
    <MetadataValueInput v-model="values[question.id]" :def="question" :required="mustAnswer(question)" :invalid="!!problems?.[question.id]"
                        :input-id="`${idPrefix}-${question.id}`" :label-id="`${idPrefix}-label-${question.id}`" @input="$emit('typed', question.id)" />
    <BaseInputError :message="problems?.[question.id]" />
    <small v-if="question.description" class="hint-text">{{ question.description }}</small>
  </div>
</template>

<script setup>
import BaseInputError from '@/components/ui/BaseInputError.vue'
import MetadataValueInput from '@/components/ui/MetadataValueInput.vue'
import { shownOf } from '@/utils/forms/conditions'

const props = defineProps({
  definitions: { type: Array, required: true },
  idPrefix: { type: String, required: true },
  problems: { type: Object, default: null }
})
defineEmits(['typed'])
const values = defineModel({ type: Object, required: true })

const mustAnswer = (question) => !!props.problems && question.is_required !== false
</script>

<style scoped>
.required-mark { color: var(--danger-text); }
</style>
