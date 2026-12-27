<template>
  <section class="card start-card" :aria-label="$t('views.sessions.start_title')">
    <div class="start-grid">
      <div data-tour="launcher-event">
        <BaseSearchSelect
          input-id="start-study" :model-value="study" :options="studyOptions" :label="$t('views.history.study_event')"
          :placeholder="$t('views.launcher.search_study')" :null-label="$t('views.sessions.all_studies')"
          @update:model-value="$emit('update:study', $event)"
        />
      </div>
      <div data-tour="launcher-subject" class="subject-field" :class="{ 'disabled-card': !study }">
        <BaseSearchSelect
          v-model="subjectId" input-id="start-subject" :options="subjectOptions" :label="$t('views.history.subject')"
          :placeholder="$t('views.launcher.search_subject')" :disabled="!study" typing-clears
        />
        <button type="button" class="btn-secondary new-subject" :disabled="!study" :title="$t('views.launcher.create_subject')"
                @click="newSubjectOpen = true">
          <AppIcon name="plus" /> {{ $t('views.sessions.new_subject') }}
        </button>
      </div>
      <div data-tour="launcher-phase" :class="{ 'disabled-card': !groupId }">
        <BaseSearchSelect
          v-model="pageGroupId" input-id="start-appointment" :options="appointmentOptions" :label="$t('views.history.page_group')"
          :placeholder="$t('views.launcher.search_appointment')" :disabled="!groupId"
        />
      </div>
      <button type="button" class="btn-primary start-button" data-tour="launcher-start" :disabled="!ready || busy" @click="startChosen">
        <AppIcon :name="mode === 'phone' ? 'qr' : 'play'" /> {{ $t(mode === 'phone' ? 'invitation.launch_button' : 'views.launcher.start_session') }}
      </button>
    </div>

    <div v-if="subjectId" class="group-line" data-tour="launcher-group">
      <p v-if="!groupChoices.length" class="note note-warning m-0">
        <AppIcon name="alert" tone="warn" /> {{ $t('views.launcher.no_group_assigned') }}
        <router-link v-if="auth.can('studies.subjects', 'edit', { event: study })" :to="`/events/${study}?tab=subjects`">{{
          $t('views.launcher.no_group_link') }}</router-link>
      </p>
      <span v-else-if="groupChoices.length === 1">{{ $t('views.launcher.select_group_title') }}: <strong>{{ groupChoices[0].name }}</strong></span>
      <BaseSearchSelect v-else v-model="groupId" input-id="start-group" :options="groupChoices" :label="$t('views.launcher.select_group_title')"
                        :placeholder="$t('views.launcher.select_group')" />
      <span v-if="groupId && !pageGroupId && appointmentOptions.length" class="muted">{{ $t('views.sessions.all_done') }}</span>
    </div>

    <div class="start-options action-footer">
      <div class="mode" role="radiogroup" :aria-label="$t('views.sessions.mode')">
        <span class="mode-label">{{ $t('views.sessions.mode') }}</span>
        <label v-for="option in modes" :key="option" class="mode-option" :class="{ 'is-selected': mode === option }">
          <input v-model="mode" type="radio" class="tile-input" name="start-mode" :value="option" :data-testid="`start-mode-${option}`" />
          {{ $t(`views.sessions.modes.${option}`) }}
        </label>
        <router-link v-if="auth.offers('/sessions/take-home')" :to="{ path: '/sessions/take-home', query: study ? { event: study } : {} }"
                     class="home-link">
          <AppIcon name="mail" :size="14" /> {{ $t('views.sessions.at_home') }}
        </router-link>
      </div>
      <details class="launcher-more" data-testid="launcher-more" :open="moreOpen" @toggle="moreOpen = $event.target.open">
        <summary>{{ $t('views.launcher.more') }}</summary>
        <div class="more-fields">
          <BaseSearchSelect v-model="locationId" input-id="start-location" :options="locationOptions" :label="$t('views.launcher.select_location')"
                            :placeholder="$t('views.launcher.search_location')" :null-label="$t('master_data.none')" />
          <div class="form-group mb-0">
            <label for="launcher-scope">{{ $t('views.launcher.select_scope') }}</label>
            <select id="launcher-scope" v-model="scope" class="form-control">
              <option v-for="value in SCOPES" :key="value" :value="value">{{ $t(`views.launcher.scope_${value.toLowerCase()}`) }}</option>
            </select>
          </div>
        </div>
      </details>
    </div>
    <p class="mode-hint">
      {{ $t(`views.sessions.mode_hints.${mode}`) }}
      <label v-if="mode === 'account' && subjectHasEmail" class="checkbox-label notify">
        <input v-model="notifySubject" type="checkbox" /> {{ $t('mail.notify_subject') }}
      </label>
    </p>

    <LauncherSubjectModal
      :isOpen="newSubjectOpen" :eventId="study" :eventName="studyName" :eventGroups="groups.filter(g => g.event === study)"
      :identifiers="subjects.map(person => person.identifier)"
      @saved="onSubjectCreated" @close="newSubjectOpen = false"
    />
    <InvitationDialog :session-id="invitedSessionId" :study="studyName" create-now @close="closeInvitation" />

    <BaseModal :isOpen="!!existingSessionId" :title="$t('views.launcher.session_exists_title')" @close="existingSessionId = null">
      <p class="exists-text">{{ $t('views.launcher.session_exists_desc') }}</p>
      <div class="modal-actions">
        <button type="button" class="btn-secondary" @click="existingSessionId = null">{{ $t('actions.cancel') }}</button>
        <button type="button" class="btn-secondary btn-danger-soft" @click="resetSession">{{ $t('views.launcher.btn_reset') }}</button>
        <button type="button" class="btn-primary" @click="resumeSession">{{ $t('views.launcher.btn_resume') }}</button>
      </div>
    </BaseModal>
  </section>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import InvitationDialog from '@/components/domain/runner/InvitationDialog.vue'
