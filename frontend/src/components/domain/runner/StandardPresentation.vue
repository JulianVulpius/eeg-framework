<template>
  <div class="card presentation-block" data-testid="runner-presentation">
    <AppIcon name="film" :size="24" />
    <div class="presentation-text">
      <strong>{{ presentation?.playlist?.name || $t('views.runner.presentation_gone') }}</strong>
      <span v-if="presentation?.trigger_group" class="muted">{{ $t('views.runner.presentation_markers', { name: presentation.trigger_group.name }) }}</span>
      <span v-if="shown" class="state is-done" data-testid="presentation-shown"><AppIcon name="check" tone="ok" :size="14" /> {{ $t('views.runner.presentation_shown') }}</span>
      <span v-else class="state">{{ $t(preview ? 'preview.presentation' : presentation?.trigger_group ? 'views.runner.presentation_open_hint' : 'views.runner.presentation_open_hint_group') }}</span>
    </div>
    <button v-if="!preview && mayOpen && presentation?.playlist" type="button" :class="shown ? 'btn-secondary' : 'btn-primary'" data-testid="presentation-open" @click="$emit('open')">
      <AppIcon name="play" /> {{ $t(shown ? 'views.runner.presentation_again' : 'views.runner.presentation_open') }}
    </button>
  </div>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'

defineProps({
  presentation: { type: Object, default: null },
  shown: { type: Boolean, default: false },
  mayOpen: { type: Boolean, default: false },
  preview: { type: Boolean, default: false }
})
defineEmits(['open'])
</script>

<style scoped>
.presentation-block { display: flex; align-items: center; gap: var(--space-4); padding: var(--space-4) var(--space-5); flex-wrap: wrap; }
.presentation-text { flex: 1; min-width: 200px; display: grid; gap: 2px; }
.muted, .state { color: var(--text-muted); font-size: var(--fs-sm); }
.state.is-done { color: var(--success-text); display: inline-flex; align-items: center; gap: 4px; }
</style>
