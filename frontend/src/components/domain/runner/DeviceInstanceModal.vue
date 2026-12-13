<template>
  <BaseModal 
    :isOpen="isOpen" 
    :title="$t('views.runner.configure_device') + (phaseConfig ? ' - ' + phaseConfig.device_name : '')"
    @close="$emit('close')"
    customClass="large-modal"
  >
    <div v-if="isLoading" class="loading-state text-center p-4">
      {{ $t('common.loading') }}
    </div>

    <div v-else-if="phaseConfig" class="device-instance-form">
      
      <div class="info-banner mb-4 p-3" style="background: var(--accent-subtle); border-left: 4px solid var(--accent); border-radius: var(--radius-sm);">
        <h4 style="margin-top: 0; color: var(--accent-text); font-size: var(--fs-lg);">{{ $t('views.runner.new_recording_instance') }}</h4>
        <p style="margin-bottom: 0; font-size: var(--fs-base); color: var(--text-2);">
          {{ $t('views.runner.check_quality_settings') }}
        </p>
      </div>

      <form @submit.prevent="saveInstance">
        
        <div class="channels-section mb-4">
          <h4 style="border-bottom: 1px solid var(--border); padding-bottom: 8px; margin-bottom: 15px;">
            {{ $t('views.runner.channel_quality') }}
          </h4>
          
          <div v-if="!phaseConfig.expected_channels || phaseConfig.expected_channels.length === 0" class="text-muted italic">
            {{ $t('views.runner.no_specific_channels') }}
          </div>
          
          <div v-else class="channel-quality-grid">
            <div v-for="ch in orderedChannels" :key="ch" class="channel-quality-item form-group">
              <label style="font-weight: 600; color: var(--text); margin-bottom: 4px;">
                {{ ch }}
                <span v-if="channelPosition(ch)" class="channel-position" :title="$t('views.runner.channel_position_title')">#{{ channelPosition(ch) }}</span>
              </label>
              <select v-model="channelStatuses[ch]" class="form-control select-sm">
                <option value="GOOD">{{ $t('views.runner.status_good') }}</option>
                <option value="NOISY">{{ $t('views.runner.status_noisy') }}</option>
                <option value="DISCONNECTED">{{ $t('views.runner.status_disconnected') }}</option>
              </select>
            </div>
          </div>
        </div>

        <div class="metadata-section mb-4" v-if="metadataDefinitions.length > 0">
          <h4 style="border-bottom: 1px solid var(--border); padding-bottom: 8px; margin-bottom: 15px;">
            {{ $t('views.runner.device_settings_overwrite') }}
          </h4>
          
          <div v-for="def in metadataDefinitions" :key="def.id" class="form-group mb-15">
            <label :for="`dev-q-${def.id}`" :id="`dev-ql-${def.id}`">{{ def.name }} <span v-if="def.is_required !== false" class="required-mark">*</span></label>
            <MetadataValueInput
              :def="def"
              v-model="metadataValues[def.id]"
              :required="def.is_required !== false"
              :invalid="!!fieldErrors[def.id]"
              :input-id="`dev-q-${def.id}`"
              :label-id="`dev-ql-${def.id}`"
              @input="fieldErrors[def.id] = ''"
            />
            <BaseInputError :message="fieldErrors[def.id]" />
            <small class="text-muted" v-if="def.description" style="display: block; margin-top: 4px;">{{ def.description }}</small>
          </div>
        </div>

        <div class="modal-actions" style="margin-top: 30px; display: flex; justify-content: flex-end; gap: 10px; border-top: 1px solid var(--border); padding-top: 20px;">
          <button type="button" class="btn-secondary" @click="$emit('close')">
            {{ $t('actions.cancel') }}
          </button>
          <button type="submit" class="btn-primary" :disabled="isSaving">
            {{ isSaving ? $t('common.saving') : $t('views.runner.save_use_instance') }}
          </button>
        </div>
      </form>
    </div>
  </BaseModal> 
</template>

