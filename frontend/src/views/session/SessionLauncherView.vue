<template>
  <div class="session-launcher">
    <div class="page-header">
      <h1>{{ $t('nav.session_launcher') }}</h1>
    </div>

    <div class="launcher-cards">
      <div class="card" data-tour="launcher-event">
        <h2>{{ $t('views.launcher.select_event') }}</h2>
        <BaseSearchSelect v-model="selectedEventId" :options="events" :placeholder="$t('views.launcher.search_study')" />
      </div>

      <div class="card" data-tour="launcher-subject" :class="{ 'disabled-card': !selectedEventId }">
        <h2>{{ $t('views.launcher.select_subject') }}</h2>
        
        <div v-if="isLoadingEventContext" class="text-muted mb-2">
          {{ $t('common.loading') }}...
        </div>
        
        <div v-else style="display: flex; gap: 10px; align-items: flex-start;">
          <div class="flex-1">
            <BaseSearchSelect 
              v-model="selectedSubjectId" 
              :options="availableSubjectsForEvent" 
              :placeholder="$t('views.launcher.search_subject')" 
              :disabled="!selectedEventId" 
            />
          </div>
          <button class="btn-secondary" @click="isSubjectModalOpen = true" :disabled="!selectedEventId">
            <AppIcon name="plus" /> {{ $t('views.launcher.create_subject') }}
          </button>
        </div>
      </div>

      <div class="card" v-if="selectedSubjectId" data-tour="launcher-group" :class="{ 'disabled-card': isLoadingEventContext }">
        <h2>{{ $t('views.launcher.select_group_title') }}</h2>
        
        <div v-if="subjectGroupAssignments.length === 0" style="color: var(--danger-text); font-weight: bold; background: var(--danger-subtle); padding: 10px; border-radius: var(--radius);">
          <AppIcon name="alert" tone="warn" /> {{ $t('views.launcher.no_group_assigned') }}
        </div>
        
        <div v-else-if="subjectGroupAssignments.length === 1" style="color: var(--success-text); font-weight: 500; background: var(--success-subtle); padding: 10px; border-radius: var(--radius);">
          <AppIcon name="checkCircle" tone="ok" /> {{ $t('views.launcher.group_auto_selected') }} 
          <strong>{{ getGroupName(selectedEventGroupId) }}</strong>
        </div>
        
        <div v-else>
          <BaseSearchSelect 
            v-model="selectedEventGroupId" 
            :options="availableEventGroupsForDropdown" 
            :placeholder="$t('views.launcher.select_group')" 
          />
        </div>
      </div>

      <div class="card" data-tour="launcher-phase" :class="{ 'disabled-card': !selectedEventGroupId }">
        <h2>{{ $t('views.launcher.select_phase') }}</h2>
        <BaseSearchSelect v-model="selectedPageGroupId" :options="availablePageGroups" :placeholder="$t('views.launcher.search_appointment')" :disabled="!selectedEventGroupId" />
      </div>

      <details class="card launcher-more" data-testid="launcher-more" :open="moreOpen" @toggle="moreOpen = $event.target.open">
        <summary>{{ $t('views.launcher.more') }}</summary>
        <div class="launcher-more-fields">
          <div class="form-group">
            <label>{{ $t('views.launcher.select_location') }}</label>
            <BaseSearchSelect v-model="selectedLocationId" :options="locations" :placeholder="$t('views.launcher.search_location')" :disabled="!selectedEventId" />
          </div>
          <div class="form-group">
            <label for="launcher-scope">{{ $t('views.launcher.select_scope') }}</label>
            <select id="launcher-scope" v-model="selectedScope" class="form-control" :disabled="!selectedPageGroupId">
              <option v-for="opt in scopeOptions" :key="opt.id" :value="opt.id">{{ opt.name }}</option>
            </select>
          </div>
        </div>
      </details>
    </div>

    <p class="take-home-hint">
      <AppIcon name="mail" /> {{ $t('views.launcher.take_home_hint') }}
      <router-link :to="{ path: '/sessions/take-home', query: selectedEventId ? { event: selectedEventId } : {} }">{{ $t('nav.take_home') }}</router-link>
    </p>

    <div class="action-footer">
      <label v-if="canInvite" class="checkbox-label subject-mode-toggle">
        <input v-model="invite" type="checkbox" data-testid="launcher-invite" />
        <span>
          <strong>{{ $t('invitation.launch_label') }}</strong>
          <small>{{ $t('invitation.launch_hint') }}</small>
        </span>
      </label>
      <label v-if="selectedSubjectHasAccount && !invite" class="checkbox-label subject-mode-toggle">
        <input v-model="subjectEntry" type="checkbox" />
        <span>
          <strong>{{ $t('my_data.launch_label') }}</strong>
          <small>{{ $t('my_data.launch_hint') }}</small>
        </span>
      </label>
      <label v-if="subjectEntry && selectedSubjectHasEmail && !invite" class="checkbox-label subject-mode-toggle">
        <input v-model="notifySubject" type="checkbox" />
        <span>
          <strong>{{ $t('mail.notify_subject') }}</strong>
          <small>{{ $t('mail.notify_subject_hint') }}</small>
        </span>
      </label>
      <label v-if="!invite" class="checkbox-label subject-mode-toggle">
        <input v-model="subjectMode" type="checkbox" />
        <span>
          <strong>{{ $t('kiosk.start_label') }}</strong>
          <small>{{ $t('kiosk.start_hint') }}</small>
        </span>
      </label>
      <button class="btn-play-sync" data-tour="launcher-start" :disabled="!isLaunchable" @click="startSession" style="font-size: var(--fs-lg); padding: 15px 30px;">
        <AppIcon :name="invite ? 'qr' : 'play'" /> {{ $t(invite ? 'invitation.launch_button' : 'views.launcher.start_session') }}
      </button>
    </div>

    <LauncherSubjectModal 
      :isOpen="isSubjectModalOpen"
      :eventId="selectedEventId"
      :eventName="selectedEventName"
      :eventGroups="rawEventGroups.filter(g => g.event === selectedEventId)"
      @saved="onSubjectCreated"
      @close="isSubjectModalOpen = false"
    />

    <InvitationDialog :session-id="invitedSessionId" :study="selectedEventName" create-now @close="invitedSessionId = null" />

    <BaseModal :isOpen="isResumeModalOpen" :title="$t('views.launcher.session_exists_title')" @close="isResumeModalOpen = false">
      <div style="margin-bottom: 25px; line-height: 1.5; font-size: var(--fs-md); color: var(--text);">
        {{ $t('views.launcher.session_exists_desc') }}
      </div>
      <div class="modal-actions" style="justify-content: space-between;">
        <button type="button" class="btn-secondary" @click="isResumeModalOpen = false">{{ $t('actions.cancel') }}</button>
        <div class="flex-gap-10">
          <button type="button" class="btn-secondary" style="background: var(--danger-subtle); color: var(--danger-text); border-color: var(--danger);" @click="resetSession">
            {{ $t('views.launcher.btn_reset') }}
          </button>
          <button type="button" class="btn-primary" @click="resumeSession">
            {{ $t('views.launcher.btn_resume') }}
          </button>
        </div>
      </div>
    </BaseModal>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import api, { apiErrorMessage, reportApiError } from '@/services/api'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useToast } from '@/composables/useToast'
