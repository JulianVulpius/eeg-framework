<template>
  <BaseModal
    :isOpen="isOpen"
    :title="$t('views.events.edit_settings') + (configName ? ' - ' + configName : '')"
    @close="$emit('close')"
  >
    <div v-if="isLoading" class="loading-state">
      {{ $t('common.loading') }}...
    </div>

    <div v-else-if="!instanceData" class="empty-state">
      {{ $t('views.events.no_settings') }}
    </div>

    <form v-else @submit.prevent="saveMetadata">
      <div v-for="def in definitions" :key="def.id" class="form-group">
        <label :for="`pc-${def.id}`" :id="`pcl-${def.id}`">{{ def.name }}</label>
        <MetadataValueInput :def="def" v-model="editValues[def.id]" :input-id="`pc-${def.id}`" :label-id="`pcl-${def.id}`" />
      </div>

      <div class="modal-actions mt-25">
        <button type="button" class="btn-secondary" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
        <button type="submit" class="btn-primary" :disabled="isSaving">
          {{ isSaving ? $t('common.saving') : $t('actions.save') }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>

<script setup>
import { ref, watch } from 'vue'
import api, { reportApiError } from '@/services/api'
import MetadataValueInput from '@/components/ui/MetadataValueInput.vue'
import { emptyFormValue, toApiValue, toFormValue } from '@/utils/metadataValues'
import BaseModal from '@/components/ui/BaseModal.vue'

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  instanceId: { type: Number, default: null },
  configName: { type: String, default: '' }
})

const emit = defineEmits(['close', 'saved'])

const isLoading = ref(false)
const isSaving = ref(false)
const instanceData = ref(null)
const definitions = ref([])
const editValues = ref({})

const loadInstance = async () => {
  if (!props.instanceId) {
    instanceData.value = null
    return
  }

  isLoading.value = true
  try {
    const res = await api.get(`metadata-instances/${props.instanceId}/`)
    instanceData.value = res.data

    const groupRes = await api.get(`metadata/groups/${res.data.group}/`)
    definitions.value = groupRes.data.full_definitions || []

    const newValues = {}
    definitions.value.forEach(def => {
      const existingVal = res.data.values.find(v => v.definition === def.id || v.definition_id === def.id)
      newValues[def.id] = existingVal ? toFormValue(def, existingVal.value) : emptyFormValue(def)
    })
    editValues.value = newValues

  } catch (error) { reportApiError(error) } finally {
    isLoading.value = false
  }
}

const saveMetadata = async () => {
  if (!instanceData.value) return
  isSaving.value = true

  const formattedValues = definitions.value.map(def => ({
    definition: def.id,
    value: toApiValue(def, editValues.value[def.id])
  }))

  try {
    await api.put(`metadata-instances/${props.instanceId}/`, {
      group: instanceData.value.group,
      values: formattedValues
    })
    emit('saved')
    emit('close')
  } catch (error) { reportApiError(error) } finally {
    isSaving.value = false
  }
}

watch(() => props.isOpen, (newVal) => {
  if (newVal) loadInstance()
})
</script>
