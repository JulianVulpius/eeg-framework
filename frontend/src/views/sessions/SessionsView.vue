<template>
  <div class="sessions-page">
    <div class="page-header">
      <h1>{{ $t('nav.sessions') }}</h1>
      <button v-if="auth.offers('/sessions/export')" type="button" class="btn-secondary" :disabled="!shownSessions.length"
              data-testid="history-export" @click="exportShown">
        <AppIcon name="download" /> {{ $t(filtered || view !== 'all' || text.trim() ? 'views.history.export_filtered' : 'nav.session_export') }}
      </button>
    </div>

    <SessionStartCard
      v-if="canStart" ref="startCard" :study="study" :events="events" :subjects="subjects" :page-groups="pageGroups" :locations="locations"
      :groups="eventGroups" :assignments="assignments" :sessions="sessions" @update:study="chooseStudy" @reload="loadData"
    />

    <SessionFilters v-model:view="view" v-model:text="text" v-model:filters="filters" :views="VIEWS" :counts="statuses && counts" :active="moreCount"
                    :pageGroups="usedPageGroups" :locations="locations" :meta="meta" @reset="resetFilters">
      <select v-if="!canStart && events.length > 1" :value="study ?? ''" class="form-control study-select"
              :aria-label="$t('views.history.study_event')" @change="chooseStudy($event.target.value ? Number($event.target.value) : null)">
        <option value="">{{ $t('views.sessions.all_studies') }}</option>
        <option v-for="event in events" :key="event.id" :value="event.id">{{ event.name }}</option>
      </select>
    </SessionFilters>

    <SessionList
      :groups="groups" :view="view" :statuses="statuses" :show-study="!study && events.length > 1" :reports="reports" :loading="loading"
      :filtered="filtered || !!text"
      :invitable="canInvite" :table-supports-metadata="meta.tableSupportsMetadata.value" :metadata-presence="meta.presence.value"
      :people-with-sessions="peopleWithSessions"
      @start="row => startCard?.startRow(row)" @continue="row => ifStillTheirs(row, () => startCard?.open(row.id))"
      @reassign="row => { misplaced = row }"
      @single-report="row => report('single', { sessionId: row.id, eventId: row.eventId, subjectId: row.subjectId })"
      @combined-report="row => report('combined', { eventId: row.eventId, subjectId: row.subjectId })"
      @pagegroup-report="row => report('page-groups', { eventId: row.eventId, pageGroupId: row.pageGroupId })"
      @invitation="row => ifStillTheirs(row, () => { invited = { id: row.id, study: row.eventName } })" @edit-notes="row => { noted = row }"
      @delete-session="deleteSession" @discard-session="discardSession"
      @view-metadata="row => meta.openView(row, row.label)" @edit-metadata="row => meta.openEdit(row, row.label)"
    />

    <InvitationDialog :session-id="invited?.id ?? null" :study="invited?.study || ''" @close="invited = null" />

    <SessionSubjectDialog :session="misplaced" :subjects="subjects" :assignments="assignments" @close="misplaced = null" @saved="loadData" />
    <SessionNotesDialog :session="noted" @close="noted = null" @saved="loadData" />
    <MetadataModals :meta="meta" />
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import AppIcon from '@/components/ui/AppIcon.vue'
import InvitationDialog from '@/components/domain/runner/InvitationDialog.vue'
import MetadataModals from '@/components/domain/forms/MetadataModals.vue'
import SessionFilters from '@/components/domain/sessions/SessionFilters.vue'
import SessionList from '@/components/domain/sessions/SessionList.vue'
import SessionNotesDialog from '@/components/domain/sessions/SessionNotesDialog.vue'
import SessionStartCard from '@/components/domain/sessions/SessionStartCard.vue'
import SessionSubjectDialog from '@/components/domain/sessions/SessionSubjectDialog.vue'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useFormatters } from '@/composables/useFormatters'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useKept } from '@/composables/useKept'
import { useManualMetadata } from '@/composables/useManualMetadata'
import { useStudyMemory } from '@/composables/useStudyMemory'
import { useTour } from '@/composables/help/useTour'
import { phonesReachThis } from '@/utils/participants/invitation'
import { nameWithIdentifier } from '@/utils/participants/subjects'
import { DEFAULT_SESSION_FILTERS, activeFilterCount, exportQuery } from '@/utils/sessions/sessionFilters'
import { localDay } from '@/utils/dates'
import { plannedRows, sections } from '@/utils/sessions/sessionPlan'

