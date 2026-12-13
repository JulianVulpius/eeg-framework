<template>
  <div class="panel">
    <div class="panel-header">
      <h3>{{ $t('views.events.tab_subjects') }}</h3>
      <div v-if="canEdit" class="header-buttons">
        <button @click="isRandomizerOpen = true" class="btn-secondary">
          <AppIcon name="dice" /> {{ $t('views.events.randomize') }}
        </button>
        <button @click="isQuickAssignOpen = true" class="btn-secondary">
          <AppIcon name="bolt" /> {{ $t('views.events.quick_assign') }}
        </button>
        <button @click="openSubjectModal()" class="btn-primary">
          <AppIcon name="plus" /> {{ $t('views.events.assign_subject') }}
        </button>
      </div>
    </div>
    <table class="data-table">
      <thead>
        <tr>
          <th><ColumnHeaderFilter :title="$t('views.events.subject_identifier')" v-model="filters.id" :placeholder="$t('common.search')" /></th>
          <th><ColumnHeaderFilter :title="$t('master_data.firstname')" v-model="filters.firstname" :placeholder="$t('common.search')" /></th>
          <th><ColumnHeaderFilter :title="$t('master_data.lastname')" v-model="filters.lastname" :placeholder="$t('common.search')" /></th>
          <th><ColumnHeaderFilter :title="$t('views.events.target_group')" v-model="filters.group" :placeholder="$t('common.search')" /></th>
          <th class="actions-column">{{ $t('actions.actions') }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="sub in filteredSubjects" :key="sub.subject">
          <td><strong>{{ subjectField(sub.subject, 'identifier') }}</strong></td>
          <td>{{ subjectField(sub.subject, 'firstname') || '-' }}</td>
          <td>{{ subjectField(sub.subject, 'lastname') || '-' }}</td>
          <td>
            <span v-if="sub.groups.length === 0" class="no-group">
              <AppIcon name="alert" tone="warn" /> {{ $t('views.events.no_group') }}
            </span>
            <span v-else>{{ groupNames(sub.groups) }}</span>
          </td>
          <td class="actions-cell"><TableActionButtons v-if="canEdit" area="studies.subjects" :scope="{ event: eventId }" :showDelete="canDelete" @edit="openSubjectModal(sub)" @delete="removeSubject(sub)" /></td>
        </tr>
        <tr v-if="!filteredSubjects.length"><td colspan="5" class="text-center">{{ $t('common.no_data') }}</td></tr>
      </tbody>
    </table>

    <BaseModal :isOpen="isSubjectModalOpen" :title="isEditing ? $t('actions.edit') : $t('views.events.assign_subject')" @close="isSubjectModalOpen = false">
      <div class="form-group">
        <label>{{ $t('views.events.subject') }} *</label>
        <SubjectSearchSelect
          v-model="form.subject"
          :subjects="subjects"
          :assignedIds="assignedSubjectIds"
          :placeholder="$t('views.events.search_subject')"
          :disabled="isEditing"
        />
      </div>
      <div class="form-group">
        <label>{{ $t('views.events.target_group') }} ({{ $t('views.events.multiple') }})</label>
        <SearchableCheckboxGroup
          v-model="form.groups"
          :options="eventGroups"
          :searchPlaceholder="$t('views.events.search_groups')"
        />
      </div>
      <div class="modal-actions">
        <button @click="isSubjectModalOpen = false" class="btn-secondary">{{ $t('actions.cancel') }}</button>
        <button @click="saveSubjectAssignments" class="btn-primary" :disabled="!form.subject">{{ $t('actions.save') }}</button>
      </div>
    </BaseModal>

    <EventGroupQuickAssignModal
      :isOpen="isQuickAssignOpen"
      :eventId="eventId"
      :eventGroups="eventGroups"
      :subjects="subjects"
      :assignments="assignments"
      @close="isQuickAssignOpen = false"
      @saved="loadSubjects"
    />

    <EventGroupRandomizerModal
      :isOpen="isRandomizerOpen"
      :eventId="eventId"
      :eventGroups="eventGroups"
      :subjects="subjects"
      :assignments="assignments"
      @close="isRandomizerOpen = false"
      @saved="loadSubjects"
    />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import api from '@/services/api'
import { useGlobalModal } from '@/composables/useGlobalModal'
import BaseModal from '@/components/ui/BaseModal.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import ColumnHeaderFilter from '@/components/table/ColumnHeaderFilter.vue'
import SubjectSearchSelect from '@/components/domain/subject/SubjectSearchSelect.vue'
import SearchableCheckboxGroup from '@/components/ui/SearchableCheckboxGroup.vue'
import EventGroupQuickAssignModal from '@/components/domain/event/EventGroupQuickAssignModal.vue'
import EventGroupRandomizerModal from '@/components/domain/event/EventGroupRandomizerModal.vue'
import { sessionWarningLines } from '@/utils/assignments'

const props = defineProps({
  eventId: { type: [String, Number], required: true },
  eventGroups: { type: Array, default: () => [] },
  canEdit: { type: Boolean, default: false },
  canDelete: { type: Boolean, default: false }
})

const { t } = useI18n()
const { requireConfirmation } = useGlobalModal()

const subjects = ref([])
const assignments = ref([])
const filters = ref({ id: '', firstname: '', lastname: '', group: '' })

const isSubjectModalOpen = ref(false)
const isQuickAssignOpen = ref(false)
const isRandomizerOpen = ref(false)
const isEditing = ref(false)
const form = reactive({ subject: null, groups: [] })

const subjectField = (id, key) => subjects.value.find(s => s.id === id)?.[key] ?? (key === 'identifier' ? id : null)
const groupNames = (ids) => ids.map(id => props.eventGroups.find(g => g.id === id)?.name ?? id).join(', ')

const assignedSubjectIds = computed(() => [...new Set(assignments.value.map(a => a.subject))])

const groupedAssignments = computed(() => {
  const map = new Map()
  assignments.value.forEach(a => {
    if (!map.has(a.subject)) map.set(a.subject, { subject: a.subject, groups: [], assignmentIds: [] })
    const entry = map.get(a.subject)
    if (a.group && !entry.groups.includes(a.group)) entry.groups.push(a.group)
    entry.assignmentIds.push(a.id)
  })
  return Array.from(map.values())
})

const filteredSubjects = computed(() => {
  const f = filters.value
  const contains = (value, query) => !query || String(value || '').toLowerCase().includes(query.toLowerCase())
  return groupedAssignments.value.filter(sub =>
    contains(subjectField(sub.subject, 'identifier'), f.id) &&
    contains(subjectField(sub.subject, 'firstname'), f.firstname) &&
    contains(subjectField(sub.subject, 'lastname'), f.lastname) &&
    contains(sub.groups.length ? groupNames(sub.groups) : t('views.events.no_group'), f.group)
  )
})

const loadSubjects = async () => {
  try {
    const [subRes, assignmentRes] = await Promise.all([
      api.get('subjects/'), api.get(`event-management/subject-assignments/?event=${props.eventId}`)
    ])
    subjects.value = subRes.data
    assignments.value = assignmentRes.data
  } catch (error) {
    console.error(error)
  }
}

const openSubjectModal = (sub = null) => {
  isEditing.value = !!sub
  form.subject = sub ? sub.subject : null
  form.groups = sub ? [...sub.groups] : []
  isSubjectModalOpen.value = true
}

const subjectLabel = (id) => subjectField(id, 'identifier')
const groupLabel = (id) => props.eventGroups.find(g => g.id === id)?.name ?? id

const confirmIfSessions = (removedRows, action, messageKey) => {
  const details = sessionWarningLines(removedRows, subjectLabel, groupLabel)
  if (!details.length) return action()
  requireConfirmation(action, {
    title: t('views.events.sessions_warning_title'),
    message: t(messageKey),
    details,
    hint: t('views.events.sessions_warning_hint'),
    confirmLabel: t('views.events.sessions_warning_confirm')
  })
}

const saveSubjectAssignments = () => {
  const existing = assignments.value.filter(a => a.subject === form.subject)
  const keep = form.groups
  const toDelete = existing.filter(a => (a.group === null ? keep.length > 0 : !keep.includes(a.group)))
  const toAdd = keep.filter(g => !existing.some(a => a.group === g))
  const needsPoolRow = keep.length === 0 && !existing.some(a => a.group === null)

  const apply = async () => {
    try {
      for (const row of toDelete) {
        await api.delete(`event-management/subject-assignments/${row.id}/`, { hideToast: true })
      }
      for (const group of toAdd) {
        await api.post('event-management/subject-assignments/', { event: props.eventId, subject: form.subject, group })
      }
      if (needsPoolRow) {
        await api.post('event-management/subject-assignments/', { event: props.eventId, subject: form.subject, group: null })
      }
      isSubjectModalOpen.value = false
    } catch (error) {
      console.error(error)
    } finally {
      loadSubjects()
    }
  }
  confirmIfSessions(toDelete, apply, 'views.events.sessions_warning_change')
}

const removeSubject = (sub) => {
  const rows = assignments.value.filter(a => a.subject === sub.subject)
  const remove = async () => {
    try {
      await Promise.all(sub.assignmentIds.map(id => api.delete(`event-management/subject-assignments/${id}/`)))
    } catch (error) {
      console.error(error)
    } finally {
      loadSubjects()
    }
  }
  if (sessionWarningLines(rows, subjectLabel, groupLabel).length) {
    confirmIfSessions(rows, remove, 'views.events.sessions_warning_remove')
  } else {
    requireConfirmation(remove)
  }
}

onMounted(loadSubjects)
</script>

<style scoped>
.header-buttons { display: flex; gap: 10px; }
.no-group { color: var(--danger-text); font-weight: bold; background: var(--danger-subtle); padding: 4px 8px; border-radius: var(--radius-sm); }
</style>
