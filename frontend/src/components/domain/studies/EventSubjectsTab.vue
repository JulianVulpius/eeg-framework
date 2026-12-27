<template>
  <div data-testid="study-subjects">
    <div v-if="canAdd" class="subjects-head">
      <button v-if="canEdit && !enrolmentOpen" type="button" class="btn-secondary" data-testid="enrolment-open" @click="enrolmentOpen = true">
        <AppIcon name="phone" /> {{ $t('enrolment.team_title') }}
      </button>
      <button v-if="canEdit && eventGroups.length > 1 && people.length" type="button" class="btn-secondary" data-testid="subjects-random"
              @click="isRandomizerOpen = true">
        <AppIcon name="dice" /> {{ $t('views.events.randomize') }}
      </button>
      <button type="button" class="btn-primary" :disabled="!loaded" data-testid="subjects-add" @click="adding = true">
        <AppIcon name="plus" /> {{ $t('add_subjects.title') }}
      </button>
    </div>
    <EnrolmentCard v-if="canEdit" v-model:open="enrolmentOpen" :eventId="eventId" :eventGroups="eventGroups" @accepted="loadSubjects" />

    <ListBar :list="list" />
    <div v-if="picked.length" class="picked" role="region" :aria-label="$t('study_subjects.picked', picked.length)"
         data-testid="subjects-picked">
      <strong>{{ $t('study_subjects.picked', picked.length) }}</strong>
      <select class="form-control" :aria-label="$t('study_subjects.set_group')" data-testid="picked-group" @change="moveAll">
        <option value="">{{ $t('study_subjects.set_group') }}</option>
        <option v-for="group in eventGroups" :key="group.id" :value="group.id">{{ group.name }}</option>
      </select>
      <button v-if="canDelete" type="button" class="btn-secondary btn-sm" @click="removeSubjects(picked)">{{ $t('study.take_out') }}</button>
      <button type="button" class="btn-link" @click="picked = []">{{ $t('study_subjects.unpick') }}</button>
    </div>
    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="canEdit" class="check">
              <input type="checkbox" :checked="allPicked" :aria-label="$t('study_subjects.pick_all')" @change="pickAll($event.target.checked)" />
            </th>
            <SortHeader class="col-20" :list="list" column="identifier" :title="$t('views.events.subject_identifier')" />
            <SortHeader v-if="list.has('name')" class="col-20" :list="list" column="name" :title="$t('common.name')" />
            <SortHeader class="col-25" :list="list" column="group" :title="$t('views.events.target_group')" />
            <SortHeader v-if="showProgress" class="col-20" :list="list" column="progress" :title="$t('nav.sessions')" />
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in list.rows.value" :key="row.subject" :data-subject="row.identifier">
            <td v-if="canEdit" class="check">
              <input v-model="picked" type="checkbox" :value="row.subject" :aria-label="`${$t('study_subjects.pick')}: ${row.identifier}`" />
            </td>
            <td>
              <router-link v-if="showProgress" :to="sessionsLink(row)" class="name-link"
                           :title="$t('subject_dialog.sessions')">{{ row.identifier }}</router-link>
              <strong v-else>{{ row.identifier }}</strong>
            </td>
            <td v-if="list.has('name')">{{ row.name || '-' }}</td>
            <td>
              <select v-if="canEdit && row.groups.length < 2" class="form-control group-select" :class="{ 'is-open': !row.groups.length }"
                      :value="row.groups[0] ?? ''" :aria-label="`${$t('views.events.target_group')}: ${row.identifier}`" data-testid="subject-group"
                      @change="moveOne(row, $event)">
                <option value="">{{ $t('views.events.no_group') }}</option>
                <option v-for="group in eventGroups" :key="group.id" :value="group.id">{{ group.name }}</option>
              </select>
              <button v-else-if="canEdit" type="button" class="btn-link" @click="openGroups(row)">{{ groupNames(row.groups) }}</button>
              <span v-else>{{ row.groups.length ? groupNames(row.groups) : $t('views.events.no_group') }}</span>
            </td>
            <td v-if="showProgress">
              <span v-if="row.expected" class="progress" :title="$t('study_subjects.progress', { done: row.done, expected: row.expected })">
                <span class="bar" aria-hidden="true"><span :style="{ width: `${Math.round(row.done / row.expected * 100)}%` }"></span></span>
                {{ $t('study_subjects.progress', { done: row.done, expected: row.expected }) }}
              </span>
              <span v-else class="text-muted">-</span>
            </td>
            <td class="actions-cell">
              <TableActionButtons area="studies.subjects" :scope="{ event: eventId }" :itemLabel="row.identifier" :showEdit="false"
                                  :showDelete="canDelete" :extra="[
                canEdit && eventGroups.length > 1
                && { key: 'groups', icon: 'layers', label: $t('study_subjects.several_groups'), run: () => openGroups(row) }
              ]" @delete="removeSubjects([row.subject])" />
            </td>
          </tr>
          <ListEnd v-if="people.length || !list.waiting.value" :list="list" :add="canAdd ? $t('add_subjects.title') : ''" />
        </tbody>
      </table>
    </div>

    <BaseModal :isOpen="!!groupsFor" :title="$t('study_subjects.groups_of', { name: groupsFor?.identifier || '' })" @close="groupsFor = null">
      <form v-if="groupsFor" @submit.prevent="saveGroups">
        <p class="hint-text">{{ $t('study_subjects.several_hint') }}</p>
        <SearchableCheckboxGroup v-model="groupChoice" :options="eventGroups" :searchPlaceholder="$t('views.events.search_groups')" />
        <div class="modal-actions">
          <button type="button" class="btn-secondary" @click="groupsFor = null">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary">{{ $t('actions.save') }}</button>
        </div>
      </form>
    </BaseModal>

    <AddSubjectsDialog v-if="adding" :eventId="eventId" :eventGroups="eventGroups" :subjects="subjects" :assignments="assignments"
                       @close="adding = false" @saved="loadSubjects" />
    <EventGroupRandomizerModal
      :isOpen="isRandomizerOpen" :eventGroups="eventGroups" :rows="people"
      @close="isRandomizerOpen = false" @randomized="setGroups($event, 'views.events.sessions_warning_randomize')"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import AddSubjectsDialog from '@/components/domain/studies/AddSubjectsDialog.vue'
