<template>
  <div v-if="dirty" class="save-bar" role="region" :aria-label="$t('unsaved.bar')" data-testid="save-bar">
    <span class="save-bar-text"><AppIcon name="pencil" :size="15" /> {{ $t('unsaved.bar') }}</span>
    <button type="button" class="btn-secondary" :disabled="saving" data-testid="save-bar-reset" @click="$emit('reset')">
      {{ $t('modal.discard') }}
    </button>
    <button type="button" class="btn-primary" :disabled="saving || blocked" data-testid="save-bar-save" @click="$emit('save')">
      {{ saving ? $t('common.saving') : $t('actions.save') }}
    </button>
  </div>
</template>

<script setup>
import { onBeforeUnmount, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'

const props = defineProps({
  dirty: { type: Boolean, default: false },
  saving: { type: Boolean, default: false },
  blocked: { type: Boolean, default: false }
})
defineEmits(['save', 'reset'])

const mark = (on) => document.documentElement.classList.toggle('has-save-bar', on)
watch(() => props.dirty, mark, { immediate: true })
onBeforeUnmount(() => mark(false))
</script>

<style scoped>
.save-bar {
  position: sticky; bottom: var(--space-3); z-index: 60;
  display: flex; align-items: center; justify-content: flex-end; flex-wrap: wrap; gap: var(--space-3);
  margin-top: var(--space-5); padding: var(--space-3) var(--space-4);
  background: var(--surface); border: 1px solid var(--border-strong); border-radius: var(--radius-lg); box-shadow: var(--shadow-lg);
}
.save-bar-text { display: inline-flex; align-items: center; gap: 6px; margin-right: auto; color: var(--warning-text); font-weight: var(--fw-semibold);
  }
</style>
