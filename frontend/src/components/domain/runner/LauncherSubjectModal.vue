<template>
  <BaseModal :isOpen="isOpen" :title="$t('views.launcher.create_subject')" @close="$emit('close')">
    <form @submit.prevent="save">
      <p class="note note-info" v-html="$t('views.launcher.subject_auto_assign_event', { eventName: safeEventName })"></p>
      <SubjectFields v-model="form" v-model:errors="errors" :showPersonal="auth.can('personal_data', 'edit')" :fixedIdentifier="!!created"
                     :onlyIdentifier="!!known">
        <p v-if="known" class="note note-info" role="status" data-testid="known-subject">
          {{ $t(isMember ? 'views.launcher.subject_is_member' : 'views.launcher.subject_known', { person: nameWithIdentifier(known) }) }}
        </p>
      </SubjectFields>
      <div v-if="!isMember" class="form-group group-choice">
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
import { useFreeIdentifier } from '@/composables/useFreeIdentifier'
import { escapeHtml } from '@/utils/help/markdown'
import { nameWithIdentifier, personWith } from '@/utils/participants/subjects'
import { nextIdentifier } from '@/utils/participants/subjectSeries'

const props = defineProps({
  isOpen: Boolean,
  eventId: { type: [Number, String], default: null },
  eventName: { type: String, default: '' },
  eventGroups: { type: Array, default: () => [] },
  people: { type: Array, default: () => [] },
  members: { type: Array, default: () => [] }
})
const emit = defineEmits(['close', 'saved'])

const { t } = useI18n()
const auth = useAuth()
const crud = useCrud()
const freeIdentifier = useFreeIdentifier()
const errors = crud.fieldErrors
const saving = ref(false)
const created = ref(null)
const groupId = ref(null)
const suggestedIdentifier = () => {
  const identifiers = new Map(props.people.map(person => [person.id, person.identifier]))
  return nextIdentifier([...identifiers.values()], props.members.map(id => identifiers.get(id)))
}
const newSubject = () => ({ identifier: suggestedIdentifier(), firstname: '', lastname: '', birthday: null, gender: null })
const form = ref(newSubject())
crud.clearErrorsOnEdit(form)
const addedMeanwhile = ref([])
const joinedMeanwhile = ref([])
const known = computed(() => (created.value ? null : personWith(form.value.identifier, [...props.people, ...addedMeanwhile.value])))
const isMember = computed(() => [...props.members, ...joinedMeanwhile.value].includes(known.value?.id))
const safeEventName = computed(() => escapeHtml(props.eventName))

watch(() => props.isOpen, async (open) => {
  if (!open) return
  crud.clearErrors()
  created.value = null
  addedMeanwhile.value = []
  joinedMeanwhile.value = []
  form.value = newSubject()
  groupId.value = props.eventGroups.length === 1 ? props.eventGroups[0].id : null
  const suggested = form.value.identifier
  const free = await freeIdentifier(suggested)
  if (form.value.identifier !== suggested) return
  form.value.identifier = free
  await nextTick()
  document.getElementById('subject-identifier')?.select()
})

const readList = (path, params) => api.get(path, { params, silentErrors: true }).then(({ data }) => data, () => [])
const readMembers = async () => {
  const entries = await readList('event-management/subject-assignments/', { event: props.eventId })
  joinedMeanwhile.value = entries.map(entry => entry.subject)
}

const sayWhatIsWrong = async (error) => {
  crud.handleFormError(error)
  if (!errors.value.identifier) return
  await readMembers()
  addedMeanwhile.value = await readList('subjects/')
  if (known.value) errors.value.identifier = ''
  else if (errors.value.identifier === t('errors.duplicate_entry')) errors.value.identifier = t('views.launcher.subject_exists')
}
const createSubject = () => api.post('subjects/', { ...form.value, birthday: form.value.birthday || null })
  .then(({ data }) => (created.value = data), sayWhatIsWrong)

const save = async () => {
  crud.clearErrors()
  if (!props.eventId || !crud.requireText('identifier', form.value.identifier)) return
  saving.value = true
  try {
    if (known.value && !isMember.value) await readMembers()
    const person = known.value || created.value || await createSubject()
    if (!person) return
    if (!isMember.value) {
      await api.post('event-management/subject-assignments/', { event: props.eventId, subject: person.id, group: groupId.value }, { hideToast: true })
    }
    emit('saved', person)
    emit('close')
  } catch (error) { reportApiError(error) } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.group-choice { padding-top: var(--space-4); border-top: 1px dashed var(--border-strong); }
</style>