import EnrolmentCard from '@/components/domain/studies/EnrolmentCard.vue'
import EventGroupRandomizerModal from '@/components/domain/studies/EventGroupRandomizerModal.vue'
import ListBar from '@/components/table/ListBar.vue'
import ListEnd from '@/components/table/ListEnd.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import SearchableCheckboxGroup from '@/components/ui/SearchableCheckboxGroup.vue'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useList } from '@/composables/useList'
import { fullName } from '@/utils/participants/subjects'
import { sessionWarningLines } from '@/utils/studies/assignments'

const props = defineProps({
  eventId: { type: [String, Number], required: true },
  eventGroups: { type: Array, default: () => [] },
  canAdd: { type: Boolean, default: false },
  canEdit: { type: Boolean, default: false },
  canDelete: { type: Boolean, default: false }
})

const QUIET = { hideToast: true }
const { t } = useI18n()
const auth = useAuth()
const { requireConfirmation } = useGlobalModal()

const subjects = ref([])
const assignments = ref([])
const progress = ref(null)
const loaded = ref(false)
const picked = ref([])
const adding = ref(false)
const isRandomizerOpen = ref(false)
const enrolmentOpen = ref(false)
const groupsFor = ref(null)
const groupChoice = ref([])

const showProgress = computed(() => progress.value !== null)
const sessionsLink = (row) => ({ path: '/sessions/list', query: { study: props.eventId, q: row.identifier } })
const groupLabel = (id) => props.eventGroups.find(group => group.id === id)?.name ?? id
const groupNames = (ids) => ids.map(groupLabel).join(', ')
const personById = computed(() => new Map(subjects.value.map(person => [person.id, person])))
const subjectLabel = (id) => personById.value.get(id)?.identifier ?? `#${id}`

const people = computed(() => {
  const map = new Map()
  for (const entry of assignments.value) {
    if (!map.has(entry.subject)) map.set(entry.subject, [])
    if (entry.group && !map.get(entry.subject).includes(entry.group)) map.get(entry.subject).push(entry.group)
  }
  return [...map].map(([subject, groups]) => {
    const person = personById.value.get(subject)
    return {
      subject, groups, identifier: subjectLabel(subject), name: fullName(person),
      expected: groups.reduce((sum, id) => sum + (props.eventGroups.find(group => group.id === id)?.page_groups.length || 0), 0),
      done: progress.value?.get(subject) || 0
    }
  })
})
const list = useList(people, {
  key: `study-${props.eventId}-subjects`,
  sort: 'identifier',
  columns: {
    identifier: row => row.identifier,
    name: row => row.name,
    group: row => (row.groups.length ? groupNames(row.groups) : t('views.events.no_group')),
    progress: row => (row.expected ? row.done / row.expected : -1)
  },
  facets: { group: 'views.events.target_group' }
})
const allPicked = computed(() => list.sorted.value.length > 0 && list.sorted.value.every(row => picked.value.includes(row.subject)))
const pickAll = (on) => { picked.value = on ? list.sorted.value.map(row => row.subject) : [] }

