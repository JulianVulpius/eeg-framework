<template>
  <BaseModal :isOpen="isOpen" :title="configName ? `${title}: ${configName}` : title" @close="$emit('close')">
    <div v-if="loading" class="loading-state">{{ $t('common.loading') }}</div>
    <div v-else-if="!form" class="empty-state">{{ $t('views.events.no_settings') }}</div>
    <form v-else @submit.prevent="save">
      <fieldset :disabled="!canEdit" class="plain">
        <AnswerFields v-model="form.values" :definitions="form.definitions" idPrefix="phase-setting" />
      </fieldset>
      <div v-if="canEdit" class="modal-actions mt-25">
        <button type="button" class="btn-secondary" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
        <button type="submit" class="btn-primary" :disabled="saving">{{ saving ? $t('common.saving') : $t('actions.save') }}</button>
      </div>
    </form>
  </BaseModal>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AnswerFields from '@/components/domain/forms/AnswerFields.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import { reportApiError } from '@/services/api'
import { loadAnsweredForm, saveAnsweredForm } from '@/services/formAnswers'

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  instanceId: { type: Number, default: null },
  configName: { type: String, default: '' },
  canEdit: { type: Boolean, default: true }
})
const emit = defineEmits(['close'])

const { t } = useI18n()
const title = computed(() => t(props.canEdit ? 'views.events.edit_settings' : 'views.report.device_settings'))

const loading = ref(false)
const saving = ref(false)
const form = ref(null)

const load = async () => {
  form.value = null
  if (!props.instanceId) return
  loading.value = true
  try {
    form.value = await loadAnsweredForm(props.instanceId)
  } catch (error) { reportApiError(error) } finally {
    loading.value = false
  }
}
watch(() => props.isOpen, (open) => { if (open) load() })

const save = async () => {
  saving.value = true
  try {
    await saveAnsweredForm(form.value)
    emit('close')
  } catch (error) { reportApiError(error) } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.plain { border: none; margin: 0; padding: 0; min-width: 0; }
</style>
