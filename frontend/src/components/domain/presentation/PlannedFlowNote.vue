<template>
  <div class="planned-flow" :class="{ 'is-changed': differs }" data-testid="control-flow">
    <p>{{ $t(differs ? 'presentation_flow.differs' : 'presentation_flow.planned') }}</p>
    <button v-if="isOpen" type="button" class="btn-secondary btn-sm" :disabled="locked" data-testid="control-flow-back" @click="$emit('back')">
      {{ $t('presentation_flow.back') }}
    </button>
    <button v-else type="button" class="btn-secondary btn-sm" :disabled="locked" data-testid="control-flow-change" @click="$emit('change')">
      {{ $t('presentation_flow.change') }}
    </button>
  </div>
</template>

<script setup>
defineProps({
  differs: { type: Boolean, required: true },
  isOpen: { type: Boolean, required: true },
  locked: { type: Boolean, required: true }
})
defineEmits(['change', 'back'])
</script>

<style scoped>
.planned-flow { display: flex; align-items: center; justify-content: space-between; gap: var(--space-2); flex-wrap: wrap;
  margin-bottom: var(--space-3);
  padding: var(--space-2) var(--space-3); border-radius: var(--radius); background: var(--accent-subtle); font-size: var(--fs-sm); }
.planned-flow p { margin: 0; flex: 1; min-width: 180px; }
.planned-flow.is-changed { background: var(--warning-subtle); color: var(--warning-text); }
</style>
