<template>
  <div class="card presentation-block" data-testid="runner-presentation">
    <AppIcon name="film" :size="24" />
    <div class="presentation-text">
      <template v-if="!forSubject">
        <strong>{{ presentation?.playlist?.name || $t('views.runner.presentation_gone') }}</strong>
        <span v-if="presentation?.trigger_group" class="muted">
          {{ $t('views.runner.presentation_markers', { name: presentation.trigger_group.name }) }}
        </span>
      </template>
      <span v-if="shown" class="state is-done" data-testid="presentation-shown">
        <AppIcon name="check" tone="ok" :size="14" /> {{ $t('views.runner.presentation_shown') }}
      </span>
      <span v-else :class="{ state: !forSubject }">{{ $t(openHint) }}</span>
    </div>
    <button v-if="!preview && mayOpen && presentation?.playlist" type="button" :class="shown ? 'btn-secondary' : 'btn-primary'"
            data-testid="presentation-open" @click="$emit('open')">
      <AppIcon name="play" /> {{ $t(shown ? 'views.runner.presentation_again' : 'views.runner.presentation_open') }}
    </button>
    <WarningModal
      :isOpen="!!question" :title="$t('views.runner.presentation_missing_title')"
      :message="$t(`views.runner.presentation_missing${mayOpen ? '' : '_subject'}`)"
      :confirmText="$t('views.runner.upload_skip_confirm')" :hideCancel="false" @confirm="settle(true)" @cancel="settle(false)" @close="settle(false)"
    />
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import WarningModal from '@/components/ui/WarningModal.vue'

const props = defineProps({
  presentation: { type: Object, default: null },
  shown: { type: Boolean, default: false },
  required: { type: Boolean, default: true },
  mayOpen: { type: Boolean, default: false },
  preview: { type: Boolean, default: false }
})
defineEmits(['open'])

const forSubject = computed(() => !props.preview && !props.mayOpen)
const openHint = computed(() => {
  if (props.preview) return 'preview.presentation'
  if (forSubject.value) return 'views.runner.presentation_missing_subject'
  return props.presentation?.trigger_group ? 'views.runner.presentation_open_hint' : 'views.runner.presentation_open_hint_group'
})

const question = ref(null)
const settle = (goOn) => {
  const ask = question.value
  question.value = null
  if (goOn) ask?.resolve()
  else ask?.reject(new Error('presentation not shown'))
}
const submit = () => {
  if (props.preview || props.shown || !props.presentation?.playlist || !props.required) return Promise.resolve()
  return new Promise((resolve, reject) => { question.value = { resolve, reject } })
}
defineExpose({ submit })
</script>

<style scoped>
.presentation-block { display: flex; align-items: center; gap: var(--space-4); padding: var(--space-4) var(--space-5); flex-wrap: wrap; }
.presentation-text { flex: 1; min-width: 200px; display: grid; gap: 2px; }
.muted, .state { color: var(--text-muted); font-size: var(--fs-sm); }
.state.is-done { color: var(--success-text); display: inline-flex; align-items: center; gap: 4px; }
</style>
