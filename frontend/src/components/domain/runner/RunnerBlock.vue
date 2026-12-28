<template>
  <component :is="block.is" v-if="block" ref="shown" v-bind="block.props" />
  <div v-else-if="teamOnly" class="unknown-component card">{{ $t('my_data.team_component') }}</div>
  <div v-else class="unknown-component card">
    <AppIcon name="alert" tone="warn" /> {{ $t('views.runner.unknown_component') }}: {{ component.type }}
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import StandardAddonBlock from '@/components/domain/runner/StandardAddonBlock.vue'
import StandardDeviceSetup from '@/components/domain/runner/StandardDeviceSetup.vue'
import StandardDocumentBlock from '@/components/domain/runner/StandardDocumentBlock.vue'
import StandardGalleryBlock from '@/components/domain/runner/StandardGalleryBlock.vue'
import StandardMediaBlock from '@/components/domain/runner/StandardMediaBlock.vue'
import StandardMetadataForm from '@/components/domain/runner/StandardMetadataForm.vue'
import StandardPresentation from '@/components/domain/runner/StandardPresentation.vue'
import StandardRecordingUpload from '@/components/domain/runner/StandardRecordingUpload.vue'
import StandardTextBlock from '@/components/domain/runner/StandardTextBlock.vue'

const props = defineProps({
  component: { type: Object, required: true },
  sessionId: { type: [String, Number], required: true },
  blueprint: { type: Object, required: true },
  active: { type: Boolean, default: false },
  selfMode: { type: Boolean, default: false },
  mayOpen: { type: Boolean, default: true }
})
const emit = defineEmits(['next', 'open'])

const TEAM_ONLY = ['RECORDING_UPLOAD', 'DEVICE_SETUP', 'PRESENTATION']
const teamOnly = computed(() => props.selfMode && TEAM_ONLY.includes(props.component.type))

const BLOCKS = {
  TEXT_BLOCK: ({ parameters }) => ({ is: StandardTextBlock, props: { parameters } }),
  METADATA_FORM: ({ parameters, form }, stored) => ({ is: StandardMetadataForm, props: { parameters, form, ...stored } }),
  RECORDING_UPLOAD: (component, stored, study) => ({ is: StandardRecordingUpload, props: { ...stored, ...study } }),
  MEDIA: ({ parameters, gallery, media }) => (gallery
    ? { is: StandardGalleryBlock, props: { parameters, gallery, active: props.active } }
    : { is: StandardMediaBlock, props: { parameters, media, active: props.active } }),
  DOCUMENT: ({ parameters, media, confirmed_at: confirmedAt }, stored) =>
    ({ is: StandardDocumentBlock, props: { parameters, media, confirmedAt: confirmedAt || null, active: props.active, ...stored } }),
  ADDON: ({ parameters, form, name, addon_media: media }, stored) => ({
    is: StandardAddonBlock,
    props: {
      parameters, form: form || null, componentName: name, media: media || [], active: props.active, selfMode: props.selfMode,
      turn: props.blueprint.turn, ...stored,
      onNext: () => emit('next')
    }
  }),
  PRESENTATION: ({ presentation, shown: wasShown, parameters }) => ({
    is: StandardPresentation,
    props: {
      presentation, shown: !!wasShown, required: parameters?.required !== false, mayOpen: props.mayOpen, onOpen: () => emit('open')
    }
  }),
  DEVICE_SETUP: ({ parameters, needed_devices: needed }, { sessionId }, study) =>
    ({ is: StandardDeviceSetup, props: { parameters, needed: needed || [], sessionId, ...study } })
}

const block = computed(() => {
  if (teamOnly.value) return null
  const { component, blueprint, sessionId } = props
  const stored = { componentId: component.id, repeat: component.repeat || 0, sessionId }
  const study = { eventId: blueprint.event_id, pageGroupId: blueprint.page_group_id, eventGroupId: blueprint.event_group_id }
  return BLOCKS[component.type]?.(component, stored, study) || null
})

const shown = ref(null)
defineExpose({ submit: () => shown.value?.submit?.(), saveIfComplete: () => shown.value?.saveIfComplete?.() })
</script>

<style scoped>
.unknown-component { text-align: center; color: var(--text-muted); }
</style>
