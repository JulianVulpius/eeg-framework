<template>
  <BaseModal :isOpen="isOpen" :title="$t('views.launcher.create_subject')" @close="$emit('close')">
    <form @submit.prevent="saveSubjectAndAssign">
      
      <div class="mb-3 p-2"
           style="background: var(--accent-subtle); border-left: 3px solid var(--accent); font-size: var(--fs-base); color: var(--accent-text);"
           v-html="$t('views.launcher.subject_auto_assign_event', { eventName: safeEventName })">
      </div>

      <div class="form-group">
        <label>{{ $t('master_data.identifier') }} *</label>
        <input ref="identifierInput" v-model="subjectForm.identifier" type="text" class="form-control" :class="{ 'input-invalid': errors.identifier }"
               required :disabled="!!created" :placeholder="$t('master_data.identifier_placeholder')" @input="errors.identifier = ''" />
        <BaseInputError :message="errors.identifier" />
      </div>
      
      <div v-if="canEditPersonal" class="form-row form-columns">
        <div class="form-group flex-1">
          <label>{{ $t('master_data.firstname') }}</label>
          <input type="text" v-model="subjectForm.firstname" class="form-control" />
        </div>
        <div class="form-group flex-1">
          <label>{{ $t('master_data.lastname') }}</label>
          <input type="text" v-model="subjectForm.lastname" class="form-control" />
        </div>
      </div>
      
      <div class="form-row form-columns">
        <div v-if="canEditPersonal" class="form-group flex-1">
          <label>{{ $t('master_data.birthday') }}</label>
          <DateInput v-model="subjectForm.birthday" :max="localDay()" />
          <BaseInputError :message="errors.birthday" />
        </div>
        <div class="form-group flex-1">
          <label>{{ $t('master_data.gender') }}</label>
          <select v-model="subjectForm.gender" class="form-control">
            <option :value="null">{{ $t('master_data.none') }}</option>
            <option value="M">{{ $t('master_data.gender_male') }}</option>
            <option value="F">{{ $t('master_data.gender_female') }}</option>
            <option value="O">{{ $t('master_data.gender_other') }}</option>
          </select>
        </div>
      </div>

      <div class="form-group" style="margin-top: 15px; border-top: 1px dashed var(--border-strong); padding-top: 15px;">
        <label>{{ $t('views.launcher.experimental_group_optional') }}</label>
        <BaseSearchSelect 
          v-model="selectedGroupId" 
          :options="eventGroups" 
          :placeholder="$t('views.launcher.assign_subject_to_group')" 
          :nullLabel="$t('master_data.none')"
        />
        <small class="text-muted" style="display:block; margin-top:4px;">{{ $t('views.launcher.no_group_warning_subtext') }}</small>
      </div>

      <BaseInputError :message="errors.non_field_errors" />
      <div class="modal-actions mt-4" style="display: flex; justify-content: flex-end; gap: 10px;">
        <button type="button" class="btn-secondary" @click="$emit('close')" :disabled="isSaving">{{ $t('actions.cancel') }}</button>
        <button type="submit" class="btn-primary" :disabled="isSaving">
          {{ isSaving ? $t('common.saving') : $t('actions.save') }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>

<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import DateInput from '@/components/ui/DateInput.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import { useAuth } from '@/composables/useAuth'
import { useCrud } from '@/composables/useCrud'
import { localDay } from '@/utils/dates'
import { escapeHtml } from '@/utils/markdown'
import { nextIdentifier } from '@/utils/subjectSeries'

const props = defineProps({
  isOpen: Boolean,
  eventId: [Number, String],
  eventName: String,
  eventGroups: Array,
  identifiers: { type: Array, default: () => [] }
})

const emit = defineEmits(['close', 'saved'])
const { t } = useI18n()
const auth = useAuth()
const crud = useCrud()
const errors = crud.fieldErrors
const canEditPersonal = computed(() => auth.can('personal_data', 'edit'))
const safeEventName = computed(() => escapeHtml(props.eventName ?? ''))

const isSaving = ref(false)
const created = ref(null)
const identifierInput = ref(null)
const selectedGroupId = ref(null)
const emptySubject = () => ({ identifier: nextIdentifier(props.identifiers), firstname: '', lastname: '', birthday: null, gender: null })
const subjectForm = ref(emptySubject())

watch(() => props.isOpen, async (open) => {
  if (!open) return
  crud.clearErrors()
  created.value = null
  subjectForm.value = emptySubject()
  selectedGroupId.value = props.eventGroups?.length === 1 ? props.eventGroups[0].id : null
  await nextTick()
  identifierInput.value?.select()
})

const createSubject = async () => {
  try {
    created.value = (await api.post('subjects/', { ...subjectForm.value, birthday: subjectForm.value.birthday || null })).data
  } catch (error) { crud.handleFormError(error, t) }
}

const saveSubjectAndAssign = async () => {
  if (!props.eventId) return
  crud.clearErrors()
  isSaving.value = true
  try {
    if (!created.value) await createSubject()
    if (!created.value) return
    await api.post('event-management/subject-assignments/', { event: props.eventId, subject: created.value.id, group: selectedGroupId.value || null })
    emit('saved', created.value)
    emit('close')
  } catch (error) { reportApiError(error) } finally {
    isSaving.value = false
  }
}
</script>
