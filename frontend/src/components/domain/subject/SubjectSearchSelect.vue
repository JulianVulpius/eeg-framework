<template>
  <div class="form-group custom-select-wrapper mb-0" @click.stop>
    <label v-if="label">{{ label }}</label>
    <input 
      type="text" 
      v-model="searchQuery" 
      class="form-control"
      :class="{ 'input-invalid': error }" 
      role="combobox"
      aria-autocomplete="list"
      :aria-expanded="isOpen ? 'true' : 'false'"
      :aria-controls="listId"
      :aria-activedescendant="activeDescendant"
      autocomplete="off"
      @focus="onFocus"
      @keydown="onKeydown"
      :placeholder="displayPlaceholder" 
    />
    
    <ul v-if="isOpen" :id="listId" class="dropdown-list" role="listbox">
      <li
        v-for="(opt, i) in entries" :key="opt ? opt.id : '__none__'" :id="optionId(i)" role="option"
        :class="{ active: active === i }" :aria-selected="(opt ? opt.id : null) === modelValue ? 'true' : 'false'"
        @mousedown.prevent @click="selectOption(opt)"
      >
        <template v-if="opt">
          {{ opt.identifier }}
          <span v-if="opt.firstname || opt.lastname" class="subject-name">({{ opt.firstname }} {{ opt.lastname }})</span>
        </template>
        <template v-else>{{ nullLabel || $t('master_data.none') }}</template>
      </li>
    </ul>
    
    <BaseInputError :message="error" />
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import { useComboboxKeys } from '@/composables/useComboboxKeys'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()
const props = defineProps({
  modelValue: {
    type: [String, Number],
    default: null
  },
  subjects: {
    type: Array,
    required: true
  },
  assignedIds: {
    type: Array,
    default: () => []
  },
  label: { type: String, default: '' },
  error: { type: String, default: '' },
  placeholder: { type: String, default: '' },
  nullLabel: { type: String, default: '' }
})

const emit = defineEmits(['update:modelValue'])

const isOpen = ref(false)
const searchQuery = ref('')

const displayPlaceholder = computed(() => {
  if (isOpen.value) {
    const selected = props.subjects.find(o => o.id === props.modelValue)
    return selected ? selected.identifier : (props.placeholder || t('common.search'))
  }
  return props.placeholder || t('common.search')
})

const onFocus = () => {
  isOpen.value = true
  searchQuery.value = ''
}

const filteredOptions = computed(() => {
  const q = searchQuery.value.toLowerCase()
  
  return props.subjects.filter(opt => {
    const isAlreadyAssigned = props.assignedIds.includes(opt.id)
    const isCurrentlySelected = opt.id === props.modelValue
    
    if (isAlreadyAssigned && !isCurrentlySelected) {
      return false
    }

    const searchString = `${opt.identifier || ''} ${opt.firstname || ''} ${opt.lastname || ''}`.toLowerCase()
    
    return searchString.includes(q)
  })
})

const selectOption = (opt) => {
  if (opt) {
    emit('update:modelValue', opt.id)
    searchQuery.value = opt.identifier
  } else {
    emit('update:modelValue', null)
    searchQuery.value = ''
  }
  isOpen.value = false
}

watch(() => props.modelValue, (newVal) => {
  if (!isOpen.value) {
    if (!newVal) {
      searchQuery.value = ''
    } else {
      const selected = props.subjects.find(o => o.id === newVal)
      if (selected) {
        searchQuery.value = selected.identifier
      }
    }
  }
}, { immediate: true })

const closeDropdown = () => {
  isOpen.value = false
  const selected = props.subjects.find(o => o.id === props.modelValue)
  searchQuery.value = selected ? selected.identifier : ''
}

const entries = computed(() => [null, ...filteredOptions.value])
const { listId, active, optionId, onKeydown, activeDescendant } = useComboboxKeys({
  entries, isOpen, open: () => onFocus(), close: closeDropdown, choose: selectOption
})
watch(searchQuery, (q) => {
  if (isOpen.value) active.value = q && filteredOptions.value.length ? 1 : -1
})

onMounted(() => document.addEventListener('click', closeDropdown))
onUnmounted(() => document.removeEventListener('click', closeDropdown))
</script>

<style scoped>
.subject-name { color: var(--text-muted); font-size: 0.85em; margin-left: 5px; }
</style>
