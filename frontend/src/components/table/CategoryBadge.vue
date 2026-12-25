<template>
  <span v-if="name" class="badge category-badge">{{ name }}</span>
  <span v-else class="text-faint">-</span>
</template>

<script setup>
defineProps({
  name: { type: String, default: '' }
})
</script>
