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

    <section class="list-tools history-filters" :aria-label="$t('views.history.filters')">
      <div class="views" role="group" :aria-label="$t('views.history.state')">
        <button v-for="key in VIEWS" :key="key" type="button" class="view-chip" :class="{ 'is-selected': view === key }"
                :aria-pressed="view === key ? 'true' : 'false'" :data-testid="`sessions-view-${key}`" @click="view = key">
          {{ $t(`views.sessions.view_${key}`) }} <span v-if="statuses" class="count">{{ counts[key] }}</span>
        </button>
      </div>
      <input id="sessions-search" v-model="text" type="search" class="form-control search" :placeholder="$t('views.sessions.search')"
             :aria-label="$t('views.sessions.search')" />
      <select v-if="!canStart && events.length > 1" :value="study ?? ''" class="form-control study-select"
              :aria-label="$t('views.history.study_event')" @change="chooseStudy($event.target.value ? Number($event.target.value) : null)">
        <option value="">{{ $t('views.sessions.all_studies') }}</option>
        <option v-for="event in events" :key="event.id" :value="event.id">{{ event.name }}</option>
      </select>
      <button type="button" class="btn-secondary" :aria-expanded="moreOpen ? 'true' : 'false'" data-testid="history-more"
              @click="moreOpen = !moreOpen">
        <AppIcon name="filter" /> {{ moreCount ? $t('views.history.more_filters_active', { n: moreCount }) : $t('views.sessions.filter') }}
      </button>
      <button v-if="filtered" type="button" class="btn-link" data-testid="sessions-reset" @click="resetFilters">
        {{ $t('views.history.reset_filters') }}
      </button>
      <div v-if="moreOpen" class="filter-grid">
        <div class="form-group">
          <label for="hist-from">{{ $t('views.history.date_from') }}</label>
          <DateInput id="hist-from" v-model="filters.dateFrom" />
        </div>
        <div class="form-group">
          <label for="hist-to">{{ $t('views.history.date_to') }}</label>
          <DateInput id="hist-to" v-model="filters.dateTo" />
        </div>
        <div class="form-group">
          <label for="hist-phase">{{ $t('views.history.phase') }}</label>
          <select id="hist-phase" v-model="filters.pageGroup" class="form-control">
            <option value="">{{ $t('views.history.all') }}</option>
            <option v-for="pg in usedPageGroups" :key="pg.id" :value="String(pg.id)">{{ pg.name }}</option>
          </select>
        </div>
        <div class="form-group">
          <label for="hist-location">{{ $t('views.history.location') }}</label>
          <select id="hist-location" v-model="filters.location" class="form-control">
            <option value="">{{ $t('views.history.all') }}</option>
            <option value="none">{{ $t('views.history.no_location') }}</option>
            <option v-for="loc in locations" :key="loc.id" :value="String(loc.id)">{{ loc.name }}</option>
          </select>
        </div>
        <div class="form-group">
          <label for="hist-data">{{ $t('views.history.data') }}</label>
          <select id="hist-data" v-model="filters.data" class="form-control">
            <option value="">{{ $t('views.history.all') }}</option>
            <option v-for="d in DATA_OPTIONS" :key="d" :value="d">{{ $t(`views.history.data_${d}`) }}</option>
          </select>
        </div>
        <div v-if="hasAnyMetadataInDb" class="form-group meta-filter">
          <button type="button" class="btn-secondary" @click="isFilterModalOpen = true">
            <AppIcon name="filter" /> {{ $t('metadata_filter.button') }}
          </button>
          <div v-if="metaFilterState.isActive" class="active-filter-badge">
            <span>{{ $t('metadata_filter.active') }} <strong>{{ $t('metadata_filter.rules', metaFilterState.ruleCount) }}</strong></span>
            <button type="button" class="btn-clear" :title="$t('metadata_filter.clear')" @click="clearMetaFilter"><AppIcon name="x" /></button>
          </div>
        </div>
      </div>
    </section>

    <SessionList
      :groups="groups" :view="view" :statuses="statuses" :show-study="!study && events.length > 1" :reports="reports" :loading="loading"
      :filtered="filtered || !!text"
      :invitable="canInvite" :table-supports-metadata="tableSupportsMetadata" :metadata-presence="metadataPresenceMap"
      :people-with-sessions="peopleWithSessions"
      @start="row => startCard?.startRow(row)" @continue="continueSession"
      @single-report="row => report('single', { sessionId: row.id, eventId: row.eventId, subjectId: row.subjectId })"
      @combined-report="row => report('combined', { eventId: row.eventId, subjectId: row.subjectId })"
      @pagegroup-report="row => report('page-groups', { eventId: row.eventId, pageGroupId: row.pageGroupId })"
      @invitation="row => { invited = { id: row.id, study: row.eventName } }" @delete-session="deleteSession" @edit-notes="openNotes"
      @view-metadata="row => openMetadata(row, 'view')" @edit-metadata="row => openMetadata(row, 'edit')"
    />

    <InvitationDialog :session-id="invited?.id ?? null" :study="invited?.study || ''" @close="invited = null" />

    <BaseModal :isOpen="notesState.isOpen" :title="$t('views.history.notes_title', { name: notesState.label })" @close="notesState.isOpen = false">
      <form @submit.prevent="saveNotes">
        <div class="form-group">
          <label for="session-notes">{{ $t('views.history.notes') }}</label>
          <textarea id="session-notes" v-model="notesState.text" rows="6" class="form-control"
                    :placeholder="$t('views.history.notes_placeholder')"></textarea>
          <p class="hint-text"><IconText :text="$t('views.history.notes_hint')" /></p>
        </div>
        <div class="modal-actions">
          <button type="button" class="btn-secondary" @click="notesState.isOpen = false">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary">{{ $t('actions.save') }}</button>
        </div>
      </form>
    </BaseModal>

    <MetaDataManagerModal
      :isOpen="metaModalState.isOpen"
      :initialMode="metaModalState.mode"
      :contentTypeId="contentTypeId"
      :objectId="metaModalState.targetId"
      :objectName="metaModalState.targetName"
      :tableSupportsMetadata="tableSupportsMetadata"
      @close="metaModalState.isOpen = false"
      @updated="refreshMetadataIcons"
    />

    <MetaDataFilterModal
      :isOpen="isFilterModalOpen"
      :contentTypeId="contentTypeId"
      @close="isFilterModalOpen = false"
      @apply="applyMetaFilter"
      @clear="clearMetaFilter"
    />
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import DateInput from '@/components/ui/DateInput.vue'
import IconText from '@/components/ui/IconText.vue'
import InvitationDialog from '@/components/domain/runner/InvitationDialog.vue'
import MetaDataFilterModal from '@/components/domain/metadata/MetaDataFilterModal.vue'
import MetaDataManagerModal from '@/components/domain/metadata/MetaDataManagerModal.vue'
import SessionList from '@/components/domain/session/SessionList.vue'
import SessionStartCard from '@/components/domain/session/SessionStartCard.vue'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useFormatters } from '@/composables/useFormatters'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useMetadataRegistry } from '@/composables/useMetadataRegistry'
import { useKept } from '@/composables/useKept'
import { useStudyMemory } from '@/composables/useStudyMemory'
import { useTour } from '@/composables/useTour'
import { phonesReachThis } from '@/utils/invitation'
import { DATA_OPTIONS, DEFAULT_SESSION_FILTERS, activeFilterCount, exportQuery } from '@/utils/sessionFilters'
import { localDay } from '@/utils/dates'
import { plannedRows, sections } from '@/utils/sessionPlan'