import { useAuth } from '@/composables/useAuth'
import { useTour } from '@/composables/useTour'
import { mailStatusText, mailToastType } from '@/utils/mail'
import { onlyStudy } from '@/utils/studies'

import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import InvitationDialog from '@/components/domain/runner/InvitationDialog.vue'
import { phonesReachThis } from '@/utils/invitation'
import LauncherSubjectModal from '@/components/domain/runner/LauncherSubjectModal.vue'

const { t } = useI18n()
const router = useRouter()
const auth = useAuth()
const tour = useTour()

const subjectMode = ref(false)
const invite = ref(false)
const invitedSessionId = ref(null)
const canInvite = computed(() => phonesReachThis(auth.user.value))
const openRunner = async (sessionId) => {
  const query = { sessionId, scope: selectedScope.value }
  if (subjectMode.value) {
    try {
      await auth.startKiosk(sessionId)
    } catch (error) {
      reportApiError(error)
      return
    }
    try { sessionStorage.setItem('kiosk-scope', selectedScope.value) } catch {}
    query.kiosk = '1'
    document.documentElement.requestFullscreen?.().catch(() => {})
  }
  router.push({ path: '/sessions/runner', query })
}
const { showToast } = useToast()

const rawEvents = ref([])
const rawSubjects = ref([])
const rawPageGroups = ref([])
const rawLocations = ref([])
const rawEventGroups = ref([]) 

