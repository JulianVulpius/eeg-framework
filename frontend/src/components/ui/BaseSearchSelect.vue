<template>
  <div class="form-group custom-select-wrapper mb-0" :class="{ 'is-required': isRequired }" @click.stop>
    <label v-if="label">{{ label }}</label>
    <input 
      type="text" 
      v-model="searchQuery" 
      class="form-control"
      :id="inputId || null"
      :disabled="disabled"
      :class="{ 'input-invalid': error }" 
      :aria-required="isRequired ? 'true' : null"
      :aria-invalid="error ? 'true' : null"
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
      >{{ opt ? opt.name : (nullLabel || $t('master_data.none')) }}</li>
    </ul>
    
    <BaseInputError :message="error" />
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import BaseInputError from './BaseInputError.vue'
import { useAuth } from '@/composables/useAuth'
import { useComboboxKeys } from '@/composables/useComboboxKeys'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()
const props = defineProps({
  modelValue: {
    type: [String, Number],
    default: null
  },
  options: {
    type: Array,
    required: true
  },
  label: {
    type: String,
    default: ''
  },
  error: {
    type: String,
    default: ''
  },
  placeholder: {
    type: String,
    default: ''
  },
  nullLabel: {
    type: String,
    default: ''
  },
  inputId: {
    type: String,
    default: ''
  },
  disabled: {
    type: Boolean,
    default: false
  },
  required: {
    type: Boolean,
    default: false
  },
  category: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:modelValue'])

const { appSettings } = useAuth()
const isRequired = computed(() => props.required || (props.category && !!appSettings.value.categories_required))

const isOpen = ref(false)
const searchQuery = ref('')

const displayPlaceholder = computed(() => {
  if (isOpen.value) {
    const selected = props.options.find(o => o.id === props.modelValue)
    return selected ? selected.name : (props.placeholder || t('common.search'))
  }
  return props.placeholder || t('common.search')
})

const onFocus = () => {
  if (props.disabled) return
  isOpen.value = true
  searchQuery.value = ''
}

const filteredOptions = computed(() => {
  const q = searchQuery.value.toLowerCase()
  return props.options.filter(opt => `${opt.name ?? ''} ${opt.also ?? ''}`.toLowerCase().includes(q))
})
const entries = computed(() => (isRequired.value ? filteredOptions.value : [null, ...filteredOptions.value]))

const selectOption = (opt) => {
  if (opt) {
    emit('update:modelValue', opt.id)
    searchQuery.value = opt.name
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
      const selected = props.options.find(o => o.id === newVal)
      if (selected) {
        searchQuery.value = selected.name
      }
    }
  }
}, { immediate: true })

const closeDropdown = () => {
  isOpen.value = false
  const selected = props.options.find(o => o.id === props.modelValue)
  searchQuery.value = selected ? selected.name : ''
}

const { listId, active, optionId, onKeydown, activeDescendant } = useComboboxKeys({
  entries, isOpen, open: () => onFocus(), close: closeDropdown, choose: selectOption
})
watch(searchQuery, (q) => {
  if (!isOpen.value) return
  active.value = q && filteredOptions.value.length ? (isRequired.value ? 0 : 1) : -1
})

onMounted(() => {
  document.addEventListener('click', closeDropdown)
})

onUnmounted(() => {
  document.removeEventListener('click', closeDropdown)
})
</script>