<template>
  <p v-if="message" class="inline-error-message" role="alert">
    <AppIcon name="alert" /> {{ message }}
  </p>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'
defineProps({
  message: {
    type: String,
    default: ''
  }
})
</script>

<style scoped>
.inline-error-message { margin: 4px 0 0; font-size: var(--fs-sm); color: var(--danger-text); }
</style>
