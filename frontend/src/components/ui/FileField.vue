<template>
  <span class="file-field">
    <label class="btn-secondary file-field-button" :class="{ 'is-disabled': disabled }">
      <input
        :id="inputId || undefined" ref="input" type="file" class="sr-only"
        :accept="accept || undefined" :multiple="multiple" :disabled="disabled" @change="onChange"
      />
      <AppIcon name="upload" /> {{ $t(multiple ? 'file_field.choose_many' : 'file_field.choose') }}
    </label>
    <span class="file-field-names" :class="{ 'is-empty': !names.length }" data-testid="file-field-names">
      {{ names.length ? names.join(', ') : $t('file_field.none') }}
    </span>
  </span>
</template>

<script setup>
import { ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'

defineProps({
  inputId: { type: String, default: '' },
  accept: { type: String, default: '' },
  multiple: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false }
})
const emit = defineEmits(['change'])

const input = ref(null)
const names = ref([])

const onChange = (event) => {
  names.value = [...(event.target.files || [])].map(file => file.name)
  emit('change', event)
}

const clear = () => {
  names.value = []
  if (input.value) input.value.value = ''
}

defineExpose({ clear })
</script>

<style scoped>
.file-field { display: inline-flex; align-items: center; gap: var(--space-3); flex-wrap: wrap; min-width: 0; }
.file-field-button:focus-within { border-color: var(--accent); box-shadow: var(--focus-ring); }
.file-field-button.is-disabled { opacity: 0.5; cursor: not-allowed; }
.file-field-names { color: var(--text); font-size: var(--fs-base); overflow-wrap: anywhere; }
.file-field-names.is-empty { color: var(--text-muted); }
</style>
