<template>
  <div class="column-header-dropdown-filter">
    <div class="th-content" @click="toggleDropdown">
      <span>{{ title }}</span>
      <button class="icon-btn" :class="{ 'has-filter': hasFilter }" type="button" :title="$t('common.filter_by', { column: title })" :aria-label="$t('common.filter_by', { column: title })">
        <svg viewBox="0 0 24 24" width="13" height="13" aria-hidden="true"><path d="M3 5h18l-7 8v6l-4-2v-4z" fill="currentColor" /></svg>
      </button>
    </div>

    <div v-if="isExpanded" class="filter-dropdown is-narrow" @click.stop>
      <div class="dropdown-header">
        <span class="filter-title">{{ filterTitle }}</span>
        <button :aria-label="$t('common.clear_filter')" type="button" class="clear-btn" v-if="hasFilter" @click="clearFilter"><AppIcon name="x" /></button>
      </div>
      
      <div class="range-inputs">
        <input aria-label="Min" 
          type="number" 
          min="0" 
          step="0.1" 
          v-model="localMin" 
          @input="emitValue"
          @change="enforceRules"
          placeholder="Min" 
          class="form-control" 
        />
        <span class="separator">-</span>
        <input aria-label="Max" 
          type="number" 
          min="0" 
          step="0.1" 
          v-model="localMax" 
          @input="emitValue"
          @change="enforceRules"
          placeholder="Max" 
          class="form-control" 
        />
      </div>
    </div>

    <div v-if="isExpanded" class="click-outside-overlay" @click="closeDropdown"></div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'

const props = defineProps({
  title: { type: String, required: true },
  modelValue: { type: Object, default: () => ({ min: null, max: null }) },
  filterTitle: { type: String, default: 'Filter' }
})

const emit = defineEmits(['update:modelValue'])

const isExpanded = ref(false)

const localMin = ref(props.modelValue.min)
const localMax = ref(props.modelValue.max)

const hasFilter = computed(() => {
  return (props.modelValue.min !== null && props.modelValue.min !== '') || 
         (props.modelValue.max !== null && props.modelValue.max !== '')
})

watch(() => props.modelValue, (newVal) => {
  localMin.value = newVal.min
  localMax.value = newVal.max
}, { deep: true })

const toggleDropdown = () => {
  isExpanded.value = !isExpanded.value
}

const closeDropdown = () => {
  isExpanded.value = false
}

const clearFilter = () => {
  localMin.value = null
  localMax.value = null
  emitValue()
}

const emitValue = () => {
  emit('update:modelValue', {
    min: localMin.value === '' ? null : Number(localMin.value),
    max: localMax.value === '' ? null : Number(localMax.value)
  })
}

const enforceRules = () => {
  if (localMin.value !== null && localMin.value < 0) localMin.value = 0
  if (localMax.value !== null && localMax.value < 0) localMax.value = 0

  const minVal = Number(localMin.value)
  const maxVal = Number(localMax.value)

  if (localMin.value !== null && localMin.value !== '' && localMax.value !== null && localMax.value !== '') {
    if (maxVal < minVal) {
      localMax.value = minVal
    }
  }
  emitValue()
}
</script>

<style scoped>
.range-inputs { display: flex; align-items: center; gap: var(--space-2); }
.separator { color: var(--text-muted); font-weight: var(--fw-semibold); }
</style>
