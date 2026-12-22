<template>
  <div class="session-history">
    <div class="page-header">
      <h1>{{ $t('nav.session_history') }}</h1>
      <button type="button" class="btn-secondary" :disabled="!shownSessions.length" data-testid="history-export" @click="exportFiltered">
        <AppIcon name="download" /> {{ $t(activeFilterCount(filters) || metaFilterState.isActive ? 'views.history.export_filtered' : 'nav.session_export') }}
      </button>
    </div>

    <section class="card history-filters" :aria-label="$t('views.history.filters')">
      <div class="filter-grid">
        <div class="form-group">
          <label for="hist-from">{{ $t('views.history.date_from') }}</label>
          <input id="hist-from" v-model="filters.dateFrom" type="date" class="form-control" />
        </div>
        <div class="form-group">
          <label for="hist-to">{{ $t('views.history.date_to') }}</label>
          <input id="hist-to" v-model="filters.dateTo" type="date" class="form-control" />
        </div>
        <div class="form-group">
          <label for="hist-phase">{{ $t('views.history.phase') }}</label>
          <select id="hist-phase" v-model="filters.pageGroup" class="form-control">
            <option value="">{{ $t('views.history.all') }}</option>
            <option v-for="pg in usedPageGroups" :key="pg.id" :value="String(pg.id)">{{ pg.name }}</option>
          </select>
        </div>
        <div class="form-group">
          <label for="hist-state">{{ $t('views.history.state') }}</label>
          <select id="hist-state" v-model="filters.state" class="form-control">
            <option value="">{{ $t('views.history.all') }}</option>
            <option v-for="st in STATE_OPTIONS" :key="st" :value="st">{{ $t(`views.history.state_${st}`) }}</option>
          </select>
        </div>
      </div>
      <details class="more-filters" :open="moreOpen" data-testid="history-more" @toggle="moreOpen = $event.target.open">
        <summary>{{ moreCount ? $t('views.history.more_filters_active', { n: moreCount }) : $t('views.history.more_filters') }}</summary>
        <div class="filter-grid">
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
          <div class="form-group">
            <label for="hist-notes">{{ $t('views.history.notes_search') }}</label>
            <input id="hist-notes" v-model="filters.notes" type="search" class="form-control" :placeholder="$t('common.search')" />
          </div>
          <div v-if="hasAnyMetadataInDb" class="form-group meta-filter">
            <button type="button" class="btn-secondary" @click="isFilterModalOpen = true">
              <AppIcon name="filter" /> {{ $t('metadata_filter.button') }}
            </button>
            <div v-if="metaFilterState.isActive" class="active-filter-badge">
              <span>{{ $t('metadata_filter.active') }} <strong>{{ metaFilterState.ruleCount }} {{ $t('metadata_filter.rules') }}</strong></span>
              <button class="btn-clear" @click="clearMetaFilter" :title="$t('metadata_filter.clear')"><AppIcon name="x" /></button>
            </div>
          </div>
        </div>
      </details>
      <div class="filter-actions">
        <span class="hint m-0" aria-live="polite">{{ $t('views.history.count', { shown: shownSessions.length, total: sessions.length }) }}</span>
        <button v-if="activeFilterCount(filters)" type="button" class="btn-secondary btn-sm" @click="resetFilters"><AppIcon name="x" /> {{ $t('views.history.reset_filters') }}</button>
        <button type="button" class="btn-secondary btn-sm" :disabled="!groupedSessions.length" data-testid="history-expand" @click="toggleAll">
          <AppIcon :name="allExpanded ? 'chevronUp' : 'chevronDown'" /> {{ $t(allExpanded ? 'views.history.collapse_all' : 'views.history.expand_all') }}
        </button>
      </div>
    </section>

    <div class="table-container">
      <SessionTreeTable 
        v-model:expanded="expandedGroups"
        :groupedData="groupedSessions"
        v-model:columnFilters="columnFilters"
        :tableSupportsMetadata="tableSupportsMetadata"
        :metadataPresence="metadataPresenceMap"
        :statusMap="statuses"
        :invitable="canInvite"
        @invitation="(sess, group) => { invited = { id: sess.id, study: group.eventName } }"
        @combined-report="goToCombinedReport"
        @single-report="goToSingleReport"
        @pagegroup-report="goToPageGroupReport"
        @delete-session="deleteSession"
        @edit-notes="openNotes"
        @view-metadata="sess => openMetadata(sess, 'view')"
        @edit-metadata="sess => openMetadata(sess, 'edit')"
      />
    </div>

    <InvitationDialog :session-id="invited?.id ?? null" :study="invited?.study || ''" @close="invited = null" />

    <BaseModal :isOpen="notesState.isOpen" :title="$t('views.history.notes_title', { name: notesState.label })" @close="notesState.isOpen = false">
      <form @submit.prevent="saveNotes">
        <div class="form-group">
          <label for="session-notes">{{ $t('views.history.notes') }}</label>
          <textarea id="session-notes" v-model="notesState.text" rows="6" class="form-control" :placeholder="$t('views.history.notes_placeholder')"></textarea>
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
import IconText from '@/components/ui/IconText.vue'
import { ref, computed, onMounted, reactive, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useRouter } from 'vue-router'
import api, { reportApiError } from '@/services/api'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useMetadataRegistry } from '@/composables/useMetadataRegistry'
import {
  DATA_OPTIONS, DEFAULT_SESSION_FILTERS, STATE_OPTIONS, activeFilterCount, exportQuery, sessionMatches
} from '@/utils/sessionFilters'

