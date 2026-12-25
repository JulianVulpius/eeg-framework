<template>
  <span class="stimulus-thumb" :class="{ 'is-small': small }" aria-hidden="true">
    <img v-if="stimulus.type === 'IMAGE' && stimulus.file && !broken" :src="stimulus.file" alt="" loading="lazy" decoding="async"
         @error="broken = true" />
    <AppIcon v-else :name="ICONS[stimulus.type] || 'blocks'" :size="small ? 14 : 17" />
  </span>
</template>

<script setup>
import { ref, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'

const ICONS = { IMAGE: 'image', AUDIO: 'volume', VIDEO: 'film', CUSTOM: 'blocks' }

const props = defineProps({
  stimulus: { type: Object, required: true },
  small: { type: Boolean, default: false }
})
const broken = ref(false)
watch(() => props.stimulus.file, () => { broken.value = false })
</script>

<style scoped>
.stimulus-thumb { display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0; width: 56px; height: 40px;
  border: 1px solid var(--border); border-radius: var(--radius-sm); background: var(--surface-2); color: var(--text-muted); overflow: hidden; }
.stimulus-thumb.is-small { width: 40px; height: 30px; }
.stimulus-thumb img { width: 100%; height: 100%; object-fit: cover; }
</style>
