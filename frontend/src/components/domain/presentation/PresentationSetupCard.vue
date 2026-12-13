<template>
  <div class="card" :class="{ 'is-locked': locked }">
    <h3 class="card-title">{{ $t('views.session_control.setup') }}</h3>

    <div class="form-group setup-field">
      <BaseSearchSelect v-model="session" :options="sessions" :label="$t('views.session_control.linked_session')" :nullLabel="$t('views.session_control.no_session')" />
    </div>
    <p class="hint">{{ session ? $t('views.session_control.linked_session_info') : $t('views.session_control.no_session_info') }}</p>

    <div class="form-group setup-field mt-15">
      <BaseSearchSelect v-model="playlist" :options="playlists" :label="$t('views.session_control.select_playlist')" :nullLabel="$t('views.session_control.no_playlist')" />
    </div>

    <div class="form-group setup-field mt-15">
      <BaseSearchSelect v-model="triggerGroup" :options="triggerGroups" :label="$t('views.session_control.select_group')" :nullLabel="$t('views.session_control.no_hotkeys')" />
    </div>
    <p class="hint">{{ $t('views.session_control.search_hint') }}</p>

    <details class="options-box" :open="optionsOpen" data-testid="control-options" @toggle="optionsOpen = $event.target.open">
      <summary>{{ activeOptions ? $t('views.session_control.options_active', { n: activeOptions }) : $t('views.session_control.options') }}</summary>
    <div class="options">
      <label class="option">
        <input type="checkbox" v-model="autoTransition" />
        <div>
          <strong>{{ $t('views.session_control.auto_transition') }}</strong>
          <p class="hint">{{ $t('views.session_control.auto_transition_info') }}</p>
        </div>
      </label>

      <div class="form-group transition-time" v-if="autoTransition">
        <label>{{ $t('views.session_control.transition_time') }}</label>
        <input type="number" v-model="transitionTime" min="0" step="0.001" class="form-control" />
      </div>

      <label class="option">
        <input type="checkbox" v-model="blackscreen" />
        <div>
          <strong>{{ $t('views.session_control.blackscreen_mode') }}</strong>
          <p class="hint">{{ $t('views.session_control.blackscreen_info') }}</p>
        </div>
      </label>

      <label class="option">
        <input type="checkbox" v-model="photodiode" />
        <div>
          <strong>{{ $t('views.session_control.photodiode') }}</strong>
          <p class="hint">{{ $t('views.session_control.photodiode_info') }}</p>
        </div>
      </label>

      <label class="option">
        <input type="checkbox" v-model="pauseEnabled" />
        <div>
          <strong>{{ $t('views.session_control.pause_enabled') }}</strong>
          <p class="hint">{{ $t('views.session_control.pause_info') }}</p>
        </div>
      </label>
    </div>
    </details>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'

defineProps({
  sessions: { type: Array, default: () => [] },
  playlists: { type: Array, default: () => [] },
  triggerGroups: { type: Array, default: () => [] },
  locked: { type: Boolean, default: false }
})

const session = defineModel('session')
const playlist = defineModel('playlist')
const triggerGroup = defineModel('triggerGroup')
const autoTransition = defineModel('autoTransition', { type: Boolean })
const transitionTime = defineModel('transitionTime')
const blackscreen = defineModel('blackscreen', { type: Boolean })
const photodiode = defineModel('photodiode', { type: Boolean })
const pauseEnabled = defineModel('pauseEnabled', { type: Boolean })

const activeOptions = computed(() => [autoTransition.value, blackscreen.value, photodiode.value, pauseEnabled.value].filter(Boolean).length)
const optionsOpen = ref(activeOptions.value > 0)
</script>

<style scoped>
.is-locked { opacity: 0.7; pointer-events: none; }
.setup-field { margin-bottom: 0; }
.options-box { margin-top: 20px; }
.options-box summary { cursor: pointer; font-weight: var(--fw-semibold); color: var(--text-2); }
.options { margin-top: 12px; display: flex; flex-direction: column; gap: 12px; }
.option { display: flex; align-items: flex-start; gap: 8px; cursor: pointer; }
.option input { margin-top: 4px; }
.hint { margin: 0; font-size: var(--fs-sm); color: var(--text-muted); }
.transition-time { margin-top: 5px; margin-left: 25px; }
</style>
