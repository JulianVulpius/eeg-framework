<template>
  <button v-if="allowed" type="button" class="row-name" :title="title || $t('list.open', { name })" data-testid="row-name" @click="$emit('open')">
    {{ name }}
  </button>
  <strong v-else>{{ name }}</strong>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useAuth } from '@/composables/useAuth'
import { areaForPath } from '@/utils/permissions'

const props = defineProps({
  name: { type: String, default: '' },
  title: { type: String, default: '' },
  area: { type: String, default: '' },
  level: { type: String, default: 'edit' }
})
defineEmits(['open'])

const path = useRoute()?.path || ''
const auth = useAuth()
const allowed = computed(() => auth.can(props.area || areaForPath(path), props.level))
</script>
