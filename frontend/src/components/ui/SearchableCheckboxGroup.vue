<template>
  <div class="searchable-checkbox-group">
    <input v-if="searchable" :aria-label="searchPlaceholder || $t('common.search')" 
      type="text" 
      v-model="searchQuery" 
      :placeholder="searchPlaceholder || $t('common.search')" 
      class="form-control search-input" 
    />
    <div class="checkbox-list">
      <div v-for="opt in filteredOptions" :key="opt.id" class="checkbox-item">
        <label>
          <input 
            type="checkbox" 
            :value="opt.id" 
            :checked="modelValue.includes(opt.id)"
            @change="toggleSelection(opt.id)"
          />
          {{ opt.name }}
        </label>
      </div>
      <div v-if="filteredOptions.length === 0" class="no-results">
        {{ $t('common.no_data') }}
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  modelValue: { type: Array, required: true },
  options: { type: Array, required: true },
  searchable: { type: Boolean, default: true },
  searchPlaceholder: { type: String, default: '' }
})

const emit = defineEmits(['update:modelValue'])
const searchQuery = ref('')

const filteredOptions = computed(() => {
  if (!searchQuery.value) return props.options
  const query = searchQuery.value.toLowerCase()
  return props.options.filter(option => option.name.toLowerCase().includes(query))
})

const toggleSelection = (id) => {
  const current = [...props.modelValue]
  const index = current.indexOf(id)
  if (index === -1) {
    current.push(id)
  } else {
    current.splice(index, 1)
  }
  emit('update:modelValue', current)
}
</script>

<style scoped>
.searchable-checkbox-group { border: 1px solid var(--border); border-radius: var(--radius-sm); display: flex; flex-direction: column; }
.search-input { border: none; border-bottom: 1px solid var(--border); border-radius: 4px 4px 0 0; width: 100%; box-sizing: border-box; }
.search-input:focus { box-shadow: none; border-bottom: 1px solid var(--accent); }
.checkbox-list { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 220px), 1fr)); gap: 5px var(--space-4); max-height: 200px;
  overflow-y: auto; padding: 10px; background: var(--surface-2); }
.checkbox-item label { font-weight: 400; cursor: pointer; display: flex; align-items: center; gap: 8px; margin: 0; color: var(--text); }
.no-results { grid-column: 1 / -1; color: var(--text-muted); font-size: var(--fs-base); text-align: center; padding: 10px 0; }
</style>
