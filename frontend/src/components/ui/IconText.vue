<template>
  <span class="icon-text"><template v-for="(part, index) in parts" :key="index"><AppIcon
    v-if="part.icon" :name="part.icon" size="1em" :label="part.char" class="icon-text-symbol" /><template
    v-else>{{ part.text }}</template></template></span>
</template>

<script setup>
import { computed } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { iconParts } from '@/utils/ui/iconText'

const props = defineProps({ text: { type: String, default: '' } })
const parts = computed(() => iconParts(props.text))
</script>

<style scoped>
.icon-text-symbol { vertical-align: -0.125em; }
</style>
