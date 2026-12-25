<template>
  <div class="form-group">
    <label :for="`settings-${field}`">{{ $t(`settings.${field}`) }}</label>
    <input :id="`settings-${field}`" v-model.number="value" type="number" class="form-control narrow" :min="range[0]" :max="range[1]" step="1"
           :disabled="disabled" :aria-invalid="error ? 'true' : null" :aria-describedby="hint ? `settings-${field}-hint` : null" />
    <small v-if="hint" :id="`settings-${field}-hint`" class="hint-text">{{ hint }}</small>
    <BaseInputError :message="error" />
  </div>
</template>

<script setup>
import BaseInputError from '@/components/ui/BaseInputError.vue'

defineProps({
  field: { type: String, required: true },
  range: { type: Array, required: true },
  hint: { type: String, default: '' },
  error: { type: String, default: '' },
  disabled: { type: Boolean, default: false }
})
const value = defineModel({ type: [Number, String], default: null })
</script>

<style scoped>
.narrow { max-width: 160px; }
</style>
