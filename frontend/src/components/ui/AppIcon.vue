<template>
  <svg
    class="app-icon" :class="tone ? `tone-${tone}` : ''" viewBox="0 0 24 24" :width="size" :height="size"
    :fill="filled ? 'currentColor' : 'none'" stroke="currentColor"
    :stroke-width="stroke" stroke-linecap="round" stroke-linejoin="round" focusable="false"
    :aria-hidden="label ? undefined : 'true'" :role="label ? 'img' : undefined" :aria-label="label || undefined"
  >
    <path v-for="(path, index) in paths" :key="index" :d="path" />
  </svg>
</template>

<script setup>
import { computed } from 'vue'
import { ICONS } from '@/utils/ui/icons'

const props = defineProps({
  name: { type: String, required: true },
  size: { type: [Number, String], default: 16 },
  stroke: { type: [Number, String], default: 2 },
  label: { type: String, default: '' },
  tone: { type: String, default: '', validator: value => ['', 'ok', 'error', 'warn', 'muted', 'accent'].includes(value) },
  filled: { type: Boolean, default: false }
})

const paths = computed(() => ICONS[props.name] || [])
</script>

<style scoped>
.app-icon { display: inline-block; flex-shrink: 0; vertical-align: -0.15em; }
.tone-ok { color: var(--success-text); }
.tone-error { color: var(--danger-text); }
.tone-warn { color: var(--warning-text); }
.tone-muted { color: var(--text-muted); }
.tone-accent { color: var(--accent-text); }
</style>
