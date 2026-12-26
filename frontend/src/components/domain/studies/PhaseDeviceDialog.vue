<template>
  <BaseModal :isOpen="true" :title="config.device_name" @close="$emit('close')">
    <div data-testid="device-dialog">
      <p v-if="config.in_use" class="note note-warning">{{ $t('views.events.in_use_warning') }}</p>
      <div class="channels-head">
        <h3>{{ $t('views.events.expected_channels') }}</h3>
        <button v-if="canEdit && channels.length && shown.length !== channels.length" type="button" class="btn-secondary btn-sm"
                @click="store([...channels])">
          <AppIcon name="undo" /> {{ $t('study.all_channels') }}
        </button>
      </div>
      <p v-if="!shown.length" class="hint-text">{{ $t('views.events.no_channels_defined') }}</p>
      <ul v-else class="channels">
        <li v-for="channel in shown" :key="channel">{{ channel }}
          <button v-if="canEdit" type="button" class="btn-icon" :aria-label="`${$t('common.remove')}: ${channel}`" :title="$t('common.remove')"
                  @click="store(shown.filter(entry => entry !== channel))">
            <AppIcon name="x" :size="13" />
          </button>
        </li>
      </ul>
      <div v-if="config.metadata_instance" class="settings">
        <button type="button" class="btn-secondary" @click="settings = true">
          <AppIcon name="sliders" /> {{ $t(canEdit ? 'views.events.edit_settings' : 'views.report.device_settings') }}
        </button>
      </div>
      <div class="modal-actions">
        <button v-if="canEdit" type="button" class="btn-secondary remove" data-testid="device-remove" @click="remove">
          <AppIcon name="x" /> {{ $t('study.device_remove') }}
        </button>
        <button type="button" class="btn-primary" @click="$emit('close')">{{ $t('actions.close') }}</button>
      </div>
    </div>
    <PhaseConfigMetadataModal :isOpen="settings" :instanceId="config.metadata_instance" :configName="config.device_name"
                              :canEdit="canEdit" @close="settings = false" />
  </BaseModal>
</template>

<script setup>
import { ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import PhaseConfigMetadataModal from '@/components/domain/studies/PhaseConfigMetadataModal.vue'
import api, { reportApiError } from '@/services/api'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useSaveQueue } from '@/composables/useSaveQueue'

const props = defineProps({
  config: { type: Object, required: true },
  channels: { type: Array, default: () => [] },
  canEdit: { type: Boolean, default: false }
})
const emit = defineEmits(['close', 'saved', 'removed'])

const { requireConfirmation } = useGlobalModal()
const shown = ref([...(props.config.expected_channels || [])])
const settings = ref(false)
const url = `event-management/phase-device-configs/${props.config.id}/`

let stored = shown.value
const { enqueue } = useSaveQueue((error) => {
  shown.value = stored
  reportApiError(error)
})
const store = (list) => {
  shown.value = list
  enqueue(async () => {
    await api.patch(url, { expected_channels: list }, { hideToast: true })
    stored = list
    emit('saved')
  })
}

const remove = () => {
  requireConfirmation(async () => {
    try {
      await api.delete(url, { hideToast: true })
      emit('removed')
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `${url}delete-preview/` })
}
</script>

<style scoped>
.channels-head { display: flex; align-items: center; justify-content: space-between; gap: var(--space-3); margin-bottom: var(--space-2); }
.channels-head h3 { margin: 0; font-size: var(--fs-md); }
.channels { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: var(--space-2); }
.channels li { display: inline-flex; align-items: center; gap: 4px; padding: 2px 4px 2px 10px; border: 1px solid var(--border);
  border-radius: var(--radius-full); background: var(--surface-2); font-size: var(--fs-sm); }
.settings { margin-top: var(--space-4); }
.remove { margin-right: auto; color: var(--danger-text); }
</style>
