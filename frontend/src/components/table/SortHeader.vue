<template>
  <th scope="col" :aria-sort="direction">
    <button type="button" class="sort-button" :class="{ active }" :title="$t('list.sort_by', { column: title })" :data-testid="`sort-${column}`"
            @click="list.sortBy(column)">
      {{ title }}
      <AppIcon :name="active && list.order.value.down ? 'arrowDown' : 'arrowUp'" :size="12" class="sort-mark" />
    </button>
  </th>
</template>

<script setup>
import { computed } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'

const props = defineProps({
  list: { type: Object, required: true },
  column: { type: String, required: true },
  title: { type: String, required: true }
})
const active = computed(() => props.list.order.value.column === props.column)
const direction = computed(() => {
  if (!active.value) return null
  return props.list.order.value.down ? 'descending' : 'ascending'
})
</script>
