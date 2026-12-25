<template>
  <footer class="desk-bar control-buttons" data-tour="control-bar">
    <button v-if="isRunning" type="button" class="btn btn-danger" @click="$emit('stop')">
      <AppIcon name="stop" filled :size="18" /> {{ $t('actions.stop') }}
    </button>
    <button v-else-if="isCompleted" type="button" class="btn btn-primary btn-reset" :disabled="isFinishing" @click="$emit('again')">
      {{ $t('views.session_control.btn_again') }}
    </button>
    <button v-else type="button" class="btn btn-primary" :disabled="!canStart" @click="$emit('start')">
      <AppIcon name="play" filled :size="18" /> {{ $t('actions.start') }}
    </button>
    <button v-if="isRunning && canPause" type="button" class="btn btn-secondary btn-pause" @click="$emit('pause')">
      <AppIcon :name="isPaused ? 'play' : 'pause'" :size="18" /> {{ isPaused ? $t('actions.resume') : $t('actions.pause') }}
    </button>
    <span class="desk-time" data-testid="control-time">{{ formatElapsed(seconds) }} <small v-if="totalTime">/ {{ totalTime }}</small></span>
    <span class="desk-say" data-testid="control-say">{{ sentence }}</span>
    <span class="desk-state" :class="`is-${state.tone}`" role="status" :title="state.title" data-testid="control-state">
      <AppIcon :name="state.icon" /> {{ state.text }}
    </span>
  </footer>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'
import { formatElapsed } from '@/utils/signals/biosignal'

defineProps({
  isRunning: { type: Boolean, required: true },
  isCompleted: { type: Boolean, required: true },
  isPaused: { type: Boolean, required: true },
  isFinishing: { type: Boolean, required: true },
  canStart: { type: Boolean, required: true },
  canPause: { type: Boolean, required: true },
  seconds: { type: Number, required: true },
  totalTime: { type: String, default: '' },
  sentence: { type: String, required: true },
  state: { type: Object, required: true }
})
defineEmits(['start', 'stop', 'pause', 'again'])
</script>
