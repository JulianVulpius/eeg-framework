<template>
  <BaseModal :isOpen="isOpen" :title="$t('views.launcher.create_subject')" @close="$emit('close')">
    <form @submit.prevent="saveSubjectAndAssign">
      
      <div class="mb-3 p-2" style="background: var(--accent-subtle); border-left: 3px solid var(--accent); font-size: var(--fs-base); color: var(--accent-text);" v-html="$t('views.launcher.subject_auto_assign_event', { eventName: safeEventName })">
      </div>

      <div class="form-group">
        <label>{{ $t('master_data.identifier') }} *</label>
        <input type="text" v-model="subjectForm.identifier" class="form-control" required :placeholder="$t('master_data.identifier_placeholder')" />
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
          <DateInput v-model="subjectForm.birthday" />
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
import { ref, watch, computed } from 'vue'
import api from '@/services/api'
import BaseModal from '@/components/ui/BaseModal.vue'
import DateInput from '@/components/ui/DateInput.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import { useAuth } from '@/composables/useAuth'

const props = defineProps({
  isOpen: Boolean,
  eventId: [Number, String],
  eventName: String,
  eventGroups: Array
})

const emit = defineEmits(['close', 'saved'])
const auth = useAuth()
const canEditPersonal = computed(() => auth.can('personal_data', 'edit'))

const safeEventName = computed(() => String(props.eventName ?? '')
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'))

const isSaving = ref(false)
const selectedGroupId = ref(null)
const subjectForm = ref({ identifier: '', firstname: '', lastname: '', birthday: null, gender: null })

watch(() => props.isOpen, (newVal) => {
  if (newVal) {
    subjectForm.value = { identifier: '', firstname: '', lastname: '', birthday: null, gender: null }
    selectedGroupId.value = props.eventGroups?.length === 1 ? props.eventGroups[0].id : null
  }
})

const saveSubjectAndAssign = async () => {
  if (!props.eventId) return
  isSaving.value = true

  try {
    const payload = { ...subjectForm.value, birthday: subjectForm.value.birthday || null }
    if (!payload.date_of_birth) payload.date_of_birth = null
    const subRes = await api.post('subjects/', payload)
    const newSubject = subRes.data

    await api.post('event-management/subject-assignments/', {
      event: props.eventId,
      subject: newSubject.id,
      group: selectedGroupId.value || null
    })

    emit('saved', newSubject)
    emit('close')
  } catch (error) {
    console.error(error)
  } finally {
    isSaving.value = false
  }
}
</script>