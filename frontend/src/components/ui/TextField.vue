<template>
  <div class="form-group" :class="$attrs.class">
    <label :for="id">{{ label }}<template v-if="required"> *</template></label>
    <textarea v-if="rows" :id="id" v-model="text" v-bind="fieldAttrs" :rows="rows"></textarea>
    <input v-else :id="id" v-model="text" v-bind="fieldAttrs" type="text" />
    <BaseInputError :message="error" />
  </div>
</template>

<script setup>
import { computed, useAttrs, useId } from 'vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'

defineOptions({ inheritAttrs: false })

const props = defineProps({
  label: { type: String, required: true },
  error: { type: String, default: '' },
  required: { type: Boolean, default: false },
  rows: { type: [String, Number], default: 0 }
})
const text = defineModel({ type: String, default: '' })

const attrs = useAttrs()
const ownId = useId()
const id = computed(() => attrs.id || ownId)
const fieldAttrs = computed(() => ({ ...attrs, class: ['form-control', { 'input-invalid': props.error }] }))
</script>
