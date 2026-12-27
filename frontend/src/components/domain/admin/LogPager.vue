<template>
  <div v-if="pages > 1" class="pager">
    <button type="button" class="btn-secondary btn-sm" :disabled="page <= 1" @click="$emit('open', page - 1)">
      <AppIcon name="arrowLeft" /> {{ $t('audit.newer') }}
    </button>
    <span>{{ $t('audit.page_of', { page, pages }) }}</span>
    <button type="button" class="btn-secondary btn-sm" :disabled="page >= pages" @click="$emit('open', page + 1)">
      {{ $t('audit.older') }} <AppIcon name="arrowRight" />
    </button>
  </div>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'

defineProps({ page: { type: Number, required: true }, pages: { type: Number, required: true } })
defineEmits(['open'])
</script>

<style scoped>
.pager { display: flex; justify-content: center; align-items: center; gap: var(--space-4); margin-top: var(--space-4); font-size: var(--fs-sm); }
</style>
