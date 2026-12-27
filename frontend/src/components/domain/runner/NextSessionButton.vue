<template>
  <button v-if="next" type="button" class="btn-secondary" :disabled="isStarting" data-testid="runner-next-session" @click="start">
    <AppIcon name="play" /> {{ $t('views.runner.next_session', { name: next.identifier }) }}
  </button>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'
import { useNextSession } from '@/composables/useNextSession'

const props = defineProps({
  sessionId: { type: [String, Number], required: true },
  scope: { type: String, default: 'ALL' }
})
const { next, isStarting, start } = useNextSession(props.sessionId, props.scope)
</script>