import LauncherSubjectModal from '@/components/domain/runner/LauncherSubjectModal.vue'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useKept } from '@/composables/useKept'
import { useToast } from '@/composables/useToast'
import { phonesReachThis } from '@/utils/participants/invitation'
import { nameWithIdentifier } from '@/utils/participants/subjects'
import { mailStatusText, mailToastType } from '@/utils/system/mail'
import { nextAppointment } from '@/utils/sessions/sessionPlan'

const SCOPES = ['ALL', 'SUBJECT', 'ADMIN']

const props = defineProps({
  study: { type: Number, default: null },
  events: { type: Array, required: true },
  subjects: { type: Array, required: true },
  pageGroups: { type: Array, required: true },
  locations: { type: Array, required: true },
  groups: { type: Array, required: true },
  assignments: { type: Array, required: true },
  sessions: { type: Array, required: true }
})
const emit = defineEmits(['update:study', 'reload'])

const { t } = useI18n()
const auth = useAuth()
const router = useRouter()
const { showToast } = useToast()

const subjectId = ref(null)
const groupId = ref(null)
const pageGroupId = ref(null)
const locationId = ref(null)
const scope = ref('ALL')
const mode = ref('here')
const moreOpen = ref(false)
const notifySubject = ref(true)
const newSubjectOpen = ref(false)
const invitedSessionId = ref(null)
const existingSessionId = ref(null)
const busy = ref(false)

const named = (list) => list.map(entry => ({ id: entry.id, name: entry.name }))
const studyOptions = computed(() => named(props.events))
const locationOptions = computed(() => named(props.locations))
const studyName = computed(() => props.events.find(study => study.id === props.study)?.name || '')
const inStudy = computed(() => props.assignments.filter(assignment => assignment.event === props.study))
const subject = computed(() => props.subjects.find(entry => entry.id === subjectId.value))
const subjectHasEmail = computed(() => !!subject.value?.account?.has_email)
const subjectOptions = computed(() => {
  const ids = new Set(inStudy.value.map(entry => entry.subject))
  return props.subjects.filter(entry => ids.has(entry.id)).map(entry => ({ id: entry.id, name: nameWithIdentifier(entry) }))
})
const groupChoices = computed(() => inStudy.value
  .filter(entry => entry.subject === subjectId.value && entry.group !== null)
  .map(entry => ({ id: entry.group, name: props.groups.find(group => group.id === entry.group)?.name || `#${entry.group}` })))
const chosenGroup = computed(() => props.groups.find(group => group.id === groupId.value))
const appointmentOptions = computed(() => (chosenGroup.value?.page_groups || []).map((id, index) => ({
  id, name: `${index + 1}. ${props.pageGroups.find(group => group.id === id)?.name || `#${id}`}`
})))
const modes = computed(() => [
  'here',
  'locked',
  ...(phonesReachThis(auth.user.value) ? ['phone'] : []),
  ...(subject.value?.account ? ['account'] : [])
])
const ready = computed(() => props.study && subjectId.value && groupId.value && pageGroupId.value)

const usualScope = (chosen) => (chosen === 'locked' ? 'SUBJECT' : 'ALL')
watch(mode, (now, before) => { if (scope.value === usualScope(before)) scope.value = usualScope(now) })
watch(modes, (list) => { if (!list.includes(mode.value)) mode.value = 'here' })
useKept(() => mode.value, (kept) => { if (modes.value.includes(kept)) mode.value = kept }, 'start')
watch(() => props.study, () => {
  subjectId.value = null
  locationId.value = props.events.find(study => study.id === props.study)?.location ?? null
}, { immediate: true })
watch(subjectId, () => { groupId.value = groupChoices.value.length === 1 ? groupChoices.value[0].id : null })
watch([subjectId, groupId], () => {
  pageGroupId.value = groupId.value ? nextAppointment(chosenGroup.value, props.sessions, subjectId.value, props.study)?.pageGroupId ?? null : null
})