import InvitationDialog from '@/components/domain/runner/InvitationDialog.vue'
import { phonesReachThis } from '@/utils/invitation'
import { useAuth } from '@/composables/useAuth'
import SessionTreeTable from '@/components/table/SessionTreeTable.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import MetaDataManagerModal from '@/components/domain/metadata/MetaDataManagerModal.vue'
import MetaDataFilterModal from '@/components/domain/metadata/MetaDataFilterModal.vue'
import { useFormatters } from '@/composables/useFormatters'

const router = useRouter()
const { requireConfirmation } = useGlobalModal()
const { bulkCheckMetadata, getAvailableGroupsForTable, searchMetadata } = useMetadataRegistry()

const contentTypeId = ref(null)
const tableSupportsMetadata = ref(false)
const hasAnyMetadataInDb = ref(false)
const metadataPresenceMap = ref({})
const isFilterModalOpen = ref(false)
const metaFilterState = ref({ isActive: false, ruleCount: 0, allowedIds: [] })
const metaModalState = ref({ isOpen: false, mode: 'view', targetId: null, targetName: '' })
const notesState = ref({ isOpen: false, sessionId: null, label: '', text: '' })

const auth = useAuth()
const canInvite = computed(() => auth.canSomewhere('sessions', 'edit') && phonesReachThis(auth.user.value))
const invited = ref(null)

const sessions = ref([])
const events = ref([])
const subjects = ref([])
const pageGroups = ref([])
const locations = ref([])
const eventGroups = ref([])
const subjectAssignments = ref([])

const columnFilters = ref({ event: '', subject: '', creator: '', eventGroup: '' })
const filters = reactive({ ...DEFAULT_SESSION_FILTERS })
const statuses = ref({})
const expandedGroups = ref([])

const loadData = async () => {
  try {
    const [sessRes, evRes, subRes, pgRes, locRes, grpRes, assignRes] = await Promise.all([
      api.get('sessions/'), api.get('events/'), api.get('subjects/'),
      api.get('page-groups/'), api.get('locations/'),
      api.get('event-management/groups/'), api.get('event-management/subject-assignments/')
    ])
    sessions.value = sessRes.data; events.value = evRes.data
    subjects.value = subRes.data; pageGroups.value = pgRes.data
    locations.value = locRes.data; eventGroups.value = grpRes.data
    subjectAssignments.value = assignRes.data
  } catch (error) {
    console.error('failed to load history data', error)
  }
  loadStatuses()
}

const loadStatuses = async () => {
  try {
    statuses.value = (await api.get('sessions/status/', { timeout: 0 })).data
  } catch (error) {
    reportApiError(error)
  }
}

const usedPageGroups = computed(() => {
  const ids = new Set(sessions.value.map(s => s.page_group))
  return pageGroups.value.filter(pg => ids.has(pg.id)).sort((a, b) => String(a.name).localeCompare(String(b.name)))
})
const shownSessions = computed(() => groupedSessions.value.flatMap(g => g.sessions))
const resetFilters = () => Object.assign(filters, DEFAULT_SESSION_FILTERS)
const allExpanded = computed(() => groupedSessions.value.length > 0 && groupedSessions.value.every(g => expandedGroups.value.includes(g.id)))
const toggleAll = () => { expandedGroups.value = allExpanded.value ? [] : groupedSessions.value.map(g => g.id) }
const moreCount = computed(() => [filters.location, filters.data, filters.notes].filter(Boolean).length + (metaFilterState.value.isActive ? 1 : 0))
const moreOpen = ref(false)
watch(moreCount, (n) => { if (n) moreOpen.value = true }, { immediate: true })
const exportFiltered = () => {
  const shownIds = new Set(shownSessions.value.map(s => s.id))
  router.push({ path: '/sessions/export', query: exportQuery(filters, sessions.value.filter(s => shownIds.has(s.id))) })
}

