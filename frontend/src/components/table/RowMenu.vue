<template>
  <span class="row-menu" @focusout="leave">
    <button
      ref="trigger" type="button" :class="text ? 'btn-secondary btn-sm' : 'btn-icon'" aria-haspopup="menu" :aria-expanded="open ? 'true' : 'false'"
      :title="text ? null : $t('list.more_actions')" :aria-label="label" :data-testid="testid" @click.stop="toggle" @keydown.down.prevent="show"
    ><AppIcon :name="text ? 'plus' : 'more'" :size="16" /> {{ text }}</button>
    <Teleport to="body">
      <div v-if="open" ref="panel" class="row-menu-panel" role="menu" :style="style" @focusout="leave" @keydown="onKey">
        <button
          v-for="action in actions" :key="action.key" type="button" role="menuitem" :class="{ danger: action.danger }"
          :data-testid="`row-${action.key}`" :aria-label="action.aria || null" @click="run(action)"
        ><AppIcon :name="action.icon" :size="16" /> {{ action.label }}</button>
      </div>
    </Teleport>
  </span>
</template>

<script setup>
import { nextTick, onBeforeUnmount, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'

defineProps({
  actions: { type: Array, required: true },
  label: { type: String, required: true },
  text: { type: String, default: '' },
  testid: { type: String, default: 'row-menu' }
})

const open = ref(false)
const trigger = ref(null)
const panel = ref(null)
const style = ref({})

const place = () => {
  const box = trigger.value.getBoundingClientRect()
  const size = panel.value.getBoundingClientRect()
  const below = box.bottom + 4 + size.height <= window.innerHeight
  style.value = {
    top: `${below ? box.bottom + 4 : Math.max(8, box.top - 4 - size.height)}px`,
    left: `${Math.max(8, Math.min(box.right - size.width, window.innerWidth - size.width - 8))}px`
  }
}

const follow = () => {
  const box = trigger.value?.getBoundingClientRect()
  const seen = box && document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2)
  if (seen && (trigger.value.contains(seen) || panel.value?.contains(seen))) place()
  else close()
}

const close = () => {
  if (!open.value) return
  open.value = false
  window.removeEventListener('scroll', follow, true)
  window.removeEventListener('resize', close)
}

const show = async () => {
  open.value = true
  style.value = { visibility: 'hidden' }
  await nextTick()
  place()
  await nextTick()
  panel.value?.querySelector('button')?.focus()
  window.addEventListener('scroll', follow, true)
  window.addEventListener('resize', close)
}
const toggle = () => (open.value ? close() : show())

const leave = (event) => {
  const next = event.relatedTarget
  if (next && (panel.value?.contains(next) || trigger.value?.contains(next))) return
  if (next || !document.hasFocus()) close()
}

const run = (action) => {
  close()
  trigger.value?.focus()
  action.run()
}

const onKey = (event) => {
  const entries = [...panel.value.querySelectorAll('button')]
  const at = entries.indexOf(document.activeElement)
  const go = { ArrowDown: at + 1, ArrowUp: at - 1, Home: 0, End: entries.length - 1 }[event.key]
  if (go !== undefined) {
    event.preventDefault()
    entries[(go + entries.length) % entries.length].focus()
  } else if (event.key === 'Escape' || event.key === 'Tab') {
    event.stopPropagation()
    if (event.key === 'Escape') event.preventDefault()
    close()
    trigger.value?.focus()
  }
}

const outside = (event) => {
  if (open.value && !panel.value?.contains(event.target) && !trigger.value?.contains(event.target)) close()
}
document.addEventListener('pointerdown', outside, true)
onBeforeUnmount(() => {
  close()
  document.removeEventListener('pointerdown', outside, true)
})
</script>