const VIEWS = ['all', 'open', 'planned', 'complete']

const route = useRoute()
const router = useRouter()
const auth = useAuth()
const tour = useTour()
const { requireConfirmation } = useGlobalModal()
const { bulkCheckMetadata, getAvailableGroupsForTable, searchMetadata } = useMetadataRegistry()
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

const study = ref(null)
const view = ref(VIEWS.includes(route.query.view) ? route.query.view : 'all')
const text = ref(String(route.query.q || ''))
const filters = reactive({ ...DEFAULT_SESSION_FILTERS })
const moreOpen = ref(false)
if (!route.query.q && !route.query.view) {
  useKept(() => ({ text: text.value, view: view.value, filters: { ...filters } }), (kept) => {
    text.value = kept.text
    view.value = kept.view
    Object.assign(filters, kept.filters)
  })
}
const startCard = ref(null)
const invited = ref(null)

let preselected = null
const { recallStudy, rememberStudy } = useStudyMemory()
const chooseStudy = (id) => {
  study.value = id ?? null
  preselected = null
  if (filters.pageGroup && !usedPageGroups.value.some(pg => String(pg.id) === filters.pageGroup)) filters.pageGroup = ''
  rememberStudy(id)
}
watch(() => tour.active.value, (running) => {
  if (running && preselected && study.value === preselected && !startCard.value?.hasSubject()) study.value = null
})

