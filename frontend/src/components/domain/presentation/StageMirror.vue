<template>
  <div class="stage-center stage-mirror" data-testid="stage-mirror">
    <template v-if="!isBlack">
      <img v-if="item?.type === 'IMAGE'" :src="item.file" alt="" />
      <p v-else-if="item?.type === 'CUSTOM'">{{ item.description }}</p>
      <AppIcon v-else :name="item?.type === 'AUDIO' ? 'music' : 'film'" :size="64" />
    </template>
    <span class="stage-note" :class="{ 'is-bad': isHidden }">
      {{ isHidden ? $t('views.session_control.participant_hidden') : $t('views.session_control.participant_shows', { name: item?.name || '' }) }}
    </span>
  </div>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'

defineProps({
  item: { type: Object, default: null },
  isBlack: { type: Boolean, default: false },
  isHidden: { type: Boolean, default: false }
})
</script>

<style scoped>
.stage-mirror { background: var(--stage); }
.stage-mirror img { max-width: 100%; max-height: 100%; min-height: 0; object-fit: contain; }
.stage-mirror p { margin: 0; font-size: 1.75rem; color: var(--stage-text); }
.stage-note { font-size: var(--fs-sm); color: var(--stage-muted); }
.stage-note.is-bad { padding: 6px 12px; border-radius: var(--radius); background: var(--danger); color: #fff; font-weight: var(--fw-semibold); }
</style>