const VIEWS = ['all', 'open', 'planned', 'complete']

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const auth = useAuth()
const tour = useTour()
const { requireConfirmation, showWarning } = useGlobalModal()
const { formatDate } = useFormatters()

const canStart = computed(() => auth.canSomewhere('sessions', 'edit'))
const canInvite = computed(() => canStart.value && phonesReachThis(auth.user.value))
const reports = computed(() => auth.canSomewhere('reports', 'view'))

const sessions = ref([])
const events = ref([])
const subjects = ref([])
const pageGroups = ref([])
const locations = ref([])
const eventGroups = ref([])
const assignments = ref([])
const statuses = ref(null)
const loading = ref(true)
const meta = useManualMetadata('session', sessions, { checksRequired: false })

const study = ref(null)
const view = ref(VIEWS.includes(route.query.view) ? route.query.view : 'all')
const text = ref(String(route.query.q || ''))
const filters = ref({ ...DEFAULT_SESSION_FILTERS })
if (!route.query.q && !route.query.view) {
  useKept(() => ({ text: text.value, view: view.value, filters: { ...filters.value } }), (kept) => {
    text.value = kept.text
    view.value = kept.view
    Object.assign(filters.value, kept.filters)
  })
}
const startCard = ref(null)
const invited = ref(null)
const noted = ref(null)
const misplaced = ref(null)

let preselected = null
const { recallStudy, rememberStudy } = useStudyMemory()
const chooseStudy = (id) => {
  study.value = id ?? null
  preselected = null
  if (filters.value.pageGroup && !usedPageGroups.value.some(entry => String(entry.id) === filters.value.pageGroup)) filters.value.pageGroup = ''
  rememberStudy(id)
}
watch(() => tour.active.value, (running) => {
  if (running && preselected && study.value === preselected && !startCard.value?.hasSubject()) study.value = null
})

const LISTS = [
  ['sessions/', sessions], ['events/', events], ['subjects/', subjects], ['page-groups/', pageGroups], ['locations/', locations],
  ['event-management/groups/', eventGroups], ['event-management/subject-assignments/', assignments]
]
const loadData = async (then) => {
  try {
    const answers = await Promise.all(LISTS.map(([path]) => api.get(path)))
    LISTS.forEach(([, list], index) => { list.value = answers[index].data })
    if (loading.value && !tour.active.value) {
      preselected = route.query.q && !route.query.study ? null : recallStudy(events.value, route.query.study)
      study.value = preselected
      if (preselected && route.query.study) rememberStudy(preselected)
    }
    statuses.value = (await api.get('sessions/status/', { timeout: 0 })).data
  } catch (error) {
    reportApiError(error)
  } finally {
    loading.value = false
  }
  if (typeof then === 'function') nextTick(then)
}

