<template>
  <div class="stage-preview" :class="{ 'is-dim': isDim }" aria-hidden="true">
    <img v-if="item.type === 'IMAGE'" :src="item.file" alt="" />
    <p v-else-if="item.type === 'CUSTOM'">{{ item.description }}</p>
    <AppIcon v-else :name="item.type === 'AUDIO' ? 'music' : 'film'" :size="64" />
  </div>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'

defineProps({
  item: { type: Object, required: true },
  isDim: { type: Boolean, default: false }
})
</script>

<style scoped>
.stage-preview { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; padding: 24px; color: var(--stage-muted);
  }
.stage-preview img { max-width: 100%; max-height: 100%; min-height: 0; object-fit: contain; }
.stage-preview p { margin: 0; font-size: 1.75rem; color: var(--stage-text); }
.stage-preview.is-dim { opacity: 0.18; }
</style>
