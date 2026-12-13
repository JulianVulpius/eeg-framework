<template>
  <div class="column-header-dropdown-filter">
    <div class="th-content" @click="toggleDropdown">
      <span>{{ title }}</span>
      <button class="icon-btn" :class="{ 'has-filter': modelValue.length > 0 }" type="button" :title="$t('common.filter_by', { column: title })" :aria-label="$t('common.filter_by', { column: title })">
        <svg viewBox="0 0 24 24" width="13" height="13" aria-hidden="true"><path d="M3 5h18l-7 8v6l-4-2v-4z" fill="currentColor" /></svg>
      </button>
    </div>

    <div v-if="isExpanded" class="filter-dropdown is-wide" @click.stop>
      <div class="dropdown-header">
        <span class="filter-title">{{ filterTitle || $t('common.search') }}</span>
        <button :aria-label="$t('common.clear_filter')" type="button" class="clear-btn" v-if="modelValue.length > 0" @click="clearFilter"><AppIcon name="x" /></button>
      </div>
      
      <BaseCheckboxGroup 
        :modelValue="modelValue"
        @update:modelValue="$emit('update:modelValue', $event)"
        :options="options"
        :searchable="true"
        :searchPlaceholder="placeholder || $t('common.search')"
      />
    </div>

    <div v-if="isExpanded" class="click-outside-overlay" @click="closeDropdown"></div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseCheckboxGroup from '../ui/BaseCheckboxGroup.vue'

defineProps({
  title: { type: String, required: true },
  modelValue: { type: Array, default: () => [] }, 
  options: { type: Array, required: true }, 
  placeholder: { type: String, default: '' },
  filterTitle: { type: String, default: '' }
})

const emit = defineEmits(['update:modelValue'])

const isExpanded = ref(false)

const toggleDropdown = () => {
  isExpanded.value = !isExpanded.value
}

const closeDropdown = () => {
  isExpanded.value = false
}

const clearFilter = () => {
  emit('update:modelValue', [])
}
</script>
