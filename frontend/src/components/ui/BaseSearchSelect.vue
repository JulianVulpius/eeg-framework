<template>
  <div ref="root" class="form-group custom-select-wrapper mb-0" :class="{ 'is-required': isRequired }" @click.stop @focusout="onFocusout">
    <label v-if="label" :for="inputId || null">{{ label }}</label>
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
      @click="onClick"
      @input="onType"
      @keydown="onKeydown"
      :placeholder="displayPlaceholder"
    />

    <ul v-if="isOpen" :id="listId" class="dropdown-list" role="listbox">
      <li
        v-for="(opt, i) in entries" :key="opt ? opt.id : '__none__'" :id="optionId(i)" role="option"
        :class="{ active: active === i }" :aria-selected="(opt ? opt.id : null) === modelValue ? 'true' : 'false'"
        @mousedown.prevent @click="select(opt)"
      >
        <template v-if="opt?.isNew"><AppIcon name="plus" :size="14" /> {{ $t('common.create_named', { name: opt.name }) }}</template>
        <template v-else>{{ opt ? opt.name : (nullLabel || $t('master_data.none')) }}</template>
      </li>
      <li v-if="!entries.some(Boolean)" class="is-empty" role="presentation" @mousedown.prevent>
        {{ emptyText }}
      </li>
    </ul>

    <BaseInputError :message="error" />
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseInputError from './BaseInputError.vue'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useSearchList } from '@/composables/useSearchList'
import { useI18n } from 'vue-i18n'
import { tellChange } from '@/utils/ui/tellChange'

const { t } = useI18n()
const props = defineProps({
  modelValue: { type: [String, Number], default: null },
  options: { type: Array, required: true },
  label: { type: String, default: '' },
  error: { type: String, default: '' },
  placeholder: { type: String, default: '' },
  nullLabel: { type: String, default: '' },
  inputId: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
  required: { type: Boolean, default: false },
  category: { type: [Boolean, String], default: false },
  creator: { type: Function, default: null },
  typingClears: { type: Boolean, default: false },
  nothingFound: { type: Function, default: null }
})

const emit = defineEmits(['update:modelValue'])

const auth = useAuth()
const isRequired = computed(() => props.required || (!!props.category && !!auth.appSettings.value.categories_required))
const mayCreate = computed(() => !!props.creator || typeof props.category === 'string' && props.category !== '' && auth.can('categories', 'edit'))
const added = ref([])
const all = computed(() => [...props.options, ...added.value.filter(entry => !props.options.some(option => option.id === entry.id))])
const chosen = computed(() => all.value.find(option => option.id === props.modelValue))

const root = ref(null)
const change = (value) => {
  emit('update:modelValue', value)
  tellChange(root.value)
}

const create = async (name) => {
  try {
    const data = props.creator ? await props.creator(name) : (await api.post(`category/${props.category}/`, { name })).data
    if (!data) return
    added.value = [...added.value, data]
    change(data.id)
  } catch (error) { reportApiError(error) }
}

const {
  isOpen, searchQuery, entries, active, listId, optionId, activeDescendant, select, onFocus, onClick, onInput, onFocusout, onKeydown
} = useSearchList({
  labelOf: option => option.name,
  chosen: () => chosen.value,
  filled: () => !['', null, undefined].includes(props.modelValue),
  required: () => isRequired.value,
  disabled: () => props.disabled,
  options: query => all.value.filter(option => `${option.name ?? ''} ${option.also ?? ''}`.toLowerCase().includes(query)),
  extra: (query) => {
    const isKnown = all.value.some(option => option.name?.toLowerCase() === query.toLowerCase())
    return query && mayCreate.value && !isKnown ? [{ id: '__new__', name: query, isNew: true }] : []
  },
  choose: option => (option?.isNew ? create(option.name) : change(option ? option.id : null))
})

const emptyText = computed(() => {
  const q = searchQuery.value.trim()
  if (!q) return t('common.no_entries')
  return props.nothingFound ? props.nothingFound(q) : t('search.no_results', { q })
})

const onType = (event) => {
  onInput(event)
  if (props.typingClears && props.modelValue !== null) emit('update:modelValue', undefined)
}

const displayPlaceholder = computed(() => (isOpen.value && chosen.value?.name) || props.placeholder || t('common.search'))
</script>