<script setup>
import { ref, watch, computed } from 'vue'
import api, { apiErrorMessage } from '@/services/api'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useI18n } from 'vue-i18n'

const { showWarning } = useGlobalModal()
const { t: translate } = useI18n()
const fieldErrors = ref({})
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import MetadataValueInput from '@/components/ui/MetadataValueInput.vue'
import { emptyFormValue, toApiValue, toFormValue, validateValue } from '@/utils/metadataValues'

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  sessionId: { type: [String, Number], required: true },
  phaseConfig: { type: Object, default: null }
})

const emit = defineEmits(['close', 'saved'])

const isLoading = ref(false)
const isSaving = ref(false)

const channelStatuses = ref({})
const metadataDefinitions = ref([])
const metadataValues = ref({})
const originalMetadataInstanceId = ref(null)

const channelPosition = (ch) => props.phaseConfig?.channel_positions?.[ch] || null
const orderedChannels = computed(() => {
  const channels = [...(props.phaseConfig?.expected_channels || [])]
  return channels.sort((a, b) => (channelPosition(a) || 9999) - (channelPosition(b) || 9999) || a.localeCompare(b))
})

const initForm = async () => {
  channelStatuses.value = {}
  metadataDefinitions.value = []
  metadataValues.value = {}
  originalMetadataInstanceId.value = null

  if (!props.phaseConfig) return

  if (props.phaseConfig.expected_channels) {
    props.phaseConfig.expected_channels.forEach(ch => {
      channelStatuses.value[ch] = 'GOOD'
    })
  }

  if (props.phaseConfig.metadata_instance) {
    isLoading.value = true
    try {
      const res = await api.get(`metadata-instances/${props.phaseConfig.metadata_instance}/`)
      originalMetadataInstanceId.value = res.data.id
      
      const groupRes = await api.get(`metadata/groups/${res.data.group}/`)
      metadataDefinitions.value = groupRes.data.full_definitions || []

      const initialVals = {}
      metadataDefinitions.value.forEach(def => {
        const existingVal = res.data.values.find(v => v.definition === def.id || v.definition_id === def.id)
        initialVals[def.id] = existingVal ? toFormValue(def, existingVal.value) : emptyFormValue(def)
      })
      metadataValues.value = initialVals
      fieldErrors.value = {}
    } catch (e) {
      console.error(e)
    } finally {
      isLoading.value = false
    }
  }
}

watch(() => props.isOpen, (newVal) => {
  if (newVal) initForm()
})

const saveInstance = async () => {
  if (!props.phaseConfig) return
  const errors = {}
  metadataDefinitions.value.forEach(def => {
    const error = validateValue(def, metadataValues.value[def.id], def.is_required !== false, translate)
    if (error) errors[def.id] = error
  })
  fieldErrors.value = errors
  if (Object.keys(errors).length) return
  isSaving.value = true

  try {
    const formattedMetadata = metadataDefinitions.value.map(def => ({
      definition: def.id,
      value: toApiValue(def, metadataValues.value[def.id])
    }))

    const payload = {
      session: props.sessionId,
      device_model: props.phaseConfig.device_model_id || props.phaseConfig.device_from_pool,
      phase_config: props.phaseConfig.id,
      final_channels: channelStatuses.value,
      metadata_overwrite_values: formattedMetadata 
    }

    const res = await api.post('device-instances/', payload)
    emit('saved', res.data)
    emit('close')
  } catch (error) {
    console.error(error)
    if (error.response?.status === 400) showWarning(apiErrorMessage(error), translate('common.error'))
  } finally {
    isSaving.value = false
  }
}
</script>

<style scoped>
.channel-position { font-weight: normal; font-size: var(--fs-xs); color: var(--text-muted); margin-left: 4px; }
.channel-quality-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: 15px;
}
.channel-quality-item {
  background: var(--surface);
  border: 1px solid var(--border);
  padding: 10px;
  border-radius: var(--radius);
  text-align: center;
}
.select-sm {
  padding: 4px 8px;
  font-size: var(--fs-sm);
  height: auto;
}
</style>