const eventAssignments = ref([])
const isLoadingEventContext = ref(false)

const selectedEventId = ref(null)
const selectedSubjectId = ref(null)
const selectedEventGroupId = ref(null) 
const selectedPageGroupId = ref(null)
const selectedLocationId = ref(null)
const selectedScope = ref('ALL')
const moreOpen = ref(false)
let preselected = null
watch(() => tour.active.value, (running) => {
  if (running && preselected && selectedEventId.value === preselected && !selectedSubjectId.value) selectedEventId.value = null
})

const subjectEntry = ref(false)
const selectedSubjectHasAccount = computed(() => !!rawSubjects.value.find(s => s.id === selectedSubjectId.value)?.account)
watch(selectedSubjectHasAccount, (has) => { if (!has) subjectEntry.value = false })
const notifySubject = ref(true)
const selectedSubjectHasEmail = computed(() => !!rawSubjects.value.find(s => s.id === selectedSubjectId.value)?.account?.has_email)

const isSubjectModalOpen = ref(false)
const isResumeModalOpen = ref(false)
const existingSessionId = ref(null)

const events = computed(() => rawEvents.value.map(e => ({ id: e.id, name: e.name })))
const locations = computed(() => rawLocations.value.map(l => ({ id: l.id, name: l.name }))) 

const selectedEventName = computed(() => {
  const ev = rawEvents.value.find(e => e.id === selectedEventId.value)
  return ev ? ev.name : ''
})

const scopeOptions = computed(() => [
  { id: 'ALL', name: t('views.launcher.scope_all') },
  { id: 'SUBJECT', name: t('views.launcher.scope_subject') },
  { id: 'ADMIN', name: t('views.launcher.scope_admin') }
])

const availableSubjectsForEvent = computed(() => {
  if (!selectedEventId.value) return []
  
  const assignedSubjectIds = [...new Set(eventAssignments.value.map(a => a.subject))]
  
  return rawSubjects.value
    .filter(s => assignedSubjectIds.includes(s.id))
    .map(s => ({
      id: s.id,
      name: `${s.identifier} ${s.first_name ? '(' + s.first_name + ' ' + s.last_name + ')' : ''}`.trim()
    }))
})

const subjectGroupAssignments = computed(() => {
  if (!selectedSubjectId.value) return []
  
  return eventAssignments.value
    .filter(a => a.subject === selectedSubjectId.value && a.group !== null)
})

const availableEventGroupsForDropdown = computed(() => {
  return subjectGroupAssignments.value.map(a => {
    const g = rawEventGroups.value.find(rg => rg.id === a.group)
    return g ? { id: g.id, name: g.name } : { id: a.group, name: `Group ${a.group}` }
  })
})

const getGroupName = (id) => {
  const g = rawEventGroups.value.find(rg => rg.id === id)
  return g ? g.name : id
}

const availablePageGroups = computed(() => {
  if (!selectedEventGroupId.value) return []
  const group = rawEventGroups.value.find(g => g.id === selectedEventGroupId.value)
  if (!group || !group.page_groups) return []
  
  return group.page_groups.map((id, index) => {
    const pg = rawPageGroups.value.find(p => p.id === id)
    return { id, name: `${index + 1}. ${pg ? pg.name : `ID: ${id}`}` }
  })
})

const isLaunchable = computed(() => {
  return selectedEventId.value && selectedSubjectId.value && selectedEventGroupId.value && selectedPageGroupId.value
})

watch(selectedEventId, async (newVal) => { 
  selectedSubjectId.value = null
  selectedEventGroupId.value = null
  selectedPageGroupId.value = null
  eventAssignments.value = []
  
  if (!newVal) return

  isLoadingEventContext.value = true
  try {
    const res = await api.get(`event-management/subject-assignments/?event=${newVal}`)
    eventAssignments.value = res.data
  } catch (e) {
    console.error(e)
  } finally {
    isLoadingEventContext.value = false
  }
})