const getEvent = (id) => events.value.find(e => e.id === id) || {}
const getSubject = (id) => subjects.value.find(s => s.id === id) || {}
const getPageGroup = (id) => pageGroups.value.find(p => p.id === id) || {}
const getLocation = (id) => locations.value.find(l => l.id === id) || {}
const getEventGroup = (id) => eventGroups.value.find(g => g.id === id) || {}

const { formatDate: formatDisplayDate } = useFormatters()

const groupedSessions = computed(() => {
  const map = new Map()
  
  const searchEv = columnFilters.value.event.toLowerCase()
  const searchSub = columnFilters.value.subject.toLowerCase()
  const searchCreator = columnFilters.value.creator.toLowerCase()
  const searchGroup = columnFilters.value.eventGroup.toLowerCase()
  
  sessions.value.forEach(session => {
    const ev = getEvent(session.event)
    const sub = getSubject(session.subject)
    
    const eventName = ev.name || `Event ${session.event}`
    const eventCreator = ev.creator || '-'
    const subjectName = `${sub.identifier || ''} ${sub.firstname ? `(${sub.firstname} ${sub.lastname || ''})` : ''}`.trim() || `Subject ${session.subject}`
    
    const assignments = subjectAssignments.value.filter(a => a.subject === session.subject && a.event === session.event)
    const assignedGroupNames = assignments.map(a => getEventGroup(a.group).name).filter(Boolean)
    const assignedGroupsString = assignedGroupNames.join(', ').toLowerCase()

    if (searchEv && !eventName.toLowerCase().includes(searchEv)) return
    if (searchSub && !subjectName.toLowerCase().includes(searchSub)) return
    if (searchCreator && !eventCreator.toLowerCase().includes(searchCreator)) return
    if (searchGroup && !assignedGroupsString.includes(searchGroup)) return
    if (metaFilterState.value.isActive && !metaFilterState.value.allowedIds.includes(session.id)) return
    if (!sessionMatches(session, statuses.value[session.id], filters)) return

    const key = `${session.event}_${session.subject}`
    
    if (!map.has(key)) {
      map.set(key, {
        id: key, eventId: session.event, subjectId: session.subject,
        eventName, eventCreator, subjectName, eventGroups: assignedGroupNames, sessions: []
      })
    }
    
    map.get(key).sessions.push({
      id: session.id,
      pageGroupId: session.page_group,
      pageGroupName: getPageGroup(session.page_group).name || `Group ${session.page_group}`,
      phaseOrder: session.phase_order,
      eventGroupName: session.event_group ? (getEventGroup(session.event_group).name || null) : null,
      locationName: session.location ? getLocation(session.location).name : null,
      displayDate: formatDisplayDate(session.start_datetime),
      notes: session.notes || '',
      eventGroupId: session.event_group,
      performedBy: session.performed_by || '',
      subjectEntry: !!session.subject_entry,
      takeHome: session.take_home || null,
      label: `${subjectName} · ${getPageGroup(session.page_group).name || session.page_group}`
    })
  })
  
  return Array.from(map.values())
})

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

const goToSingleReport = (sessionId, eventId, subjectId) => {
  router.push({ path: '/sessions/reports/single', query: { sessionId, eventId, subjectId } })
}
const goToCombinedReport = (eventId, subjectId) => {
  router.push({ path: '/sessions/reports/combined', query: { eventId, subjectId } })
}
const goToPageGroupReport = (eventId, pageGroupId) => {
  router.push({ path: '/sessions/reports/page-groups', query: { eventId, pageGroupId } })
}

onMounted(() => { loadData(); initMetadataSystem() })
</script>
<style scoped>
.history-filters { margin-bottom: var(--space-3); }
.filter-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); gap: var(--space-2) var(--space-3); }
.filter-grid .form-group { margin-bottom: 0; }
.filter-actions { display: flex; align-items: center; flex-wrap: wrap; gap: var(--space-2); margin-top: var(--space-3); }
.filter-actions .hint { margin-right: auto; }
.more-filters { margin-top: var(--space-3); }
.more-filters summary { cursor: pointer; font-weight: var(--fw-medium); color: var(--text-2); margin-bottom: var(--space-2); }
.meta-filter { grid-column: 1 / -1; display: flex; align-items: flex-end; flex-wrap: wrap; gap: var(--space-2); }
</style>