const mapOf = (list) => new Map(list.map(entry => [entry.id, entry]))
const lookups = computed(() => ({
  events: mapOf(events.value),
  subjects: mapOf(subjects.value),
  pageGroups: mapOf(pageGroups.value),
  locations: mapOf(locations.value),
  groups: mapOf(eventGroups.value)
}))
const personName = (id) => {
  const person = lookups.value.subjects.get(id)
  return person ? nameWithIdentifier(person) : `#${id}`
}
const nameOf = (list, id, fallback = `#${id}`) => lookups.value[list].get(id)?.name || fallback
const withNames = (row) => ({
  ...row,
  subjectName: personName(row.subjectId),
  eventName: nameOf('events', row.eventId),
  pageGroupName: nameOf('pageGroups', row.pageGroupId),
  eventGroupName: nameOf('groups', row.eventGroupId, '')
})
const sessionRow = (session) => {
  const row = withNames({
    key: `s-${session.id}`, id: session.id, raw: session, eventId: session.event, subjectId: session.subject,
    eventGroupId: session.event_group, pageGroupId: session.page_group, phaseOrder: session.phase_order,
    displayDate: formatDate(session.start_datetime), locationName: nameOf('locations', session.location, ''),
    performedBy: session.performed_by || '', notes: session.notes || '', subjectEntry: !!session.subject_entry, takeHome: session.take_home || null
  })
  return { ...row, label: `${row.subjectName} · ${row.pageGroupName}` }
}
const isInStudy = (session) => !study.value || session.event === study.value
const sessionRows = computed(() => meta.applyFilter(sessions.value).filter(isInStudy).map(sessionRow))
const planned = computed(() => {
  if (!canStart.value || !statuses.value || moreCount.value) return []
  const rows = plannedRows({
    assignments: assignments.value, groups: eventGroups.value, sessions: sessions.value, statuses: statuses.value,
    events: events.value, study: study.value, today: localDay()
  })
  return rows.filter(row => auth.can('sessions', 'edit', { event: row.eventId, group: row.eventGroupId })).map(withNames)
})
const groups = computed(() => sections({
  sessions: sessionRows.value, planned: planned.value, statuses: statuses.value, filters: filters.value, text: text.value
}))
const counts = computed(() => {
  const [open, plans, complete] = [groups.value.open.length, groups.value.planned.length, groups.value.complete.length]
  return { all: open + plans + complete, open, planned: plans, complete }
})
const shownSessions = computed(() => ({
  all: [...groups.value.open, ...groups.value.complete], open: groups.value.open, complete: groups.value.complete, planned: []
}[view.value]))
const peopleWithSessions = computed(() => new Set(sessions.value.map(session => `${session.event}_${session.subject}`)))
const usedPageGroups = computed(() => {
  const used = new Set(sessions.value.filter(isInStudy).map(session => session.page_group))
  return pageGroups.value.filter(entry => used.has(entry.id)).sort((a, b) => String(a.name).localeCompare(String(b.name)))
})

const moreCount = computed(() => activeFilterCount(filters.value) + (meta.isFiltering.value ? 1 : 0))
const filtered = computed(() => moreCount.value > 0)
const resetFilters = () => {
  filters.value = { ...DEFAULT_SESSION_FILTERS }
  meta.clearMetaFilter()
}

const exportShown = () => router.push({
  path: '/sessions/export', query: exportQuery(filters.value, shownSessions.value.map(row => row.raw), sessions.value)
})
const report = (kind, query) => router.push({ path: `/sessions/reports/${kind}`, query })
const ifStillTheirs = async (row, then) => {
  try {
    const { data } = await api.get(`sessions/${row.id}/`)
    if (data.subject === row.subjectId) {
      then()
      return
    }
    showWarning(t('views.sessions.reassign.list_outdated', { from: row.subjectName, to: data.subject_identifier }))
    loadData()
  } catch (error) { reportApiError(error) }
}

const askAndRemove = (remove, question) => requireConfirmation(async (answer = {}) => {
  try {
    await remove(answer)
    loadData()
  } catch (error) { reportApiError(error) }
}, question)
const deleteSession = ({ id }) => askAndRemove(
  ({ confirmText = '' }) => api.delete(`sessions/${id}/`, { params: { confirm: confirmText } }), { previewUrl: `sessions/${id}/delete-preview/` })
const discardSession = ({ id, label }) => askAndRemove(() => api.delete(`sessions/${id}/discard/`), {
  title: t('views.sessions.discard'), message: t('views.sessions.discard_text', { name: label }), confirmLabel: t('views.sessions.discard_confirm')
})

onMounted(() => { loadData(); meta.init() })
</script>

<style scoped>
.study-select { width: auto; }
</style>