watch(selectedSubjectId, (newVal) => {
  selectedEventGroupId.value = null
  selectedPageGroupId.value = null
  
  if (!newVal) return
  
  if (subjectGroupAssignments.value.length === 1) {
    selectedEventGroupId.value = subjectGroupAssignments.value[0].group
  }
})

watch(selectedEventGroupId, () => {
  selectedPageGroupId.value = availablePageGroups.value.length === 1 ? availablePageGroups.value[0].id : null
})

const loadData = async () => {
  try {
    const [eventsRes, subjectsRes, pgRes, locRes, groupsRes] = await Promise.all([
      api.get('events/'), api.get('subjects/'), api.get('page-groups/'), api.get('locations/'), api.get('event-management/groups/')
    ])
    rawEvents.value = eventsRes.data
    rawSubjects.value = subjectsRes.data
    rawPageGroups.value = pgRes.data
    rawLocations.value = locRes.data
    rawEventGroups.value = groupsRes.data
    if (!selectedEventId.value && !tour.active.value) {
      preselected = onlyStudy(rawEvents.value)
      selectedEventId.value = preselected
    }
  } catch (error) { reportApiError(error) }
}

const onSubjectCreated = async (newSubject) => {
  rawSubjects.value.push(newSubject)
  
  isLoadingEventContext.value = true
  try {
    const res = await api.get(`event-management/subject-assignments/?event=${selectedEventId.value}`)
    eventAssignments.value = res.data
    
    selectedSubjectId.value = newSubject.id
  } catch (e) {
    console.error(e)
  } finally {
    isLoadingEventContext.value = false
  }
}

const { showWarning } = useGlobalModal()

const startSession = async () => {
  try {
    const payload = {
      event: selectedEventId.value,
      event_group: selectedEventGroupId.value,
      page_group: selectedPageGroupId.value,
      subject: selectedSubjectId.value,
      location: selectedLocationId.value,
      start_datetime: new Date().toISOString(),
      subject_entry: subjectEntry.value
    }
    const response = await api.post('sessions/', payload, { hideToast: invite.value })
    if (invite.value) {
      invitedSessionId.value = response.data.id
      return
    }
    if (subjectEntry.value) {
      if (!response.data.subject_entry) await api.patch(`sessions/${response.data.id}/`, { subject_entry: true })
      showToast(t('my_data.launch_done'), 'success')
      if (notifySubject.value && selectedSubjectHasEmail.value) {
        try {
          const notice = await api.post(`sessions/${response.data.id}/notify-subject/`, null, { hideToast: true })
          showToast(mailStatusText(notice.data.mail, t), mailToastType(notice.data.mail))
        } catch (error) { reportApiError(error) }
      }
    }
    
    if (response.status === 200) {
      existingSessionId.value = response.data.id
      isResumeModalOpen.value = true
    } else {
      await openRunner(response.data.id)
    }
  } catch (error) {
    if (error.response?.status === 400) showWarning(apiErrorMessage(error), t('common.error'))
  }
}

const resumeSession = () => {
  isResumeModalOpen.value = false
  openRunner(existingSessionId.value)
}

const resetSession = async () => {
  try {
    await api.post(`sessions/${existingSessionId.value}/reset/`, { location: selectedLocationId.value || null })
    isResumeModalOpen.value = false
    await openRunner(existingSessionId.value)
  } catch (error) { reportApiError(error) }
}

onMounted(loadData)
</script>

<style scoped>
.action-footer { display: flex; align-items: center; justify-content: flex-end; gap: var(--space-4); flex-wrap: wrap; }
.subject-mode-toggle { display: flex; align-items: flex-start; gap: 8px; margin-right: auto; font-weight: normal; cursor: pointer; max-width: 420px; }
.subject-mode-toggle small { display: block; color: var(--text-muted); font-size: var(--fs-xs); }
.take-home-hint { color: var(--text-muted); font-size: var(--fs-sm); margin: var(--space-3) 0; }
.launcher-more summary { cursor: pointer; font-weight: var(--fw-semibold); color: var(--text-2); }
.launcher-more-fields { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 18rem), 1fr)); gap: var(--space-4); margin-top: var(--space-3); }
.launcher-more-fields .form-group { margin: 0; }
</style>
