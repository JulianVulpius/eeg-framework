<template>
  <span class="file-field" :class="{ 'is-over': over }" data-testid="file-field" @dragover.prevent="over = !disabled" @dragleave="over = false"
        @drop.prevent.stop="onDrop">
    <label class="btn-secondary file-field-button" :class="{ 'is-disabled': disabled }">
      <input
        :id="inputId || undefined" ref="input" type="file" class="sr-only"
        :accept="accept || undefined" :multiple="multiple" :disabled="disabled" @change="onChange"
      />
      <AppIcon name="upload" /> {{ $t(multiple ? 'file_field.choose_many' : 'file_field.choose') }}
    </label>
    <span class="file-field-names" :class="{ 'is-empty': !names.length }" :title="names.length > MANY ? names.join(', ') : null"
          data-testid="file-field-names">
      {{ names.length ? namesText : $t(multiple ? 'file_field.none_many' : 'file_field.none') }}
    </span>
  </span>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'

const MANY = 5

const props = defineProps({
  inputId: { type: String, default: '' },
  accept: { type: String, default: '' },
  multiple: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false }
})
const emit = defineEmits(['change'])

const input = ref(null)
const names = ref([])
const { t } = useI18n()
const namesText = computed(() => (names.value.length > MANY ? t('file_field.chosen', { n: names.value.length }) : names.value.join(', ')))
const over = ref(false)

const onChange = (event) => {
  names.value = [...(event.target.files || [])].map(file => file.name)
  emit('change', event)
}

const onDrop = (event) => {
  over.value = false
  const dropped = [...(event.dataTransfer?.files || [])].slice(0, props.multiple ? undefined : 1)
  if (props.disabled || !dropped.length) return
  if (input.value) input.value.value = ''
  onChange({ target: { files: dropped } })
}

const stay = (event) => event.preventDefault()
onMounted(() => ['dragover', 'drop'].forEach(name => window.addEventListener(name, stay)))
onBeforeUnmount(() => ['dragover', 'drop'].forEach(name => window.removeEventListener(name, stay)))

const clear = () => {
  names.value = []
  if (input.value) input.value.value = ''
}

defineExpose({ clear })
</script>

<style scoped>
.file-field { display: inline-flex; align-items: center; gap: var(--space-3); flex-wrap: wrap; min-width: 0;
  padding: var(--space-2) var(--space-3) var(--space-2) var(--space-2); border: 1px dashed var(--border); border-radius: var(--radius); }
.file-field.is-over { border-color: var(--accent); background: var(--accent-subtle); }
.file-field .file-field-button { display: inline-flex; margin-bottom: 0; }
.file-field-button:focus-within { border-color: var(--accent); box-shadow: var(--focus-ring); }
.file-field-button.is-disabled { opacity: 0.5; cursor: not-allowed; }
.file-field-names { color: var(--text); font-size: var(--fs-base); overflow-wrap: anywhere; }
.file-field-names.is-empty { color: var(--text-muted); }
</style>
