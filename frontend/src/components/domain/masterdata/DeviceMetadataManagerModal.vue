<template>
  <BaseModal :isOpen="isOpen" :title="`${$t(canEdit ? 'master_data.edit_metadata' : 'metadata_tool.action')}: ${device.name}`" customClass="large-modal" @close="$emit('close')">
    <BaseTabs v-if="tabs.length" v-model="tab" :tabs="tabs" :label="$t('master_data.device_tabs_label')" id-prefix="device-metadata" />

    <div :id="panelIdFor('device-metadata')" class="panel" :role="tabs.length ? 'tabpanel' : null"
         :aria-labelledby="tabs.length ? tabIdFor('device-metadata', tab) : null">
      <div v-if="loading" class="loading-state">{{ $t('common.loading') }}</div>
      <div v-else-if="!tabs.length" class="empty-state missing">{{ $t('master_data.missing_connection') }}</div>
      <form v-else @submit.prevent="save">
        <div v-if="!form?.definitions.length" class="empty-state">{{ $t('master_data.missing_definition') }}</div>
        <fieldset v-else :disabled="!canEdit" class="plain">
          <AnswerFields v-model="form.values" :definitions="form.definitions" :idPrefix="`device-${tab}`" />
        </fieldset>
        <div v-if="canEdit" class="modal-actions mt-25">
          <button type="button" class="btn-secondary" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary" :disabled="saving || !filledForms.length">
            {{ saving ? $t('common.saving') : $t('actions.save') }}
          </button>
        </div>
      </form>
    </div>
  </BaseModal>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AnswerFields from '@/components/domain/forms/AnswerFields.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseTabs from '@/components/ui/BaseTabs.vue'
import { reportApiError } from '@/services/api'
import { loadAnsweredForm, saveAnsweredForm } from '@/services/formAnswers'
import { panelIdFor, tabIdFor } from '@/utils/ui/tabs'

const KINDS = ['hardware_specs', 'default_settings']

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  device: { type: Object, required: true },
  canEdit: { type: Boolean, default: true }
})
const emit = defineEmits(['close'])

const { t } = useI18n()
const tab = ref(KINDS[0])
const loading = ref(false)
const saving = ref(false)
const forms = ref({})

const tabs = computed(() => KINDS.filter(kind => props.device[`current_${kind}_group_id`]).map(kind => ({ key: kind, label: t(`master_data.${kind}`) })))
const form = computed(() => forms.value[tab.value])
const filledForms = computed(() => Object.values(forms.value).filter(entry => entry.definitions.length))

const loadForm = async (kind) => {
  if (!props.device[kind]) return
  try {
    forms.value[kind] = await loadAnsweredForm(props.device[kind])
  } catch (error) { reportApiError(error) }
}

const load = async () => {
  if (!tabs.value.length) return
  tab.value = tabs.value[0].key
  loading.value = true
  await Promise.all(tabs.value.map(entry => loadForm(entry.key)))
  loading.value = false
}
watch(() => props.isOpen, (open) => { if (open) load() }, { immediate: true })

const save = async () => {
  saving.value = true
  try {
    await Promise.all(filledForms.value.map(saveAnsweredForm))
    emit('close')
  } catch (error) { reportApiError(error) } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.panel { padding-top: var(--space-5); }
.missing { color: var(--danger-text); }
.plain { border: none; margin: 0; padding: 0; min-width: 0; }
</style>
