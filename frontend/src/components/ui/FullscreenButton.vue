<template>
  <button
    v-if="supported" type="button" class="btn-icon fullscreen-button" data-testid="fullscreen-toggle"
    :title="active ? $t('fullscreen.leave') : $t('fullscreen.enter')" :aria-label="active ? $t('fullscreen.leave') : $t('fullscreen.enter')"
    :aria-pressed="active ? 'true' : 'false'" @click="toggle"
  >
    <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">
      <path v-if="!active" d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" />
      <path v-else d="M9 4v5H4M15 4v5h5M9 20v-5H4M15 20v-5h5" />
    </svg>
  </button>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { isFullscreen, toggleFullscreen } from '@/utils/ui/fullscreen'

const supported = typeof document !== 'undefined' && Boolean(document.documentElement?.requestFullscreen)
const active = ref(isFullscreen(document))
const update = () => { active.value = isFullscreen(document) }
const toggle = () => toggleFullscreen(document).finally(update)

onMounted(() => document.addEventListener('fullscreenchange', update))
onBeforeUnmount(() => document.removeEventListener('fullscreenchange', update))
</script>

<style scoped>
.fullscreen-button svg { fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
</style>
