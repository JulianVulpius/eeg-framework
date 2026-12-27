<template>
  <div ref="root" class="shuffle-container">
    <div class="transfer-box">
      <div class="transfer-header" @input.stop @change.stop>
        <div class="transfer-header-title is-row">
          {{ $t('views.triggers.available') }}
          <button type="button" class="btn-secondary btn-small" @click="isPairModalOpen = true">
            {{ $t('views.triggers.add_pair') }}
          </button>
        </div>
        <input :aria-label="$t('common.search')"
          type="text"
          v-model="availableSearch"
          :placeholder="$t('common.search')"
          class="shuffle-search"
        />
      </div>
      <ul class="transfer-list">
        <li v-for="option in filteredAvailableOptions" :key="option.id" role="button" tabindex="0" @keydown.enter.self.prevent="addTrigger(option.id)"
            @keydown.space.self.prevent="addTrigger(option.id)" @click="addTrigger(option.id)">
          <span>{{ option.name }}</span>
          <span class="add-btn">+</span>
        </li>
        <li v-if="filteredAvailableOptions.length === 0" class="transfer-empty">-</li>
      </ul>
    </div>

    <div class="transfer-box">
      <div class="transfer-header" @input.stop @change.stop>
        <div class="transfer-header-title">{{ $t('views.triggers.selected') }}</div>
        <input :aria-label="$t('common.search')"
          type="text"
          v-model="selectedSearch"
          :placeholder="$t('common.search')"
          class="shuffle-search"
        />
      </div>
      <ul class="transfer-list">
        <li v-for="option in filteredSelectedOptions" :key="option.id" class="selected-item">
          <span>{{ option.name }}</span>
          <div class="hotkey">
            <input :aria-label="$t('views.triggers.key_placeholder')"
              type="text"
              :value="hotkeyMap[option.id]"
              @input="updateHotkey(option.id, $event.target.value)"
              :placeholder="$t('views.triggers.key_short')"
              maxlength="10"
              class="hotkey-input"
            />
            <button type="button" class="remove-btn" :aria-label="$t('common.remove')" @click="removeTrigger(option.id)"><AppIcon name="x" /></button>
          </div>
        </li>
        <li v-if="filteredSelectedOptions.length === 0" class="transfer-empty">-</li>
      </ul>
    </div>

    <BaseModal
      :isOpen="isPairModalOpen"
      :title="$t('views.triggers.add_pair')"
      @close="isPairModalOpen = false"
    >
      <input :aria-label="$t('common.search')"
        type="text"
        v-model="pairSearch"
        :placeholder="$t('common.search')"
        class="search-input pair-search"
      />

      <ul class="transfer-list pair-list">
        <li v-for="pair in filteredPairs" :key="pair.id" role="button" tabindex="0" @keydown.enter.self.prevent="addPair(pair)"
            @keydown.space.self.prevent="addPair(pair)" @click="addPair(pair)">
          <div>
            <strong>{{ pair.name }}</strong>
            <div class="pair-markers">
              {{ getTriggerName(pair.start_trigger) }} <AppIcon name="arrowRight" /> {{ getTriggerName(pair.end_trigger) }}
            </div>
          </div>
          <span class="add-btn">+</span>
        </li>
        <li v-if="filteredPairs.length === 0" class="transfer-empty">{{ $t('views.triggers.no_more_pairs') }}</li>
      </ul>

      <div class="modal-actions">
        <button type="button" class="btn-secondary" @click="isPairModalOpen = false">{{ $t('actions.cancel') }}</button>
      </div>
    </BaseModal>

  </div>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'
import { ref, computed } from 'vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import { withName } from '@/utils/names'
import { tellChange } from '@/utils/ui/tellChange'

const props = defineProps({
  allOptions: { type: Array, required: true },
  triggerPairs: { type: Array, default: () => [] },
  selectedIds: { type: Array, default: () => [] },
  hotkeyMap: { type: Object, default: () => ({}) }
})

const emit = defineEmits(['update:selectedIds', 'update:hotkeyMap'])

const availableSearch = ref('')
const selectedSearch = ref('')
const pairSearch = ref('')
const isPairModalOpen = ref(false)

const root = ref(null)
const isSelected = (id) => props.selectedIds.includes(id)

const filteredAvailableOptions = computed(() => withName(props.allOptions.filter(option => !isSelected(option.id)), availableSearch.value))
const filteredSelectedOptions = computed(() => withName(props.allOptions.filter(option => isSelected(option.id)), selectedSearch.value))
const filteredPairs = computed(() => withName(
  props.triggerPairs.filter(pair => !isSelected(pair.start_trigger) || !isSelected(pair.end_trigger)), pairSearch.value))

const getTriggerName = (id) => props.allOptions.find(option => option.id === id)?.name ?? `ID: ${id}`

const select = (ids) => {
  const added = ids.filter((id, index) => !isSelected(id) && ids.indexOf(id) === index)
  emit('update:selectedIds', [...props.selectedIds, ...added])
  emit('update:hotkeyMap', { ...props.hotkeyMap, ...Object.fromEntries(added.map(id => [id, ''])) })
  tellChange(root.value)
}
const addTrigger = (id) => select([id])
const addPair = (pair) => {
  select([pair.start_trigger, pair.end_trigger])
  isPairModalOpen.value = false
}

const removeTrigger = (id) => {
  emit('update:selectedIds', props.selectedIds.filter(entry => entry !== id))
  emit('update:hotkeyMap', Object.fromEntries(Object.entries(props.hotkeyMap).filter(([key]) => key !== String(id))))
  tellChange(root.value)
}

const updateHotkey = (id, value) => emit('update:hotkeyMap', { ...props.hotkeyMap, [id]: value })
</script>

<style scoped>
.hotkey { display: flex; align-items: center; gap: 10px; }
.pair-markers { margin-top: 4px; font-size: var(--fs-sm); color: var(--text-2); }
.transfer-box { height: 300px; }
.transfer-header { display: flex; flex-direction: column; gap: var(--space-2); }
.transfer-header-title.is-row { display: flex; justify-content: space-between; align-items: center; }
.hotkey-input { width: 80px !important; min-height: var(--control-height-sm) !important; padding: 2px 8px !important; text-align: center;
  font-family: var(--font-mono); }
.selected-item { cursor: default !important; }
.selected-item:hover { background: transparent !important; }
.pair-list { max-height: 250px; overflow-y: auto; border: 1px solid var(--border); border-radius: var(--radius); }
.pair-search { margin-bottom: var(--space-4); }
</style>