const loadData = async (then) => {
  try {
    const [sessRes, evRes, subRes, pgRes, locRes, grpRes, assignRes] = await Promise.all([
      api.get('sessions/'), api.get('events/'), api.get('subjects/'), api.get('page-groups/'), api.get('locations/'),
      api.get('event-management/groups/'), api.get('event-management/subject-assignments/')
    ])
    subjects.value = subRes.data
    pageGroups.value = pgRes.data
    locations.value = locRes.data
    eventGroups.value = grpRes.data
    assignments.value = assignRes.data
    events.value = evRes.data
    sessions.value = sessRes.data
    if (loading.value && !tour.active.value) {
      preselected = route.query.q && !route.query.study ? null : recallStudy(events.value, route.query.study)
      study.value = preselected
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
  return person ? `${person.identifier || ''} ${person.firstname ? `(${person.firstname} ${person.lastname || ''})` : ''}`.trim() : `#${id}`
}
const names = (row) => ({
  subjectName: personName(row.subjectId),
  eventName: lookups.value.events.get(row.eventId)?.name || `#${row.eventId}`,
  pageGroupName: lookups.value.pageGroups.get(row.pageGroupId)?.name || `#${row.pageGroupId}`,
  eventGroupName: lookups.value.groups.get(row.eventGroupId)?.name || ''
})
const sessionRows = computed(() => sessions.value
  .filter(s => (!study.value || s.event === study.value) && (!metaFilterState.value.isActive || metaFilterState.value.allowedIds.includes(s.id)))
  .map(s => {
    const row = {
      key: `s-${s.id}`, id: s.id, raw: s, eventId: s.event, subjectId: s.subject,
      eventGroupId: s.event_group, pageGroupId: s.page_group, phaseOrder: s.phase_order,
      displayDate: formatDate(s.start_datetime), locationName: lookups.value.locations.get(s.location)?.name || '', performedBy: s.performed_by || '',
      notes: s.notes || '', subjectEntry: !!s.subject_entry, takeHome: s.take_home || null
    }
    Object.assign(row, names(row))
    return { ...row, label: `${row.subjectName} · ${row.pageGroupName}` }
  }))
const planned = computed(() => (canStart.value && statuses.value && !moreCount.value
  ? plannedRows({
    assignments: assignments.value, groups: eventGroups.value, sessions: sessions.value, statuses: statuses.value,
    events: events.value, study: study.value, today: localDay()
  })
    .filter(row => auth.can('sessions', 'edit', { event: row.eventId, group: row.eventGroupId }))
    .map(row => ({ ...row, ...names(row) }))
  : []))
const groups = computed(() => sections({ sessions: sessionRows.value, planned: planned.value, statuses: statuses.value, filters, text: text.value }))
const counts = computed(() => {
  const { open, planned: next, complete } = groups.value
  return { all: open.length + next.length + complete.length, open: open.length, planned: next.length, complete: complete.length }
})
const shownSessions = computed(() =>
  view.value === 'planned' ? [] : [...(view.value === 'complete' ? [] : groups.value.open), ...(view.value === 'open' ? [] : groups.value.complete)]
)
const peopleWithSessions = computed(() => new Set(sessions.value.map(s => `${s.event}_${s.subject}`)))
const usedPageGroups = computed(() => {
  const ids = new Set(sessions.value.filter(s => !study.value || s.event === study.value).map(s => s.page_group))
  return pageGroups.value.filter(pg => ids.has(pg.id)).sort((a, b) => String(a.name).localeCompare(String(b.name)))
})

const contentTypeId = ref(null)
const tableSupportsMetadata = ref(false)
const hasAnyMetadataInDb = ref(false)
const metadataPresenceMap = ref({})
const isFilterModalOpen = ref(false)
const metaFilterState = ref({ isActive: false, ruleCount: 0, allowedIds: [] })
const metaModalState = ref({ isOpen: false, mode: 'view', targetId: null, targetName: '' })
const notesState = ref({ isOpen: false, sessionId: null, label: '', text: '' })

const moreCount = computed(() => activeFilterCount(filters) + (metaFilterState.value.isActive ? 1 : 0))
const filtered = computed(() => moreCount.value > 0)
const resetFilters = () => {
  Object.assign(filters, DEFAULT_SESSION_FILTERS)
  clearMetaFilter()
}

const exportShown = () =>
  router.push({
    path: '/sessions/export',
    query: exportQuery(
      filters,
      shownSessions.value.map((row) => row.raw),
      sessions.value
    )
  })
const report = (kind, query) => router.push({ path: `/sessions/reports/${kind}`, query })
const continueSession = (row) => startCard.value?.open(row.id)

const deleteSession = (sessionId) => {
  requireConfirmation(async ({ confirmText } = {}) => {
    try {
      await api.delete(`sessions/${sessionId}/`, { params: { confirm: confirmText || '' } })
      loadData()
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `sessions/${sessionId}/delete-preview/` })
}

const openNotes = (sess) => {
  notesState.value = { isOpen: true, sessionId: sess.id, label: sess.label, text: sess.notes }
}

const saveNotes = async () => {
  try {
    await api.patch(`sessions/${notesState.value.sessionId}/`, { notes: notesState.value.text })
    notesState.value.isOpen = false
    loadData()
  } catch (error) { reportApiError(error) }
}

const openMetadata = (sess, mode) => {
  metaModalState.value = { isOpen: true, mode, targetId: sess.id, targetName: sess.label }
}

const checkGlobalMetadataExistence = async () => {
  if (!contentTypeId.value) return
  try {
    const res = await api.get('metadata-instances/has-any/', { params: { content_type: contentTypeId.value } })
    hasAnyMetadataInDb.value = res.data.has_metadata
  } catch {
    hasAnyMetadataInDb.value = false
  }
}

const initMetadataSystem = async () => {
  try {
    const ctRes = await api.get('content-types/')
    const sessionCt = ctRes.data.find(c => c.model === 'session')
    if (!sessionCt) return
    contentTypeId.value = sessionCt.id
    const allowedGroups = await getAvailableGroupsForTable(sessionCt.id)
    tableSupportsMetadata.value = allowedGroups.length > 0
    checkGlobalMetadataExistence()
  } catch (error) { reportApiError(error) }
}

const refreshMetadataIcons = async () => {
  if (!contentTypeId.value || sessions.value.length === 0) return
  metadataPresenceMap.value = await bulkCheckMetadata(contentTypeId.value, sessions.value.map(s => s.id))
  checkGlobalMetadataExistence()
}

watch([sessions, contentTypeId], refreshMetadataIcons)

const applyMetaFilter = async (filterData) => {
  const matchingIds = await searchMetadata(contentTypeId.value, filterData.matchType, filterData.rules)
  metaFilterState.value = { isActive: true, ruleCount: filterData.rules.length, allowedIds: matchingIds }
}

const clearMetaFilter = () => {
  metaFilterState.value = { isActive: false, ruleCount: 0, allowedIds: [] }
}

onMounted(() => { loadData(); initMetadataSystem() })
</script>

<style scoped>
.list-tools { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2) var(--space-3); margin-bottom: var(--space-3); }
.views { display: flex; flex-wrap: wrap; gap: 6px; }
.view-chip { min-height: 32px; padding: 0 var(--space-3); border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface);
  color: var(--text-2); font-size: var(--fs-sm); cursor: pointer; }
.view-chip:hover { background: var(--surface-2); }
.view-chip.is-selected { border-color: var(--accent); background: var(--accent-subtle); color: var(--accent-text); font-weight: var(--fw-semibold); }
.view-chip .count { font-weight: normal; margin-left: 2px; font-variant-numeric: tabular-nums; }
.search { flex: 1 1 220px; max-width: 320px; margin-left: auto; }
.study-select { width: auto; }
.filter-grid { flex-basis: 100%; display: flex; flex-wrap: wrap; align-items: flex-end; gap: var(--space-2) var(--space-3); padding: var(--space-3);
  background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); }
.filter-grid .form-group { flex: 1 1 150px; margin-bottom: 0; }
.filter-grid .meta-filter { flex: 0 0 auto; display: flex; flex-wrap: wrap; gap: var(--space-2); }
</style>
