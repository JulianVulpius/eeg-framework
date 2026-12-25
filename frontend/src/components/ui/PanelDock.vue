<template>
  <aside class="dock" :aria-label="$t('desk.windows')">
    <div v-show="openCount" class="dock-panels" :class="{ 'is-wide': openCount > 2 }">
      <section v-for="panel in panels" v-show="isOpen(panel.id)" :key="panel.id" :ref="el => watchSize(panel.id, el)" class="dock-panel"
               :style="place(panel.id)" :data-panel="panel.id" :aria-label="panel.label">
        <header class="dock-head">
          <h2>{{ panel.label }}</h2>
          <button type="button" class="btn-icon" :aria-label="$t('desk.close', { name: panel.label })"
                  :title="$t('desk.close', { name: panel.label })" @click="toggle(panel.id)">
            <AppIcon name="x" />
          </button>
        </header>
        <div v-if="panel.keep || isOpen(panel.id)" class="dock-body"><slot :name="panel.id" /></div>
      </section>
    </div>
    <div class="dock-tabs" role="group" :aria-label="$t('desk.windows')" data-tour="dock-tabs">
      <button v-for="panel in panels" :key="panel.id" type="button" class="dock-tab" :class="{ active: isOpen(panel.id) }"
              :aria-pressed="isOpen(panel.id)" :data-tour="`dock-${panel.id}`" :data-testid="`dock-${panel.id}`" @click="toggle(panel.id)">
        <AppIcon :name="panel.icon" :size="20" />
        <span>{{ panel.label }}</span>
        <span v-if="panel.dot" class="dock-dot" :class="`is-${panel.dot}`" aria-hidden="true"></span>
      </button>
      <button type="button" class="dock-all" data-testid="dock-all" @click="toggleAll">
        {{ allOpen ? $t('desk.close_all') : $t('desk.open_all') }}
      </button>
    </div>
  </aside>
</template>

<script setup>
import { computed, onBeforeUnmount, reactive, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { loadPanels, savePanels } from '@/utils/sessions/desk'

const props = defineProps({
  name: { type: String, required: true },
  panels: { type: Array, required: true },
  defaults: { type: Array, default: () => [] }
})

const open = ref(loadPanels(props.name, props.defaults))
const isOpen = (id) => open.value.includes(id)
const openCount = computed(() => props.panels.filter(panel => isOpen(panel.id)).length)
const allOpen = computed(() => openCount.value === props.panels.length)

const GAP = 12
const heights = reactive({})
const elements = {}
const observer = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver((entries) => {
  for (const { target } of entries) {
    const height = Math.ceil(target.getBoundingClientRect().height)
    if (height && heights[target.dataset.panel] !== height) heights[target.dataset.panel] = height
  }
})
const watchSize = (id, element) => {
  if (elements[id] === element) return
  if (elements[id]) observer?.unobserve(elements[id])
  elements[id] = element
  if (element) observer?.observe(element)
}
const place = (id) => {
  if (openCount.value <= 2) return null
  const index = props.panels.filter(panel => isOpen(panel.id)).findIndex(panel => panel.id === id)
  return { gridColumn: (index % 2) + 1, gridRowEnd: `span ${(heights[id] || 200) + GAP}` }
}
onBeforeUnmount(() => observer?.disconnect())

const set = (ids) => {
  open.value = ids
  savePanels(props.name, ids)
}
const toggle = (id) => set(isOpen(id) ? open.value.filter(other => other !== id) : [...open.value, id])
const toggleAll = () => set(allOpen.value ? [] : props.panels.map(panel => panel.id))
const show = (id) => { if (!isOpen(id)) toggle(id) }

defineExpose({ show, isOpen })
</script>

<style scoped>
.dock { display: flex; flex-shrink: 0; min-height: 0; border-left: 1px solid var(--border); background: var(--bg); }
.dock-panels { width: 340px; overflow-y: auto; padding: var(--space-3); display: flex; flex-direction: column; gap: var(--space-3); }
.dock-panels.is-wide { width: min(680px, 46vw); display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); grid-auto-rows: 1px;
  grid-auto-flow: row dense; row-gap: 0; align-content: start; align-items: start; }
.dock-panel { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); min-width: 0; }
.dock-head { display: flex; align-items: center; justify-content: space-between; padding: var(--space-1) var(--space-1) 0 var(--space-4); }
.dock-head h2 { margin: 0; font-size: var(--fs-md); font-weight: var(--fw-bold); }
.dock-body { padding: var(--space-1) var(--space-4) var(--space-4); font-size: var(--fs-base); min-width: 0; }
.dock-body :deep(.card) { margin: 0; padding: 0; border: none; box-shadow: none; background: none; border-radius: 0; }
.dock-body :deep(.card + .card) { margin-top: var(--space-4); padding-top: var(--space-4); border-top: 1px solid var(--border); }
.dock-body :deep(h3) { font-size: var(--fs-base); margin: 0 0 var(--space-2); }

.dock-tabs { width: 92px; flex-shrink: 0; display: flex; flex-direction: column; gap: var(--space-1); padding: var(--space-3) 6px;
  background: var(--surface); border-left: 1px solid var(--border); overflow-y: auto; }
.dock-tab {
  position: relative; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 5px;
  min-height: 60px; padding: 6px 2px; border: 0; border-radius: var(--radius-lg); background: transparent; color: var(--text-2);
  font-family: inherit; font-size: var(--fs-xs); font-weight: var(--fw-semibold); line-height: 1.2; cursor: pointer;
  transition: background-color var(--transition), color var(--transition);
}
.dock-tab:hover { background: var(--surface-3); color: var(--text); }
.dock-tab.active { background: var(--accent-subtle); color: var(--accent-text); }
.dock-dot { position: absolute; top: 8px; right: 22px; width: 9px; height: 9px; border-radius: 50%; border: 2px solid var(--surface);
  box-sizing: content-box; }
.dock-dot.is-ok { background: var(--success); }
.dock-dot.is-warn { background: var(--warning); }
.dock-dot.is-error { background: var(--danger); }
.dock-all {
  margin-top: auto; min-height: 48px; padding: 4px; border: 1px solid var(--border-strong); border-radius: var(--radius-lg);
  background: var(--surface); color: var(--text); font-family: inherit; font-size: var(--fs-xs); font-weight: var(--fw-semibold); cursor: pointer;
}
.dock-all:hover { background: var(--surface-2); }

@media (max-width: 1000px) {
  .dock { flex-direction: column-reverse; border-left: none; border-top: 1px solid var(--border); }
  .dock-panels, .dock-panels.is-wide { width: auto; overflow: visible; }
  .dock-panels.is-wide { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .dock-tabs { width: auto; flex-direction: row; flex-wrap: wrap; border-left: none; }
  .dock-tab { flex: 1 1 76px; }
  .dock-all { margin: 0; flex: 1 1 76px; }
}
</style>
