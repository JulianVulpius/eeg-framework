<template>
  <div class="shuffle-container">
    <div class="transfer-box" :style="{ height: boxHeight }">
      <div class="transfer-header">
        <div class="header-title">
          <span>{{ $t('views.playlist.available_stimuli') }}</span>
          <span class="header-count">{{ filteredAvailable.length }}</span>
        </div>
        <div>
          <BaseSearchSelect
            v-model="filterCategoryAvailable"
            :options="categories"
            :placeholder="$t('views.metadata.search_category')"
            :nullLabel="$t('views.metadata.filter_category_all')"
          />
        </div>
        <input :aria-label="$t('common.search')" type="text" v-model="searchAvailable" :placeholder="$t('common.search')" class="shuffle-search" />
      </div>
      <ul class="transfer-list">
        <li v-for="entry in filteredAvailable" :key="entry.id" role="button" tabindex="0" @keydown.enter.self.prevent="addStimulus(entry.id)"
            @keydown.space.self.prevent="addStimulus(entry.id)" @click="addStimulus(entry.id)">
          <span class="item-label">
            <StimulusThumb :stimulus="entry" small />
            <span class="item-text">
              <span>{{ entry.name }}</span>
              <small class="item-meta">{{ itemMeta(entry) }}</small>
            </span>
          </span>
          <span class="add-btn">+</span>
        </li>
        <li v-if="filteredAvailable.length === 0" class="transfer-empty">-</li>
      </ul>
    </div>

    <div class="transfer-box" :style="{ height: boxHeight }">
      <div class="transfer-header">
        <div class="header-title">
          <span>{{ $t('views.playlist.selected_items') }}</span>
          <span class="header-count" :title="$t('views.playlist.total_duration_title')">
            {{ modelValue.length }} · {{ totalDurationText }}
          </span>
        </div>
        <div>
          <BaseSearchSelect
            v-model="filterCategorySelected"
            :options="categories"
            :placeholder="$t('views.metadata.search_category')"
            :nullLabel="$t('views.metadata.filter_category_all')"
          />
        </div>
        <input :aria-label="$t('common.search')" type="text" v-model="searchSelected" :placeholder="$t('common.search')" class="shuffle-search" />
      </div>
      <ul class="transfer-list">
        <li v-for="item in mappedSelected" :key="'selected-' + item.originalIndex" 
            class="draggable-item"
            :class="{ 'is-dragging': draggedItemIndex === item.originalIndex }"
            draggable="true"
            @dragstart="onDragStart($event, item.originalIndex)"
            @dragover.prevent
            @dragenter.prevent
            @drop="onDrop($event, item.originalIndex)"
            @dragend="onDragEnd"
            role="button" tabindex="0" @keydown.enter.self.prevent="removeStimulus(item.originalIndex)"
            @keydown.space.self.prevent="removeStimulus(item.originalIndex)"
            @click="removeStimulus(item.originalIndex)">
          <div class="item-label">
            <span class="drag-handle" @click.stop><AppIcon name="grip" /></span>
            <StimulusThumb :stimulus="item" small />
            <span class="item-text">
              <span>{{ item.originalIndex + 1 }}. {{ item.name }}</span>
              <small class="item-meta">{{ itemMeta(item) }}</small>
            </span>
          </div>
          <AppIcon name="x" class="remove-btn" :size="16" />
        </li>
        <li v-if="modelValue.length === 0" class="transfer-empty">-</li>
      </ul>
    </div>
  </div>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'
