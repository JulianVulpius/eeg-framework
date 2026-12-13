<template>
  <BaseModal :isOpen="isOpen" :title="$t('views.events.randomize_assignment')" @close="closeModal" width="800px">
    
    <div style="display: flex; gap: 20px; align-items: flex-start; margin-bottom: 20px;">
      <div class="flex-1">
        <label>{{ $t('views.events.select_groups_to_randomize') }}</label>
        <SearchableCheckboxGroup v-model="selectedGroups" :options="eventGroups" />
        <div v-if="selectedGroups.length < 2" style="font-size: var(--fs-sm); color: var(--danger-text); margin-top: 5px;">
          {{ $t('views.events.need_at_least_two_groups') }}
        </div>
      </div>
    </div>

    <div>
      <label>{{ $t('views.events.subjects_to_randomize') }}</label>
      <BaseTransferList
        v-model="selectedSubjects"
        :options="mappedEventSubjects"
        :leftTitle="$t('views.events.available_subjects')"
        :rightTitle="$t('views.events.selected_subjects')"
        :enableOrdering="false"
      />
    </div>

    <div class="modal-actions">
      <button @click="closeModal" class="btn-secondary">{{ $t('actions.cancel') }}</button>
      <button @click="executeRandomizer" class="btn-primary" :disabled="selectedGroups.length < 2 || selectedSubjects.length === 0">
        <AppIcon name="dice" /> {{ $t('views.events.randomize_btn') }}
      </button>
    </div>
  </BaseModal>
</template>

<script setup>
import { ref, computed } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseTransferList from '@/components/ui/BaseTransferList.vue'
import SearchableCheckboxGroup from '@/components/ui/SearchableCheckboxGroup.vue'
import api, { reportApiError } from '@/services/api'
import { allocateToGroups } from '@/utils/random'
import { sessionWarningLines } from '@/utils/assignments'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useI18n } from 'vue-i18n'

const props = defineProps({
  isOpen: Boolean,
  eventId: [String, Number],
  eventGroups: Array,
  subjects: Array,
  assignments: Array
})
const emit = defineEmits(['close', 'saved'])

const { t } = useI18n()
const { requireConfirmation } = useGlobalModal()

const subjectLabel = (id) => {
  const s = (props.subjects || []).find(sub => sub.id === id)
  return s ? (s.identifier || s.subject_id || id) : id
}
const groupLabel = (id) => (props.eventGroups || []).find(g => g.id === id)?.name ?? id

const selectedGroups = ref([])
const selectedSubjects = ref([])

const mappedEventSubjects = computed(() => {
  const uniqueSubjectIds = [...new Set(props.assignments.map(a => a.subject))]
  return uniqueSubjectIds.map(id => {
    const s = props.subjects.find(sub => sub.id === id)
    if (!s) return { id, name: t('common.unknown') }
    return {
      id: s.id,
      name: `${s.identifier || s.subject_id} ${s.firstname ? '('+s.firstname+' '+s.lastname+')' : ''}`.trim()
    }
  })
})

const closeModal = () => {
  selectedGroups.value = []
  selectedSubjects.value = []
  emit('close')
}

const executeRandomizer = () => {
  const assignmentsToDelete = props.assignments.filter(a =>
    selectedSubjects.value.includes(a.subject) && selectedGroups.value.includes(a.group)
  )
  const allocation = allocateToGroups(selectedSubjects.value, selectedGroups.value)
  const staysInGroup = (row) => allocation.some(({ subject, group }) => subject === row.subject && group === row.group)
  const lostRows = assignmentsToDelete.filter(row => !staysInGroup(row))

  const apply = async () => {
    try {
      await Promise.all(assignmentsToDelete.map(a => api.delete(`event-management/subject-assignments/${a.id}/`)))
      await Promise.all(allocation.map(({ subject, group }) =>
        api.post(`event-management/subject-assignments/`, { event: props.eventId, subject, group })
      ))
      emit('saved')
      closeModal()
    } catch (error) { reportApiError(error) }
  }

  const details = sessionWarningLines(lostRows, subjectLabel, groupLabel)
  if (!details.length) return apply()
  requireConfirmation(apply, {
    title: t('views.events.sessions_warning_title'),
    message: t('views.events.sessions_warning_randomize'),
    details,
    hint: t('views.events.sessions_warning_hint'),
    confirmLabel: t('views.events.sessions_warning_confirm')
  })
}
</script>