const open = async (sessionId) => {
  const query = { sessionId, scope: scope.value }
  if (mode.value !== 'locked') {
    router.push({ path: '/sessions/runner', query })
    return
  }
  try {
    await auth.startKiosk(sessionId, scope.value, () => {
      document.documentElement.requestFullscreen?.().catch(() => {})
      return router.push({ path: '/sessions/runner', query: { ...query, kiosk: '1' } })
    })
  } catch (error) { reportApiError(error) }
}

const handToAccount = async (session) => {
  if (!session.subject_entry) await api.patch(`sessions/${session.id}/`, { subject_entry: true }, { hideToast: true })
  showToast(t('my_data.launch_done'), 'success')
  if (notifySubject.value && subjectHasEmail.value) {
    try {
      const notice = await api.post(`sessions/${session.id}/notify-subject/`, null, { hideToast: true })
      showToast(mailStatusText(notice.data.mail, t), mailToastType(notice.data.mail))
    } catch (error) { reportApiError(error) }
  }
  emit('reload')
}

const start = async ({ event, subject: person, eventGroup, pageGroup, location = null }) => {
  if (busy.value) return
  busy.value = true
  try {
    const response = await api.post('sessions/', {
      event, subject: person, event_group: eventGroup, page_group: pageGroup, location,
      subject_entry: mode.value === 'account'
    }, { hideToast: true })
    if (mode.value === 'phone') invitedSessionId.value = response.data.id
    else if (mode.value === 'account') await handToAccount(response.data)
    else if (response.status === 200) existingSessionId.value = response.data.id
    else await open(response.data.id)
  } catch (error) { reportApiError(error) } finally {
    busy.value = false
  }
}
const startChosen = () =>
  start({ event: props.study, subject: subjectId.value, eventGroup: groupId.value, pageGroup: pageGroupId.value, location: locationId.value })
const startRow = (row) => start({
  event: row.eventId, subject: row.subjectId, eventGroup: row.eventGroupId, pageGroup: row.pageGroupId,
  location: row.eventId === props.study ? locationId.value : props.events.find(study => study.id === row.eventId)?.location ?? null
})

const resumeSession = () => {
  const id = existingSessionId.value
  existingSessionId.value = null
  open(id)
}
const resetSession = async () => {
  try {
    await api.post(`sessions/${existingSessionId.value}/reset/`, { location: locationId.value })
    resumeSession()
  } catch (error) { reportApiError(error) }
}
const closeInvitation = () => {
  invitedSessionId.value = null
  emit('reload')
}
const onSubjectCreated = (created) => {
  emit('reload', () => { subjectId.value = created.id })
}

defineExpose({ open, startRow, hasSubject: () => !!subjectId.value })
</script>

<style scoped>
.start-card { margin-bottom: var(--space-4); }
.start-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr)); gap: var(--space-3); align-items: end; }
.subject-field { display: flex; align-items: flex-end; gap: var(--space-2); }
.subject-field > :first-child { flex: 1; min-width: 0; }
.new-subject { white-space: nowrap; }
.start-button { justify-content: center; white-space: nowrap; }
@media (min-width: 1200px) { .start-grid { grid-template-columns: minmax(0, 1fr) minmax(0, 1.4fr) minmax(0, 1fr) auto; } }
.group-line { margin-top: var(--space-3); font-size: var(--fs-sm); color: var(--text-muted); display: flex; flex-wrap: wrap; align-items: center;
  gap: var(--space-3); }
.group-line strong { color: var(--text); }
.start-options { margin-top: var(--space-3); display: flex; flex-wrap: wrap; gap: var(--space-2) var(--space-5); align-items: flex-start; }
.mode { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
.mode-label { font-size: var(--fs-sm); color: var(--text-muted); margin-right: var(--space-1); }
.mode-option { position: relative; display: inline-flex; align-items: center; min-height: 30px; padding: 0 var(--space-3);
  border: 1px solid var(--border); border-radius: var(--radius); font-size: var(--fs-sm); font-weight: normal; cursor: pointer; }
.mode-option:hover { background: var(--surface-2); }
.mode-option:focus-within { outline: 2px solid var(--accent); outline-offset: 2px; }
.mode-option.is-selected { border-color: var(--accent); background: var(--accent-subtle); color: var(--accent-text); font-weight: var(--fw-semibold);
  }
.home-link { display: inline-flex; align-items: center; gap: 5px; font-size: var(--fs-sm); margin-left: var(--space-1); }
.mode-hint { margin: var(--space-2) 0 0; font-size: var(--fs-sm); color: var(--text-muted); }
.notify { display: inline-flex; margin-left: var(--space-2); }
.launcher-more { font-size: var(--fs-sm); line-height: 30px; }
.launcher-more[open] { flex-basis: 100%; }
.launcher-more summary { cursor: pointer; color: var(--text-2); }
.more-fields { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 320px)); gap: var(--space-3); line-height: normal; }
.exists-text { line-height: 1.5; }
.btn-danger-soft { background: var(--danger-subtle); color: var(--danger-text); border-color: var(--danger); }
</style>
