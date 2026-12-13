<template>
  <div class="column-header-filter">
    <div class="th-content" @click="toggleSearch">
      <span>{{ title }}</span>
      <button class="icon-btn" :class="{ 'has-filter': modelValue }" type="button" :title="$t('common.filter_by', { column: title })" :aria-label="$t('common.filter_by', { column: title })">
        <svg viewBox="0 0 24 24" width="13" height="13" aria-hidden="true"><path d="M3 5h18l-7 8v6l-4-2v-4z" fill="currentColor" /></svg>
      </button>
    </div>
    
    <div v-show="isExpanded || modelValue" class="filter-wrapper">
      <select 
        ref="selectRef"
        :aria-label="title"
        :value="modelValue" 
        @change="$emit('update:modelValue', $event.target.value)"
        class="column-search-input"
        @click.stop
      >
        <option value="">{{ placeholder || $t('common.search') }}</option>
        <option v-for="opt in options" :key="opt.value" :value="opt.value">
          {{ opt.label }}
        </option>
      </select>
      
      <button v-if="modelValue" :aria-label="$t('common.clear_filter')" type="button" class="clear-btn select-clear-btn" @click.stop="clearSearch"><AppIcon name="x" /></button>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'

defineProps({
  title: { type: String, required: true },
  modelValue: { type: String, default: '' },
  options: { type: Array, required: true },
  placeholder: { type: String, default: '' }
})

const emit = defineEmits(['update:modelValue'])

const isExpanded = ref(false)
const selectRef = ref(null)

const toggleSearch = async () => {
  isExpanded.value = !isExpanded.value
  if (isExpanded.value) {
    await nextTick()
    selectRef.value?.focus()
  }
}

const clearSearch = () => {
  emit('update:modelValue', '')
  isExpanded.value = false
}
</script>