import StimulusThumb from '@/components/domain/StimulusThumb.vue'
import { ref, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import BaseSearchSelect from '../ui/BaseSearchSelect.vue'
import { useFormatters } from '@/composables/useFormatters'
import { isGiven } from '@/utils/values'

const { t } = useI18n()
const { formatDuration } = useFormatters()

const props = defineProps({
  availableItems: {
    type: Array,
    required: true
  },
  categories: {
    type: Array,
    default: () => []
  },
  modelValue: {
    type: Array,
    required: true
  },
  boxHeight: {
    type: String,
    default: '450px' 
  }
})

const emit = defineEmits(['update:modelValue'])

const searchAvailable = ref('')
const searchSelected = ref('')
const filterCategoryAvailable = ref(null)
const filterCategorySelected = ref(null)
const draggedItemIndex = ref(null)

const filteredAvailable = computed(() => {
  let list = props.availableItems
  if (filterCategoryAvailable.value) {
    list = list.filter(entry => entry.category === filterCategoryAvailable.value)
  }
  if (searchAvailable.value) {
    const query = searchAvailable.value.toLowerCase()
    list = list.filter(entry => entry.name.toLowerCase().includes(query))
  }
  return list
})

const getStimulusData = (id) => {
  return props.availableItems.find(item => item.id === id)
}

const mappedSelected = computed(() => {
  let mapped = props.modelValue.map((id, index) => {
    const s = getStimulusData(id)
    return {
      id: id,
      originalIndex: index,
      name: s ? s.name : t('views.playlist.unknown_stimulus', { id }),
      category: s ? s.category : null,
      type: s ? s.type : '',
      file: s ? s.file : null,
      duration: s ? s.duration : null
    }
  })
  
  if (filterCategorySelected.value) {
    mapped = mapped.filter(item => item.category === filterCategorySelected.value)
  }
  
  if (searchSelected.value) {
    const query = searchSelected.value.toLowerCase()
    mapped = mapped.filter(item => item.name.toLowerCase().includes(query))
  }
  return mapped
})

const hasDuration = (item) => isGiven(item.duration)

const itemMeta = (item) => {
  const length = hasDuration(item) ? formatDuration(item.duration) : t('views.playlist.untimed')
  return item.type ? `${t(`views.stimulus.type_${item.type.toLowerCase()}`)} · ${length}` : length
}

const totalDurationText = computed(() => {
  const items = props.modelValue.map(getStimulusData).filter(Boolean)
  const total = items.reduce((sum, item) => sum + (hasDuration(item) ? Number(item.duration) : 0), 0)
  const untimed = items.filter(item => !hasDuration(item)).length
  return untimed ? `${formatDuration(total)} + ${t('views.playlist.untimed_count', { count: untimed })}` : formatDuration(total)
})

const addStimulus = (id) => {
  emit('update:modelValue', [...props.modelValue, id])
}

const removeStimulus = (index) => {
  const newList = [...props.modelValue]
  newList.splice(index, 1)
  emit('update:modelValue', newList)
}

const onDragStart = (event, index) => {
  draggedItemIndex.value = index
  event.dataTransfer.effectAllowed = 'move'
  if (event.dataTransfer) event.dataTransfer.setData('text/plain', index.toString())
}

const onDrop = (event, targetIndex) => {
  if (draggedItemIndex.value === null || draggedItemIndex.value === targetIndex) return
  const list = [...props.modelValue]
  const [movedItem] = list.splice(draggedItemIndex.value, 1)
  list.splice(targetIndex, 0, movedItem)
  emit('update:modelValue', list)
  draggedItemIndex.value = null
}

const onDragEnd = () => {
  draggedItemIndex.value = null
}
</script>

<style scoped>
.transfer-header { display: flex; flex-direction: column; gap: var(--space-2); }
.transfer-header :deep(.form-group) { margin-bottom: 0; }
.item-label { display: flex; align-items: center; gap: 10px; }
.header-title { display: flex; justify-content: space-between; align-items: baseline; gap: var(--space-2); }
.header-count { font-size: var(--fs-xs); font-weight: normal; color: var(--text-muted); white-space: nowrap; }
.item-text { display: flex; flex-direction: column; min-width: 0; }
.item-meta { color: var(--text-muted); font-size: var(--fs-xs); }
.draggable-item { cursor: grab; }
.draggable-item:active { cursor: grabbing; }
.draggable-item.is-dragging { opacity: 0.4; background-color: var(--surface-2) !important; outline: 1px dashed var(--accent); }
.drag-handle { color: var(--text-faint); cursor: grab; font-size: var(--fs-lg); user-select: none; }
.drag-handle:hover { color: var(--text-muted); }
</style>
