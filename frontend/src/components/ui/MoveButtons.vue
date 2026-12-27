<template>
  <button type="button" class="btn-icon" :disabled="index === 0" :title="$t('actions.move_up')" :aria-label="`${$t('actions.move_up')}: ${name}`"
          @click="$emit('move', -1)">
    <AppIcon name="chevronUp" />
  </button>
  <button type="button" class="btn-icon" :disabled="index === count - 1" :title="$t('actions.move_down')"
          :aria-label="`${$t('actions.move_down')}: ${name}`" @click="$emit('move', 1)">
    <AppIcon name="chevronDown" />
  </button>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'

defineProps({
  name: { type: String, required: true },
  index: { type: Number, required: true },
  count: { type: Number, required: true }
})
defineEmits(['move'])
</script>
