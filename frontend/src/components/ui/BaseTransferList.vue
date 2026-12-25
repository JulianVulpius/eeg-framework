<template>
  <div class="shuffle-container">
    <div class="shuffle-box">
      <label>{{ leftTitle }}</label>
      <slot name="left-filters"></slot>
      <input :aria-label="`${leftTitle}: ${searchText}`" type="text" v-model="searchLeft" :placeholder="searchText" class="shuffle-search" />
      
      <div class="shuffle-list custom-list" role="listbox" aria-multiselectable="true" :aria-label="leftTitle">
        <div 
          v-for="opt in leftOptions" 
          :key="opt.id" 
          class="custom-option"
          :class="{ selected: selectedLeft.includes(opt.id) }"
          role="option"
          :aria-selected="selectedLeft.includes(opt.id) ? 'true' : 'false'"
          tabindex="0"
          @click="toggleSelect(opt.id, 'left')"
          @keydown.enter.prevent="toggleSelect(opt.id, 'left')"
          @keydown.space.prevent="toggleSelect(opt.id, 'left')"
        >
          <slot name="list-item" :item="opt">
            {{ opt.name }}
          </slot>
        </div>
      </div>
    </div>

    <div class="shuffle-controls">
      <button type="button" class="btn-shuffle" @click="moveRight" :disabled="!selectedLeft.length" :title="$t('actions.transfer_add')"
              :aria-label="$t('actions.transfer_add')">
        <AppIcon name="arrowRight" />
      </button>
      <button type="button" class="btn-shuffle" @click="moveAllRight" :disabled="!leftOptions.length" :title="$t('actions.transfer_add_all')"
              :aria-label="$t('actions.transfer_add_all')">
        <AppIcon name="chevronsRight" />
      </button>
      <button type="button" class="btn-shuffle" @click="moveLeft" :disabled="!selectedRight.length" :title="$t('actions.transfer_remove')"
              :aria-label="$t('actions.transfer_remove')">
        <AppIcon name="arrowLeft" />
      </button>
      <button type="button" class="btn-shuffle" @click="moveAllLeft" :disabled="!rightOptions.length" :title="$t('actions.transfer_remove_all')"
              :aria-label="$t('actions.transfer_remove_all')">
        <AppIcon name="chevronsLeft" />
      </button>
    </div>

    <div class="shuffle-box">
      <label>{{ rightTitle }}</label>
      <slot name="right-filters"></slot>
      <input :aria-label="`${rightTitle}: ${searchText}`" type="text" v-model="searchRight" :placeholder="searchText" class="shuffle-search" />
      <div class="shuffle-list custom-list" role="listbox" aria-multiselectable="true" :aria-label="rightTitle">
        <div
          v-for="opt in rightOptions"
          :key="opt.id"
          class="custom-option"
          :class="{ selected: selectedRight.includes(opt.id) }"
          role="option"
          :aria-selected="selectedRight.includes(opt.id) ? 'true' : 'false'"
          tabindex="0"
          @click="toggleSelect(opt.id, 'right')"
          @keydown.enter.prevent="toggleSelect(opt.id, 'right')"
          @keydown.space.prevent="toggleSelect(opt.id, 'right')"
        >
          <slot name="list-item" :item="opt">
            {{ opt.name }}
          </slot>
        </div>
      </div>
      <div v-if="enableOrdering" class="order-controls" data-testid="order-controls">
        <button type="button" class="btn-order" @click="moveUp" :disabled="!selectedRight.length" :aria-label="$t('actions.move_up')"
                :title="$t('actions.move_up')">
          <AppIcon name="arrowUp" /> {{ $t('actions.move_up') }}
        </button>
        <button type="button" class="btn-order" @click="moveDown" :disabled="!selectedRight.length" :aria-label="$t('actions.move_down')"
                :title="$t('actions.move_down')">
          <AppIcon name="arrowDown" /> {{ $t('actions.move_down') }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'

const props = defineProps({
  modelValue: { type: Array, required: true },
  options: { type: Array, required: true },
  leftTitle: { type: String, required: true },
  rightTitle: { type: String, required: true },
  searchPlaceholder: { type: String, default: '' },
  enableOrdering: { type: Boolean, default: false },
  leftFilterFn: { type: Function, default: () => true },
  rightFilterFn: { type: Function, default: () => true }
})
const emit = defineEmits(['update:modelValue'])
const { t } = useI18n()
const searchText = computed(() => props.searchPlaceholder || t('common.search'))

const searchLeft = ref('')
const searchRight = ref('')
const selectedLeft = ref([])
const selectedRight = ref([])

const leftOptions = computed(() => {
  return props.options.filter(option => {
    if (props.modelValue.includes(option.id)) return false
    if (!props.leftFilterFn(option)) return false
    if (searchLeft.value && !option.name.toLowerCase().includes(searchLeft.value.toLowerCase())) return false
    return true
  })
})

const rightOptions = computed(() => {
  let items = props.modelValue.map(id => props.options.find(option => option.id === id)).filter(Boolean)
  return items.filter(option => {
    if (!props.rightFilterFn(option)) return false
    if (searchRight.value && !option.name.toLowerCase().includes(searchRight.value.toLowerCase())) return false
    return true
  })
})

const toggleSelect = (id, side) => {
  const targetArray = side === 'left' ? selectedLeft.value : selectedRight.value;
  const index = targetArray.indexOf(id);
  if (index > -1) {
    targetArray.splice(index, 1);
  } else {
    targetArray.push(id);
  }
}

const moveRight = () => {
  emit('update:modelValue', [...props.modelValue, ...selectedLeft.value])
  selectedLeft.value = []
}

const moveAllRight = () => {
  const allLeftIds = leftOptions.value.map(option => option.id)
  emit('update:modelValue', [...props.modelValue, ...allLeftIds])
  selectedLeft.value = []
}

const moveLeft = () => {
  emit('update:modelValue', props.modelValue.filter(id => !selectedRight.value.includes(id)))
  selectedRight.value = []
}

const moveAllLeft = () => {
  const allRightIds = rightOptions.value.map(option => option.id)
  emit('update:modelValue', props.modelValue.filter(id => !allRightIds.includes(id)))
  selectedRight.value = []
}

const moveUp = () => {
  const arr = [...props.modelValue]
  const selected = [...selectedRight.value].sort((a, b) => arr.indexOf(a) - arr.indexOf(b))
  selected.forEach(id => {
    const index = arr.indexOf(id)
    if (index > 0) { const temp = arr[index - 1]; arr[index - 1] = id; arr[index] = temp }
  })
  emit('update:modelValue', arr)
}

const moveDown = () => {
  const arr = [...props.modelValue]
  const selected = [...selectedRight.value].sort((a, b) => arr.indexOf(b) - arr.indexOf(a))
  selected.forEach(id => {
    const index = arr.indexOf(id)
    if (index < arr.length - 1 && index !== -1) { const temp = arr[index + 1]; arr[index + 1] = id; arr[index] = temp }
  })
  emit('update:modelValue', arr)
}
</script>

<style scoped>
.custom-list {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  overflow-y: auto;
  min-height: 200px;
  max-height: 300px;
}

.custom-option {
  padding: 8px 12px;
  cursor: pointer;
  user-select: none;
  border-bottom: 1px solid var(--border);
  transition: background-color 0.1s;
}

.custom-option:last-child {
  border-bottom: none;
}

.custom-option:hover {
  background: var(--surface-2);
}

.custom-option.selected {
  background: var(--accent-subtle);
  color: var(--text);
  font-weight: 500;
}
</style>
