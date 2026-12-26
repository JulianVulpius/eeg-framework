<template>
  <div class="searchable-checkbox-group">
    <input v-if="isSearchable" :aria-label="searchPlaceholder || $t('common.search')"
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
import { computed, ref } from 'vue'
import { withName } from '@/utils/names'

const SEARCH_FROM = 8

const props = defineProps({
  modelValue: { type: Array, required: true },
  options: { type: Array, required: true },
  searchPlaceholder: { type: String, default: '' }
})

const emit = defineEmits(['update:modelValue'])
const searchQuery = ref('')

const isSearchable = computed(() => props.options.length > SEARCH_FROM)
const filteredOptions = computed(() => (isSearchable.value ? withName(props.options, searchQuery.value) : props.options))

const toggleSelection = (id) => {
  const chosen = props.modelValue
  emit('update:modelValue', chosen.includes(id) ? chosen.filter(entry => entry !== id) : [...chosen, id])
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
