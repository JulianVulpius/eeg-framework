<template>
  <div class="options" :class="{ 'is-locked': locked }" data-testid="control-options">
    <label class="option">
      <input type="checkbox" v-model="autoTransition" :disabled="locked" />
      <span><strong>{{ $t('views.session_control.auto_transition') }}</strong><small>{{ $t('views.session_control.auto_transition_info') }}</small></span>
    </label>
    <div v-if="autoTransition" class="form-group transition-time">
      <label for="transition-time">{{ $t('views.session_control.transition_time') }}</label>
      <input id="transition-time" type="number" v-model="transitionTime" min="0" step="0.001" class="form-control" :disabled="locked" />
    </div>
    <label class="option">
      <input type="checkbox" v-model="blackscreen" :disabled="locked" />
      <span><strong>{{ $t('views.session_control.blackscreen_mode') }}</strong><small>{{ $t('views.session_control.blackscreen_info') }}</small></span>
    </label>
    <label class="option">
      <input type="checkbox" v-model="photodiode" :disabled="locked" />
      <span><strong>{{ $t('views.session_control.photodiode') }}</strong><small>{{ $t('views.session_control.photodiode_info') }}</small></span>
    </label>
    <label class="option">
      <input type="checkbox" v-model="pauseEnabled" :disabled="locked" />
      <span><strong>{{ $t('views.session_control.pause_enabled') }}</strong><small>{{ $t('views.session_control.pause_info') }}</small></span>
    </label>
  </div>
</template>

<script setup>
defineProps({ locked: { type: Boolean, default: false } })

const autoTransition = defineModel('autoTransition', { type: Boolean })
const transitionTime = defineModel('transitionTime')
const blackscreen = defineModel('blackscreen', { type: Boolean })
const photodiode = defineModel('photodiode', { type: Boolean })
const pauseEnabled = defineModel('pauseEnabled', { type: Boolean })
</script>

<style scoped>
.is-locked { opacity: 0.7; }
.option { display: flex; align-items: flex-start; gap: 10px; margin: 0; padding: var(--space-3) 0; border-top: 1px solid var(--border); cursor: pointer; font-weight: normal; }
.option:first-child { border-top: none; padding-top: var(--space-1); }
.option input { margin-top: 3px; }
.option small { display: block; margin-top: 2px; color: var(--text-muted); font-size: var(--fs-sm); line-height: 1.4; }
.transition-time { margin: 0 0 var(--space-3) 26px; }
</style>
