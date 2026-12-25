<template>
  <BaseModal ref="modal" :isOpen="isOpen" :title="subject ? $t('records.subject.edit') : $t('records.subject.new')"
             :customClass="tab === 'notes' ? 'large-modal' : ''" @close="$emit('close')">
    <div v-if="subject" class="person">
      <strong data-testid="subject-dialog-name">{{ subject.identifier }}</strong>
      <router-link v-if="auth.offers('/sessions/list')" :to="{ path: '/sessions/list', query: { q: subject.identifier } }" class="btn-link"
                   data-testid="subject-sessions" @click="$emit('close')">
        {{ $t('subject_dialog.sessions') }} <AppIcon name="arrowRight" :size="14" />
      </router-link>
    </div>
    <BaseTabs v-if="tabs.length > 1" v-model="tab" :tabs="tabs" :label="$t('subject_dialog.tabs')" idPrefix="subject" class="subject-tabs" />
    <div id="subject-panel">
      <form v-show="tab === 'details'" @submit.prevent="save">
        <fieldset :disabled="!canEdit" class="plain">
          <div class="form-group">
            <label for="subject-identifier">{{ $t('master_data.identifier') }} *</label>
            <input id="subject-identifier" v-model="form.identifier" type="text" class="form-control" :class="{ 'input-invalid': errors.identifier }"
                   autocomplete="off" @input="errors.identifier = ''" />
            <BaseInputError :message="errors.identifier" />
          </div>
          <p v-if="showPersonal && !editPersonal && canEdit" class="view-hint">
            <AppIcon name="lock" /> {{ $t('subject_account.personal_readonly') }}
          </p>
          <div v-if="showPersonal" class="form-row form-columns">
            <div class="form-group flex-1">
              <label for="subject-firstname">{{ $t('master_data.firstname') }}</label>
              <input id="subject-firstname" v-model="form.firstname" type="text" class="form-control" :disabled="!editPersonal"
                     :class="{ 'input-invalid': errors.firstname }" />
              <BaseInputError :message="errors.firstname" />
            </div>
            <div class="form-group flex-1">
              <label for="subject-lastname">{{ $t('master_data.lastname') }}</label>
              <input id="subject-lastname" v-model="form.lastname" type="text" class="form-control" :disabled="!editPersonal"
                     :class="{ 'input-invalid': errors.lastname }" />
              <BaseInputError :message="errors.lastname" />
            </div>
          </div>
          <div class="form-row form-columns">
            <div v-if="showPersonal" class="form-group flex-1">
              <label for="subject-birthday">{{ $t('master_data.birthday') }}</label>
              <DateInput id="subject-birthday" v-model="form.birthday" :max="localDay()" :disabled="!editPersonal || !canEdit"
                         :class="{ 'input-invalid': errors.birthday }" />
              <BaseInputError :message="errors.birthday" />
            </div>
            <div class="form-group flex-1">
              <label for="subject-gender">{{ $t('master_data.gender') }}</label>
              <select id="subject-gender" v-model="form.gender" class="form-control" :class="{ 'input-invalid': errors.gender }">
                <option :value="null">{{ $t('master_data.none') }}</option>
                <option v-for="(key, value) in GENDERS" :key="value" :value="value">{{ $t(key) }}</option>
              </select>
              <BaseInputError :message="errors.gender" />
            </div>
          </div>
        </fieldset>
        <div v-if="canEdit" class="modal-actions">
          <button type="button" class="btn-secondary" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary" :disabled="saving">{{ $t('actions.save') }}</button>
        </div>
      </form>
      <SubjectNotes v-if="subject && tab === 'notes'" :subject="subject" :canEdit="canEdit" :canDelete="canDelete" @saved="modal?.settled()" />
      <SubjectAccountPanel v-if="subject && tab === 'account'" :subject="subject" @changed="onAccount" />
    </div>
  </BaseModal>
</template>

<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseTabs from '@/components/ui/BaseTabs.vue'
import DateInput from '@/components/ui/DateInput.vue'
import SubjectAccountPanel from '@/components/domain/subject/SubjectAccountPanel.vue'
import SubjectNotes from '@/components/domain/subject/SubjectNotes.vue'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useCrud } from '@/composables/useCrud'
import { GENDERS } from '@/utils/subjects'
import { nextIdentifier } from '@/utils/subjectSeries'
import { localDay } from '@/utils/dates'

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  subject: { type: Object, default: null },
  start: { type: String, default: 'details' },
  identifiers: { type: Array, default: () => [] }
})
const emit = defineEmits(['close', 'saved', 'changed'])

const { t } = useI18n()
const auth = useAuth()
const crud = useCrud()
const errors = crud.fieldErrors

const modal = ref(null)
const tab = ref('details')
const saving = ref(false)
const canEdit = computed(() => auth.can('subjects', 'edit'))
const canDelete = computed(() => auth.can('subjects', 'delete'))
const showPersonal = computed(() => auth.can('personal_data', 'view'))
const editPersonal = computed(() => auth.can('personal_data', 'edit'))
const tabs = computed(() => (props.subject ? [
  { key: 'details', label: t('subject_dialog.details') },
  { key: 'notes', label: t('subject_dialog.notes') },
  ...(auth.can('users', 'edit') ? [{ key: 'account', label: t('subject_dialog.account') }] : [])
] : []))

const EMPTY = { identifier: '', firstname: '', lastname: '', birthday: '', gender: null }
const form = ref({ ...EMPTY })

watch(() => props.isOpen, (open) => {
  if (!open) return
  crud.clearErrors()
  tab.value = props.subject ? props.start : 'details'
  form.value = Object.fromEntries(Object.entries(EMPTY).map(([key, empty]) => [key, props.subject?.[key] || empty]))
  if (props.subject) return
  form.value.identifier = nextIdentifier(props.identifiers)
  nextTick(() => document.getElementById('subject-identifier')?.select())
}, { immediate: true })

const onAccount = (subject) => {
  modal.value?.settled()
  emit('changed', subject)
}

const save = async () => {
  crud.clearErrors()
  if (!form.value.identifier.trim()) {
    errors.value.identifier = t('errors.required_field')
    return
  }
  const payload = { ...form.value, birthday: form.value.birthday || null }
  if (!editPersonal.value) ['firstname', 'lastname', 'birthday'].forEach(key => delete payload[key])
  saving.value = true
  try {
    if (props.subject) await api.put(`subjects/${props.subject.id}/`, payload)
    else await api.post('subjects/', payload)
    emit('saved')
    emit('close')
  } catch (error) {
    crud.handleFormError(error, t)
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.person { display: flex; align-items: center; justify-content: space-between; gap: var(--space-3); flex-wrap: wrap; margin-bottom: var(--space-3);
  font-size: var(--fs-lg); }
.person .btn-link { display: inline-flex; align-items: center; gap: 4px; font-size: var(--fs-sm); }
.subject-tabs { margin-bottom: var(--space-4); }
.plain { border: none; margin: 0; padding: 0; min-width: 0; }
</style>