const loadProgress = async () => {
  if (!auth.can('sessions', 'view', { event: props.eventId }) || !auth.offers('/sessions/list')) return
  try {
    const [sessions, states] = await Promise.all([
      api.get('sessions/', { params: { event: props.eventId }, silentErrors: true }),
      api.get('sessions/status/', { params: { event: props.eventId }, silentErrors: true, timeout: 0 })
    ])
    const counts = new Map()
    for (const session of sessions.data) {
      if (states.data[session.id]?.state === 'complete') counts.set(session.subject, (counts.get(session.subject) || 0) + 1)
    }
    progress.value = counts
  } catch {}
}
const loadSubjects = async () => {
  try {
    const [people, entries] = await Promise.all([
      api.get('subjects/'), api.get('event-management/subject-assignments/', { params: { event: props.eventId } })
    ])
    subjects.value = people.data
    assignments.value = entries.data
    loaded.value = true
    picked.value = picked.value.filter(id => entries.data.some(entry => entry.subject === id))
  } catch (error) { reportApiError(error) }
}

const rowsOf = (subject) => assignments.value.filter(entry => entry.subject === subject)
const planFor = (subject, groups) => {
  const existing = rowsOf(subject)
  const wanted = groups.length ? groups : [null]
  return {
    subject,
    drop: existing.filter(entry => !wanted.includes(entry.group)),
    add: wanted.filter(id => !existing.some(entry => entry.group === id))
  }
}
const askIfSessions = (rows, action, messageKey) => {
  const details = sessionWarningLines(rows, subjectLabel, groupLabel)
  if (!details.length) return action()
  requireConfirmation(action, {
    title: t('views.events.sessions_warning_title'), message: t(messageKey), details,
    hint: t('views.events.sessions_warning_hint'), confirmLabel: t('views.events.sessions_warning_confirm')
  })
}
const setGroups = (changes, question = 'views.events.sessions_warning_change') => {
  const plans = changes.map(([subject, groups]) => planFor(subject, groups))
  askIfSessions(plans.flatMap(plan => plan.drop), async () => {
    try {
      for (const { subject, drop, add } of plans) {
        const swaps = Math.min(drop.length, add.length)
        for (const entry of drop.slice(swaps)) await api.delete(`event-management/subject-assignments/${entry.id}/`, QUIET)
        for (const [i, entry] of drop.slice(0, swaps).entries())
          await api.patch(`event-management/subject-assignments/${entry.id}/`, { group: add[i] }, QUIET)
        for (const group of add.slice(swaps)) await api.post('event-management/subject-assignments/', { event: props.eventId, subject, group }, QUIET)
      }
    } catch (error) {
      reportApiError(error)
    } finally {
      await loadSubjects()
    }
  }, question)
}

const moveOne = (row, event) => {
  const wanted = Number(event.target.value) || null
  event.target.value = row.groups[0] ?? ''
  setGroups([[row.subject, wanted ? [wanted] : []]])
}
const moveAll = (event) => {
  const wanted = Number(event.target.value)
  event.target.value = ''
  if (!wanted) return
  setGroups(picked.value.map(subject => [subject, [wanted]]))
  picked.value = []
}
const openGroups = (row) => {
  groupsFor.value = row
  groupChoice.value = [...row.groups]
}
const saveGroups = () => {
  const subject = groupsFor.value.subject
  groupsFor.value = null
  setGroups([[subject, [...groupChoice.value]]])
}

const removeSubjects = (ids) => {
  const rows = assignments.value.filter(entry => ids.includes(entry.subject))
  const remove = async () => {
    try {
      for (const entry of rows) await api.delete(`event-management/subject-assignments/${entry.id}/`, QUIET)
      picked.value = []
    } catch (error) {
      reportApiError(error)
    } finally {
      loadSubjects()
    }
  }
  if (sessionWarningLines(rows, subjectLabel, groupLabel).length) askIfSessions(rows, remove, 'views.events.sessions_warning_remove')
  else
    requireConfirmation(remove, {
      message: t('study_subjects.remove_question', { n: ids.length, name: subjectLabel(ids[0]) }, ids.length),
      confirmLabel: t('study.take_out')
    })
}

onMounted(() => {
  loadSubjects()
  loadProgress()
})
</script>

<style scoped>
.subjects-head { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: var(--space-2); margin-bottom: var(--space-4); }
@media (max-width: 640px) { .subjects-head { justify-content: flex-start; } }
.picked { display: flex; align-items: center; flex-wrap: wrap; gap: var(--space-3); margin-bottom: var(--space-3);
  padding: var(--space-2) var(--space-3); border: 1px solid var(--accent); border-radius: var(--radius); background: var(--accent-subtle); }
.picked select { width: auto; }
.check { width: 40px; }
.group-select { width: auto; min-width: 160px; }
.group-select.is-open { border-color: var(--warning-border); background: var(--warning-subtle); }
.progress { display: inline-flex; align-items: center; gap: var(--space-2); font-size: var(--fs-sm); white-space: nowrap; }
.bar { display: inline-block; width: 64px; height: 6px; border-radius: 3px; background: var(--surface-3); overflow: hidden; }
.bar span { display: block; height: 100%; background: var(--success); }
</style>
