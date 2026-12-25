<template>
  <div class="subject-info-filter">
    <div class="filter-select-wrapper">
      <BaseSearchSelect
        v-model="selectedDropdownValue"
        :options="availableCategoryOptions"
        :placeholder="$t('master_data.select_category')"
        @update:modelValue="handleCategorySelect"
      />
    </div>

    <div v-if="modelValue.length > 0" class="active-filters">
      <div v-for="catId in modelValue" :key="catId" class="filter-tag">
        <span>{{ getCategoryName(catId) }}</span>
        <button type="button" class="remove-btn" :aria-label="$t('common.remove_filter', { name: getCategoryName(catId) })"
                @click="removeCategory(catId)">
          <AppIcon name="x" />
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import { nameById } from '@/utils/ui/recordNames'

const props = defineProps({
  categories: { type: Array, required: true },
  modelValue: { type: Array, required: true }
})

const emit = defineEmits(['update:modelValue'])
const selectedDropdownValue = ref(null)

const availableCategoryOptions = computed(() => {
  return props.categories
    .filter(category => !props.modelValue.includes(category.id))
    .map(category => ({ id: category.id, name: category.name }))
})

const getCategoryName = (id) => nameById(props.categories, id, '')

const handleCategorySelect = (newValue) => {
  if (newValue) {
    emit('update:modelValue', [...props.modelValue, newValue])
    selectedDropdownValue.value = null
  }
}

const removeCategory = (idToRemove) => {
  emit('update:modelValue', props.modelValue.filter(id => id !== idToRemove))
}
</script>

<style scoped>
.subject-info-filter {
  margin-bottom: 15px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.filter-select-wrapper {
  max-width: 300px;
}
.active-filters {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.filter-tag {
  background-color: var(--success-subtle);
  color: var(--success-text);
  padding: 4px 10px;
  border-radius: var(--radius-full);
  font-size: var(--fs-sm);
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 6px;
  border: 1px solid var(--success-border);
}
.remove-btn {
  background: none;
  border: none;
  color: var(--success-text);
  cursor: pointer;
  font-size: var(--fs-base);
  padding: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}
.remove-btn:hover {
  opacity: 0.7;
}
</style>
