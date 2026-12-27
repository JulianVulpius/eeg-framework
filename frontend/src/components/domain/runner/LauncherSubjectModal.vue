<template>
  <BaseModal :isOpen="isOpen" :title="$t('views.launcher.create_subject')" @close="$emit('close')">
    <form @submit.prevent="save">
      <p class="note note-info" v-html="$t('views.launcher.subject_auto_assign_event', { eventName: safeEventName })"></p>
      <SubjectFields v-model="form" v-model:errors="errors" :showPersonal="auth.can('personal_data', 'edit')" :fixedIdentifier="!!created" />
      <div class="form-group group-choice">
        <label>{{ $t('views.launcher.experimental_group_optional') }}</label>
        <BaseSearchSelect v-model="groupId" :options="eventGroups" :placeholder="$t('views.launcher.assign_subject_to_group')"
                          :nullLabel="$t('master_data.none')" />
        <small class="hint-text">{{ $t('views.launcher.no_group_warning_subtext') }}</small>
      </div>
      <BaseInputError :message="errors.non_field_errors" />
      <div class="modal-actions">
        <button type="button" class="btn-secondary" :disabled="saving" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
        <button type="submit" class="btn-primary" :disabled="saving">{{ saving ? $t('common.saving') : $t('actions.save') }}</button>
      </div>
    </form>
  </BaseModal>
</template>

<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import SubjectFields from '@/components/domain/participants/SubjectFields.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useCrud } from '@/composables/useCrud'
import { escapeHtml } from '@/utils/help/markdown'
import { nextIdentifier } from '@/utils/participants/subjectSeries'

const props = defineProps({
  isOpen: Boolean,
  eventId: { type: [Number, String], default: null },
  eventName: { type: String, default: '' },
  eventGroups: { type: Array, default: () => [] },
  identifiers: { type: Array, default: () => [] }
})
const emit = defineEmits(['close', 'saved'])

const { t } = useI18n()
const auth = useAuth()
const crud = useCrud()
const errors = crud.fieldErrors
const saving = ref(false)
const created = ref(null)
const groupId = ref(null)
const newSubject = () => ({ identifier: nextIdentifier(props.identifiers), firstname: '', lastname: '', birthday: null, gender: null })
const form = ref(newSubject())
crud.clearErrorsOnEdit(form)
const safeEventName = computed(() => escapeHtml(props.eventName))

watch(() => props.isOpen, async (open) => {
  if (!open) return
  crud.clearErrors()
  created.value = null
  form.value = newSubject()
  groupId.value = props.eventGroups.length === 1 ? props.eventGroups[0].id : null
  await nextTick()
  document.getElementById('subject-identifier')?.select()
})

const sayWhatIsWrong = (error) => {
  crud.handleFormError(error)
  if (errors.value.identifier === t('errors.duplicate_entry')) errors.value.identifier = t('views.launcher.subject_exists')
}
const createSubject = () => api.post('subjects/', { ...form.value, birthday: form.value.birthday || null })
  .then(({ data }) => { created.value = data }, sayWhatIsWrong)

const save = async () => {
  crud.clearErrors()
  if (!props.eventId || !crud.requireText('identifier', form.value.identifier)) return
  saving.value = true
  try {
    if (!created.value) await createSubject()
    if (!created.value) return
    await api.post('event-management/subject-assignments/', { event: props.eventId, subject: created.value.id, group: groupId.value },
      { hideToast: true })
    emit('saved', created.value)
    emit('close')
  } catch (error) { reportApiError(error) } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.group-choice { padding-top: var(--space-4); border-top: 1px dashed var(--border-strong); }
</style>
