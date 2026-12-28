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
          <SubjectFields v-model="form" v-model:errors="errors" :showPersonal="showPersonal" :canEdit="canEdit">
            <p v-if="canEdit && showPersonal && !editPersonal" class="view-hint">
              <AppIcon name="lock" /> {{ $t('subject_account.personal_readonly') }}
            </p>
          </SubjectFields>
        </fieldset>
        <div v-if="canEdit" class="modal-actions">
          <button type="button" class="btn-secondary" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary" :disabled="crud.sending.value">{{ $t('actions.save') }}</button>
        </div>
      </form>
      <SubjectNotes v-if="subject && notesSeen" v-show="tab === 'notes'" ref="notes" :subject="subject" :canEdit="canEdit" :canDelete="canDelete"
                    @saved="settle" />
      <SubjectAccountPanel v-if="subject && tab === 'account'" :subject="subject" @changed="onAccount" />
    </div>
  </BaseModal>
</template>

<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseTabs from '@/components/ui/BaseTabs.vue'
import SubjectAccountPanel from '@/components/domain/participants/SubjectAccountPanel.vue'
import SubjectFields from '@/components/domain/participants/SubjectFields.vue'
import SubjectNotes from '@/components/domain/participants/SubjectNotes.vue'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useCrud } from '@/composables/useCrud'
import { useFreeIdentifier } from '@/composables/useFreeIdentifier'
import { nextIdentifier } from '@/utils/participants/subjectSeries'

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
const freeIdentifier = useFreeIdentifier()
const errors = crud.fieldErrors

const modal = ref(null)
const tab = ref('details')
const notes = ref(null)
const notesSeen = ref(false)
watch(tab, (now) => { if (now === 'notes') notesSeen.value = true })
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
let stored = { ...EMPTY }
crud.clearErrorsOnEdit(form)
let suggested = ''
const suggestIdentifier = async (mark = true) => {
  suggested = nextIdentifier(props.identifiers)
  form.value.identifier = suggested
  const free = await freeIdentifier(suggested)
  if (form.value.identifier !== suggested) return
  suggested = free
  form.value.identifier = suggested
  if (mark) nextTick(() => document.getElementById('subject-identifier')?.select())
}

watch(() => props.isOpen, (open) => {
  if (!open) return
  crud.clearErrors()
  tab.value = props.subject ? props.start : 'details'
  notesSeen.value = tab.value === 'notes'
  form.value = Object.fromEntries(Object.entries(EMPTY).map(([key, empty]) => [key, props.subject?.[key] || empty]))
  stored = { ...form.value }
  if (!props.subject) suggestIdentifier()
}, { immediate: true })
watch(() => props.identifiers.length, () => {
  if (props.isOpen && !props.subject && form.value.identifier === suggested) suggestIdentifier(document.activeElement?.id === 'subject-identifier')
})

const settle = () => {
  const isUnchanged = Object.keys(EMPTY).every(key => (form.value[key] || null) === (stored[key] || null))
  modal.value?.settled(isUnchanged && !notes.value?.hasDraft())
}
const onAccount = (subject) => {
  settle()
  emit('changed', subject)
}

const save = async () => {
  crud.clearErrors()
  if (!crud.requireText('identifier', form.value.identifier)) return
  const payload = { ...form.value, birthday: form.value.birthday || null }
  if (!editPersonal.value) ['firstname', 'lastname', 'birthday'].forEach(key => delete payload[key])
  const changed = Object.fromEntries(Object.entries(payload).filter(([key, value]) => (value || null) !== (props.subject?.[key] || null)))
  await crud.send(() => (props.subject ? api.patch(`subjects/${props.subject.id}/`, changed) : api.post('subjects/', payload)), () => {
    emit('saved')
    if (notes.value?.hasDraft()) {
      stored = { ...form.value }
      tab.value = 'notes'
    } else emit('close')
  })
}
</script>

<style scoped>
.person { display: flex; align-items: center; justify-content: space-between; gap: var(--space-3); flex-wrap: wrap; margin-bottom: var(--space-3);
  font-size: var(--fs-lg); }
.person .btn-link { display: inline-flex; align-items: center; gap: 4px; font-size: var(--fs-sm); }
.subject-tabs { margin-bottom: var(--space-4); }
.plain { border: none; margin: 0; padding: 0; min-width: 0; }
</style>
