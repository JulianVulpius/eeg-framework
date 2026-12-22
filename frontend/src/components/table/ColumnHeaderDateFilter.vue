<template>
  <div class="column-header-filter">
    <div class="th-content" @click="toggleSearch">
      <span>{{ title }}</span>
      <button class="icon-btn" :class="{ 'has-filter': modelValue }" type="button" :title="$t('common.filter_by', { column: title })" :aria-label="$t('common.filter_by', { column: title })">
        <svg viewBox="0 0 24 24" width="13" height="13" aria-hidden="true"><path d="M3 5h18l-7 8v6l-4-2v-4z" fill="currentColor" /></svg>
      </button>
    </div>
    
    <div v-show="isExpanded || modelValue" class="filter-wrapper">
      <DateInput ref="inputRef" :aria-label="title" :model-value="modelValue" class="column-search-input" @update:model-value="$emit('update:modelValue', $event)" @click.stop />
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue'
import DateInput from '@/components/ui/DateInput.vue'

defineProps({
  title: { type: String, required: true },
  modelValue: { type: String, default: '' },
  placeholder: { type: String, default: '' }
})

defineEmits(['update:modelValue'])

const isExpanded = ref(false)
const inputRef = ref(null)

const toggleSearch = async () => {
  isExpanded.value = !isExpanded.value
  if (isExpanded.value) {
    await nextTick()
    inputRef.value?.focus()
  }
}
</script>
