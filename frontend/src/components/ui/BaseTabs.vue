<template>
  <div class="tabs-row">
    <div class="tabs" role="tablist" :aria-label="label" @keydown="onKeydown">
      <button
        v-for="tab in shown" :id="tabId(tab.key)" :key="tab.key" ref="buttons" type="button" role="tab"
        :class="['tab-btn', { active: tab.key === modelValue }]"
        :aria-selected="tab.key === modelValue ? 'true' : 'false'" :aria-controls="panelId"
        :tabindex="tab.key === modelValue ? 0 : -1" :data-tab="tab.key"
        @click="choose(tab.key)"
      >
        {{ tab.label }}
      </button>
    </div>
    <button v-if="hasMore" type="button" class="tab-btn tab-more" :aria-expanded="expanded ? 'true' : 'false'" data-testid="tabs-more"
            @click="expanded = !expanded">
      {{ $t(expanded ? 'common.less' : 'common.more') }}
      <AppIcon :name="expanded ? 'chevronLeft' : 'chevronRight'" :size="14" />
    </button>
  </div>
</template>

<script setup>
import { computed, nextTick, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { nextTabKey, tabIdFor } from '@/utils/ui/tabs'

const props = defineProps({
  tabs: { type: Array, required: true },
  modelValue: { type: String, required: true },
  label: { type: String, required: true },
  idPrefix: { type: String, required: true },
})
const emit = defineEmits(['update:modelValue'])

const buttons = ref([])
const expanded = ref(false)
const panelId = `${props.idPrefix}-panel`
const tabId = (key) => tabIdFor(props.idPrefix, key)
const hasMore = computed(() => props.tabs.some(tab => tab.more))
const shown = computed(() => props.tabs.filter(tab => !tab.more || expanded.value || tab.key === props.modelValue))

const choose = (key) => emit('update:modelValue', key)

const onKeydown = async (event) => {
  const next = nextTabKey(shown.value.map(tab => tab.key), props.modelValue, event.key)
  if (next === null) return
  event.preventDefault()
  choose(next)
  await nextTick()
  buttons.value.find(button => button?.dataset?.tab === next)?.focus()
}
</script>

<style scoped>
.tabs-row { display: flex; align-items: flex-end; border-bottom: 1px solid var(--border); }
.tabs-row .tabs { flex: 0 1 auto; border-bottom: none; }
.tab-more { display: inline-flex; align-items: center; gap: 4px; color: var(--text-muted); white-space: nowrap; }
</style>
