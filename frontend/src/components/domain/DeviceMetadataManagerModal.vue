<template>
  <BaseModal
    :isOpen="isOpen"
    :title="$t('master_data.edit_metadata') + (device ? ' - ' + device.name : '')"
    @close="$emit('close')"
    customClass="large-modal"
  >
    <div v-if="device" class="metadata-tabs-container">
      
      <BaseTabs v-if="deviceTabs.length" v-model="activeTab" :tabs="deviceTabs" :label="$t('master_data.device_tabs_label')" id-prefix="device-metadata" />

      <div class="tab-content" style="padding-top: 20px;" :role="deviceTabs.length ? 'tabpanel' : null" :id="panelIdFor('device-metadata')" :aria-labelledby="deviceTabs.length ? tabIdFor('device-metadata', activeTab) : null">
        
        <div v-if="isLoading" class="loading-state">
          {{ $t('common.loading') }}...
        </div>

        <div v-else-if="!hasAnyGroup" class="empty-state" style="padding: 30px; color: var(--danger-text);">
          {{ $t('master_data.missing_connection') }}
        </div>

        <form v-else @submit.prevent="saveAllMetadata">
          
          <div v-if="currentDefinitions.length === 0" class="empty-state" style="padding: 30px;">
            {{ $t('master_data.missing_definition') }}
          </div>

          <div v-for="def in currentDefinitions" :key="def.id" class="form-group">
            <label :for="`dm-${activeTab}-${def.id}`" :id="`dml-${activeTab}-${def.id}`">{{ def.name }}</label>
            <MetadataValueInput :def="def" v-model="currentValues[def.id]" :input-id="`dm-${activeTab}-${def.id}`" :label-id="`dml-${activeTab}-${def.id}`" />
            <small class="hint-text" v-if="def.description">{{ def.description }}</small>
          </div>

          <div class="modal-actions mt-25">
            <button type="button" class="btn-secondary" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
            <button type="submit" class="btn-primary" :disabled="isSaving || totalDefinitions === 0">
              {{ isSaving ? $t('common.saving') : $t('actions.save') }}
            </button>
          </div>
        </form>

      </div>
    </div>
  </BaseModal>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import MetadataValueInput from '@/components/ui/MetadataValueInput.vue'
import { emptyFormValue, toApiValue, toFormValue } from '@/utils/metadataValues'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseTabs from '@/components/ui/BaseTabs.vue'
import { panelIdFor, tabIdFor } from '@/utils/tabs'

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  device: { type: Object, required: true }
})

const emit = defineEmits(['close'])

const { t } = useI18n()
const activeTab = ref('hardware_specs')
const deviceTabs = computed(() => [
  ...(props.device?.current_hardware_specs_group_id ? [{ key: 'hardware_specs', label: t('master_data.hardware_specs') }] : []),
  ...(props.device?.current_default_settings_group_id ? [{ key: 'default_settings', label: t('master_data.default_settings') }] : [])
])
const isLoading = ref(false)
const isSaving = ref(false)

const tabsState = ref({
  hardware_specs: { definitions: [], values: {} },
  default_settings: { definitions: [], values: {} }
})

const hasAnyGroup = computed(() => props.device.current_hardware_specs_group_id || props.device.current_default_settings_group_id)

const currentDefinitions = computed(() => tabsState.value[activeTab.value].definitions)
const currentValues = computed(() => tabsState.value[activeTab.value].values)
const totalDefinitions = computed(() => tabsState.value.hardware_specs.definitions.length + tabsState.value.default_settings.definitions.length)


const fetchTabData = async (tabKey, groupId, instanceId) => {
  try {
    const groupRes = await api.get(`metadata/groups/${groupId}/`)
    let loadedDefs = groupRes.data.full_definitions || []

    const instanceRes = await api.get(`metadata-instances/${instanceId}/`)
    const currentVals = instanceRes.data.values || []

    const newValues = {}
    loadedDefs.forEach(def => {
      const existingVal = currentVals.find(v => v.definition === def.id || v.definition_id === def.id)
      newValues[def.id] = existingVal ? toFormValue(def, existingVal.value) : emptyFormValue(def)
    })

    tabsState.value[tabKey].definitions = loadedDefs
    tabsState.value[tabKey].values = newValues
  } catch (error) { reportApiError(error) }
}

const loadAllMetadata = async () => {
  if (!hasAnyGroup.value) return

  isLoading.value = true
  
  if (props.device.current_hardware_specs_group_id) {
    activeTab.value = 'hardware_specs'
  } else if (props.device.current_default_settings_group_id) {
    activeTab.value = 'default_settings'
  }

  const promises = []
  if (props.device.current_hardware_specs_group_id && props.device.hardware_specs) {
    promises.push(fetchTabData('hardware_specs', props.device.current_hardware_specs_group_id, props.device.hardware_specs))
  }
  if (props.device.current_default_settings_group_id && props.device.default_settings) {
    promises.push(fetchTabData('default_settings', props.device.current_default_settings_group_id, props.device.default_settings))
  }

  await Promise.all(promises)
  isLoading.value = false
}

const formatValuesForApi = (valuesObj, definitions = []) => {
  return Object.keys(valuesObj).map(defId => {
    const def = definitions.find(d => d.id === parseInt(defId)) || { expected_data_type: 'STRING' }
    return { definition: parseInt(defId), value: toApiValue(def, valuesObj[defId]) }
  })
}

const saveAllMetadata = async () => {
  isSaving.value = true
  
  try {
    const savePromises = []

    if (props.device.hardware_specs && tabsState.value.hardware_specs.definitions.length > 0) {
      savePromises.push(
        api.patch(`metadata-instances/${props.device.hardware_specs}/`, {
          group: props.device.current_hardware_specs_group_id,
          values: formatValuesForApi(tabsState.value.hardware_specs.values, tabsState.value.hardware_specs.definitions)
        })
      )
    }

    if (props.device.default_settings && tabsState.value.default_settings.definitions.length > 0) {
      savePromises.push(
        api.patch(`metadata-instances/${props.device.default_settings}/`, {
          group: props.device.current_default_settings_group_id,
          values: formatValuesForApi(tabsState.value.default_settings.values, tabsState.value.default_settings.definitions)
        })
      )
    }

    await Promise.all(savePromises)
    emit('close')
  } catch (error) { reportApiError(error) } finally {
    isSaving.value = false
  }
}

onMounted(() => {
  loadAllMetadata()
})

watch(() => props.isOpen, (newVal) => {
  if (newVal) loadAllMetadata()
})
</script>

<style scoped>
.metadata-tabs-container { display: flex; flex-direction: column; }
</style>