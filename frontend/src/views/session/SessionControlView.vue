<template>
  <div class="desk control-page">
    <div class="desk-main">
      <header class="desk-head" data-tour="control-setup" data-testid="control-head">
        <h1>{{ $t('views.session_control.title') }}</h1>
        <button v-if="route.query.from === 'runner' && linkedSessionId" type="button" class="btn-secondary btn-sm" :disabled="locked" data-testid="control-back" @click="backToSession"><AppIcon name="arrowLeft" /> {{ $t('views.session_control.back_to_session') }}</button>
        <div class="desk-pick">
          <BaseSearchSelect v-model="linkedSessionId" input-id="control-session" :options="sessionOptions" :disabled="locked"
                            :label="$t('views.session_control.linked_session')" :nullLabel="$t('views.session_control.no_session')" :placeholder="$t('views.session_control.placeholder_session')" />
        </div>
        <div class="desk-pick">
          <BaseSearchSelect v-model="selectedPlaylist" input-id="control-playlist" :options="playlistOptions" :disabled="locked"
                            :label="$t('views.session_control.select_playlist')" :nullLabel="$t('views.session_control.no_playlist')" :placeholder="$t('views.session_control.placeholder_choose')" />
        </div>
        <div class="desk-pick">
          <BaseSearchSelect v-model="selectedGroup" input-id="control-group" :options="groupOptions" :disabled="locked"
                            :label="$t('views.session_control.select_group')" :nullLabel="$t('views.session_control.no_hotkeys')" :placeholder="$t('views.session_control.placeholder_choose')" />
        </div>
      </header>

      <section ref="presentationContainer" class="desk-stage presentation-container" :class="{ 'is-fullscreen': isFullscreen, 'is-run': isRunning || isCompleted }"
               :aria-label="$t('views.session_control.stage')">
        <div ref="stageHome" class="stage-home">
          <div ref="stageHost" class="stage-host">
            <StimulusStage v-if="isRunning" ref="stage" :item="currentItem" :index="currentIndex" :blank="isBlackscreenActive" :photodiode="showPhotodiode"
                           @playing="onMediaPlaying" @ended="onMediaElementEnded" @failed="onMediaFailed" />
            <p v-else-if="participant.isOpen.value" class="participant-wait" data-testid="participant-wait">
              {{ isCompleted ? $t('views.session_control.participant_done') : $t('views.session_control.participant_wait') }}
            </p>
          </div>
        </div>

        <div class="stage-tools">
          <button v-if="!locked || participant.isOpen.value" type="button" class="stage-btn" :aria-pressed="participant.isOpen.value" :disabled="locked" :title="$t('views.session_control.participant_hint')"
                  data-testid="participant-toggle" @click="toggleParticipant">
            <AppIcon name="user" /> {{ participant.isOpen.value ? $t('views.session_control.participant_open') : $t('views.session_control.participant') }}
          </button>
          <button v-if="!participant.isOpen.value" type="button" class="stage-btn btn-fullscreen" @click="toggleFullscreen">
            <AppIcon :name="isFullscreen ? 'x' : 'expand'" /> {{ isFullscreen ? $t('views.session_control.btn_exit_fullscreen') : $t('views.session_control.btn_fullscreen') }}
          </button>
        </div>

        <template v-if="isCompleted">
          <div class="stage-center complete-message">
            <h2>{{ $t('views.session_control.session_completed') }}</h2>
            <p>{{ linkedSubject ? $t('views.session_control.completed_session', { subject: linkedSubject }) : $t('views.session_control.completed_test') }}</p>
            <button v-if="route.query.from === 'runner' && linkedSessionId" type="button" class="btn-primary" :disabled="saving" @click="backToSession">{{ $t('views.session_control.back_to_session') }} <AppIcon name="arrowRight" /></button>
          </div>
        </template>

        <template v-else-if="!isRunning">
          <div v-if="activePlaylistItems.length" class="stage-preview" :class="{ 'is-dim': openChecks }" aria-hidden="true">
            <img v-if="activePlaylistItems[0].type === 'IMAGE'" :src="activePlaylistItems[0].file" alt="" />
            <p v-else-if="activePlaylistItems[0].type === 'CUSTOM'">{{ activePlaylistItems[0].description }}</p>
            <AppIcon v-else :name="activePlaylistItems[0].type === 'AUDIO' ? 'music' : 'film'" :size="64" />
          </div>
          <PreflightCard class="stage-check" :class="{ 'is-corner': !openChecks }" data-tour="control-preflight" :checks="preflightChecks" @go="goTo" />
          <button v-if="isFullscreen" type="button" class="btn btn-primary btn-next" :disabled="!canStart" data-testid="stage-start" @click="startEngine"><AppIcon name="play" filled :size="18" /> {{ $t('actions.start') }}</button>
        </template>

        <div v-else-if="participant.isOpen.value" class="stage-center stage-mirror" data-testid="stage-mirror">
          <img v-if="shownItem?.type === 'IMAGE' && !isBlackscreenActive" :src="shownItem.file" alt="" />
          <p v-else-if="shownItem?.type === 'CUSTOM' && !isBlackscreenActive">{{ shownItem.description }}</p>
          <AppIcon v-else-if="!isBlackscreenActive" :name="shownItem?.type === 'AUDIO' ? 'music' : 'film'" :size="64" />
          <span class="stage-note" :class="{ 'is-bad': participant.hidden.value }">
            {{ participant.hidden.value ? $t('views.session_control.participant_hidden') : $t('views.session_control.participant_shows', { name: shownItem?.name || '' }) }}
          </span>
        </div>

        <button v-if="isRunning && (isBlackscreenActive || needsManualNext)" type="button" class="btn btn-primary btn-next" :disabled="isManualTransitioning || isPaused" @click="onManualNext">
          {{ isManualTransitioning ? $t('views.session_control.transitioning') : $t('views.session_control.next_stimulus') }} <AppIcon v-if="!isManualTransitioning" name="arrowRight" />
        </button>
      </section>
      <p v-if="participant.blocked.value" class="note note-warning m-0" role="alert">{{ $t('views.session_control.participant_blocked') }}</p>

      <StimulusStrip v-if="activePlaylistItems.length" :items="playlistPreviewData.items" :codes="startCodes" :progress="progress" :paused="isPaused || isBlackscreenActive" />

      <footer class="desk-bar control-buttons" data-tour="control-bar">
        <button v-if="isRunning" type="button" class="btn btn-danger" @click="stopEngine"><AppIcon name="stop" filled :size="18" /> {{ $t('actions.stop') }}</button>
        <button v-else-if="isCompleted" type="button" class="btn btn-primary btn-reset" :disabled="finishing" @click="resetSession">{{ $t('views.session_control.btn_again') }}</button>
        <button v-else type="button" class="btn btn-primary" :disabled="!canStart" @click="startEngine">
          <AppIcon name="play" filled :size="18" /> {{ $t('actions.start') }}
        </button>
        <button v-if="isRunning && configPauseEnabled" type="button" class="btn btn-secondary btn-pause" @click="togglePause">
          <AppIcon :name="isPaused ? 'play' : 'pause'" :size="18" /> {{ isPaused ? $t('actions.resume') : $t('actions.pause') }}
        </button>
        <span class="desk-time" data-testid="control-time">{{ formatElapsed(sessionDuration) }} <small v-if="activePlaylistItems.length">/ {{ totalTime }}</small></span>
        <span class="desk-say" data-testid="control-say">{{ sentence }}</span>
        <span class="desk-state" :class="`is-${barState.tone}`" role="status" :title="barState.title" data-testid="control-state">
          <AppIcon :name="barState.icon" /> {{ barState.text }}
        </span>
      </footer>
    </div>

    <PanelDock ref="dock" name="presentation" :panels="panels" :defaults="['record']">
      <template #record>
        <RecordingPlanCard
          ref="planCard"
          :session-id="linkedSessionId"
          :participant="linkedSubject"
          :task="selectedPlaylistName"
          :test-code="roleStart ? getTriggerChar(roleStart) : '1'"
          :locked="locked"
          :log-busy="finishing || unsyncedCount > 0"
          @pulse="pulsePlan = $event"
          @problem="addLog($event, true)"
        />
      </template>
      <template #signals><LiveSignalsPanel /></template>
      <template #markers>
        <p v-if="!selectedGroup" class="hint">{{ $t('views.session_control.markers_need_group') }}</p>
        <template v-else>
          <TriggerRolesCard
            data-tour="control-roles"
            v-model:role-start="roleStart"
            v-model:role-end="roleEnd"
            v-model:role-trans-start="roleTransStart"
            v-model:role-trans-end="roleTransEnd"
            v-model:role-pause-start="rolePauseStart"
            v-model:role-pause-end="rolePauseEnd"
            :options="triggerDefOptions"
            :show-transition-roles="configAutoTransition && !configBlackscreen"
            :show-pause-roles="configPauseEnabled"
            :locked="locked"
          />
          <HotkeysCard v-model:enabled="hotkeysEnabled" :hotkeys="activeHotkeys" />
        </template>
      </template>
      <template #options>
        <div v-if="plannedFlow" class="planned-flow" :class="{ 'is-changed': flowDiffers }" data-testid="control-flow">
          <p>{{ $t(flowDiffers ? 'presentation_flow.differs' : 'presentation_flow.planned') }}</p>
          <button v-if="!flowOpen" type="button" class="btn-secondary btn-sm" :disabled="locked" data-testid="control-flow-change" @click="flowOpen = true">{{ $t('presentation_flow.change') }}</button>
          <button v-else type="button" class="btn-secondary btn-sm" :disabled="locked" data-testid="control-flow-back" @click="takePlannedFlow">{{ $t('presentation_flow.back') }}</button>
        </div>
        <PresentationOptions v-model="flow" :locked="locked || (!!plannedFlow && !flowOpen)" />
      </template>
      <template #schedule>
        <PlaylistPreviewCard v-if="activePlaylistItems.length" :schedule="playlistPreviewData" :show-transitions="configAutoTransition && !configBlackscreen" />
        <p v-else class="hint">{{ $t('views.session_control.preflight_playlist_todo') }}</p>
      </template>
      <template #log>
        <TriggerLogTerminal
          class="log-terminal" data-tour="control-log"
          :logs="logs"
          :running="isRunning || finishing"
          :sync="{ linked: !!runId, unsynced: unsyncedCount, error: syncError }"
          @export-txt="exportLog"
          @export-csv="exportCsv"
          @clear="clearLog"
        />
      </template>
    </PanelDock>
  </div>
</template>

<script setup>
import { ref, computed, onBeforeUnmount, onMounted, onUnmounted, watch, nextTick } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import api from '@/services/api'
import { connectEngineWS, disconnectEngineWS, sendWSTrigger, engineConnection, engineInfo, nowEpochMs } from '@/services/engineApi'
import { useFormatters } from '@/composables/useFormatters'
import { usePresentationRun } from '@/composables/usePresentationRun'
import { holdAwake, releaseAwake } from '@/composables/useIdleLogout'
import { buildPlaylistSchedule, formatClock, buildLogCsv, buildLogTxt, triggerStatusText, stimulusStartCode, findTriggerCodeConflicts } from '@/utils/presentation'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import PanelDock from '@/components/ui/PanelDock.vue'
import PresentationOptions from '@/components/domain/presentation/PresentationOptions.vue'
import StimulusStage from '@/components/domain/presentation/StimulusStage.vue'
import StimulusStrip from '@/components/domain/presentation/StimulusStrip.vue'
import LiveSignalsPanel from '@/components/domain/signals/LiveSignalsPanel.vue'
import PlaylistPreviewCard from '@/components/domain/presentation/PlaylistPreviewCard.vue'
import TriggerRolesCard from '@/components/domain/presentation/TriggerRolesCard.vue'
import HotkeysCard from '@/components/domain/presentation/HotkeysCard.vue'
import PreflightCard from '@/components/domain/presentation/PreflightCard.vue'
import TriggerLogTerminal from '@/components/domain/presentation/TriggerLogTerminal.vue'
import RecordingPlanCard from '@/components/domain/presentation/RecordingPlanCard.vue'
import { pulseCheck } from '@/utils/recordingPlan'
import { formatElapsed } from '@/utils/biosignal'
import { choosePlanned, emptyFlow, flowOf, isSameFlow, mixedOrder } from '@/utils/presentationFlow'
import { randomInt } from '@/utils/random'
import { preflightState } from '@/utils/preflight'
import { loadChoice, saveChoice } from '@/utils/desk'
import { useAuth } from '@/composables/useAuth'
import { useStageWindow } from '@/composables/useStageWindow'
import { useUnsaved } from '@/composables/useUnsaved'
import { fileStamp } from '@/utils/dates'
import { canOpenMedia } from '@/utils/media'
import { downloadText } from '@/utils/files'

const MEDIA_TYPES = ['IMAGE', 'VIDEO', 'AUDIO']
const MEDIA_START_MS = 3000

const { t } = useI18n()
const auth = useAuth()
const route = useRoute()
const router = useRouter()
const { formatDuration, formatDate } = useFormatters()

const playlists = ref([])
const triggerGroups = ref([])
const triggerDefinitions = ref([])
const hotkeyMappings = ref([])
const allStimuli = ref([])
const sessions = ref([])
const playlistCategories = ref([])
const triggerGroupCategories = ref([])
const withCategory = (list, categories) => list.map(item => ({ ...item, also: categories.find(c => c.id === item.category)?.name || '' }))
const playlistOptions = computed(() => withCategory(playlists.value, playlistCategories.value))
const groupOptions = computed(() => withCategory(triggerGroups.value, triggerGroupCategories.value))

const linkedSessionId = ref(route.query.sessionId ? Number(route.query.sessionId) : null)
const selectedPlaylist = ref(null)
const selectedGroup = ref(null)
const plan = ref(null)
const planState = ref('ready')
const suggested = ref(null)
const filled = { playlist: null, group: null }
const nameIn = (list, id) => list.value.find(entry => entry.id === id)?.name || ''
const askedPlace = ref({ component: Number(route.query.component) || null, repeat: Number(route.query.repeat) || 0 })
const plannedEntry = computed(() => choosePlanned(plan.value?.planned || [], { playlist: selectedPlaylist.value, ...askedPlace.value }))
const plannedNow = computed(() => (plannedEntry.value?.playlist === selectedPlaylist.value ? plannedEntry.value : null))
const otherPlaylist = computed(() => (plannedEntry.value && selectedPlaylist.value && plannedEntry.value.playlist !== selectedPlaylist.value ? nameIn(playlists, plannedEntry.value.playlist) : ''))
const otherGroup = computed(() => (plannedEntry.value?.trigger_group && !otherPlaylist.value && selectedGroup.value && plannedEntry.value.trigger_group !== selectedGroup.value ? nameIn(triggerGroups, plannedEntry.value.trigger_group) : ''))
const fill = (target, key, list, id) => {
  if (!id || !list.value.some(entry => entry.id === id)) return
  if (target.value && target.value !== filled[key]) return
  target.value = id
  filled[key] = id
}
const loadPlan = async () => {
  plan.value = null
  suggested.value = null
  const id = linkedSessionId.value
  planState.value = id ? 'loading' : 'ready'
  if (!id) return
  try {
    const { data } = await api.get(`sessions/${id}/presentation/`, { silentErrors: true })
    if (id !== linkedSessionId.value) return
    plan.value = data
    planState.value = 'ready'
  } catch {
    if (id === linkedSessionId.value) planState.value = 'failed'
    return
  }
  if (locked.value || (askedPlace.value.next && plan.value.planned.every(entry => entry.shown))) return
  const wanted = choosePlanned(plan.value.planned, askedPlace.value) || plan.value.last
  if (!wanted) return
  if (!plan.value.planned.length) suggested.value = wanted.playlist
  fill(selectedGroup, 'group', triggerGroups, wanted.trigger_group)
  fill(selectedPlaylist, 'playlist', playlists, wanted.playlist)
}
const backToSession = () => {
  const { scope, page } = route.query
  router.push({ path: '/sessions/runner', query: { sessionId: linkedSessionId.value, ...(scope && { scope }), ...(page && { page }) } })
}
const hotkeysEnabled = ref(false)
const flow = ref(emptyFlow())
const flowOpen = ref(false)
const transitionTime = computed(() => flow.value.transitionTimeS)
const configPhotodiode = computed(() => flow.value.photodiode)
const configBlackscreen = computed(() => flow.value.blackscreen)
const configPauseEnabled = computed(() => flow.value.pauseEnabled)
const configAutoTransition = computed(() => flow.value.autoTransition)
const plannedFlow = computed(() => plannedNow.value?.flow || null)
const flowDiffers = computed(() => !!plannedFlow.value && !isSameFlow(plannedFlow.value, flow.value))
const takePlannedFlow = () => {
  flow.value = flowOf(plannedFlow.value)
  flowOpen.value = false
}
watch(plannedFlow, (now, before) => { if (now || before) takePlannedFlow() })
const testOrder = randomInt(1e9)
const orderSeed = computed(() => (linkedSessionId.value
  ? [linkedSessionId.value, selectedPlaylist.value, plannedNow.value?.component_id || 0, plannedNow.value?.repeat || 0].join(':')
  : `test:${testOrder}`))

const roleStart = ref(null)
const roleEnd = ref(null)
const roleTransStart = ref(null)
const roleTransEnd = ref(null)
const rolePauseStart = ref(null)
const rolePauseEnd = ref(null)

watch(selectedGroup, () => {
  const last = loadChoice('marker-roles', selectedGroup.value) || {}
  const defaults = triggerGroups.value.find(g => g.id === selectedGroup.value)?.default_roles || {}
  const offered = triggerDefOptions.value.map(option => option.id)
  const role = (name) => defaults[name] ?? (offered.includes(last[name]) ? last[name] : null)
  roleStart.value = role('start'); roleEnd.value = role('end')
  roleTransStart.value = role('transition_start'); roleTransEnd.value = role('transition_end')
  rolePauseStart.value = role('pause_start'); rolePauseEnd.value = role('pause_end')
})

const isRunning = ref(false)
watch(isRunning, (running) => (running ? holdAwake('presentation') : releaseAwake('presentation')))
onUnmounted(() => releaseAwake('presentation'))
const isStarting = ref(false)
const locked = computed(() => isRunning.value || isStarting.value)
const isPaused = ref(false)
const isCompleted = ref(false)
const logs = ref([])
const sessionDuration = ref(0)
let timerInterval = null
let runStartPerf = 0

const triggerProblems = ref(0)
let logErrorReported = false

const { runId, syncError, unsyncedCount, finishing, saving, tagEntry, markChanged, startRun, finishRun, resetRun } = usePresentationRun(logs)
useUnsaved(() => isRunning.value || (saving.value && !!syncError.value), { text: t('views.session_control.leave_confirm') })

const presentationContainer = ref(null)
const stageHome = ref(null)
const stageHost = ref(null)
const stage = ref(null)
const mediaEl = computed(() => stage.value?.media ?? null)
const isFullscreen = ref(false)

const currentIndex = ref(0)
const needsManualNext = ref(false)
const isManualTransitioning = ref(false)
const isBlackscreenActive = ref(false)
const showPhotodiode = ref(false)
const progress = ref(null)

const preloadedMedia = ref(false)
const preloadTotal = ref(0)
const preloadLoaded = ref(0)
const preloadFailed = ref([])
let preloadRound = 0
const mediaProblem = ref('')

let activeTimer = null
let lastFrameTime = 0
let stimulusStartTime = 0
let manualTransitionStartTime = 0

let hasSentTransEnd = false
let hasSentTransStart = false
let hasMediaStarted = false
let stimulusEnded = false
let stimulusToken = 0

const isEngineConnected = computed(() => engineConnection.value === 'connected')

const planCard = ref(null)
const pulsePlan = ref({ wanted: false, live: false })
const pulseState = computed(() => pulseCheck({ ...pulsePlan.value, sessionId: linkedSessionId.value }, t))
const linkedSubject = computed(() => sessions.value.find(s => s.id === linkedSessionId.value)?.subject_identifier || '')
const selectedPlaylistName = computed(() => playlists.value.find(p => p.id === selectedPlaylist.value)?.name || '')

const sessionOptions = computed(() => sessions.value.map(s => ({
  id: s.id,
  event: s.event,
  name: [s.subject_identifier, s.event_name, s.event_group_name, s.page_group_name, formatDate(s.start_datetime)]
    .filter(Boolean).join(' · ')
})))

const triggerDefOptions = computed(() => {
  if (!selectedGroup.value) return []
  const group = triggerGroups.value.find(g => g.id === selectedGroup.value)
  let validIds = group && group.triggers && group.triggers.length > 0
                 ? group.triggers
                 : hotkeyMappings.value.filter(m => m.group === selectedGroup.value).map(m => m.definition)

  return triggerDefinitions.value
    .filter(td => validIds.includes(td.id))
    .map(td => ({ id: td.id, name: `${td.name} (${td.trigger_character})` }))
})

const activeHotkeys = computed(() => {
  if (!selectedGroup.value) return []
  const groupMappings = hotkeyMappings.value.filter(m => m.group === selectedGroup.value)
  const usedRoles = [roleStart.value, roleEnd.value, roleTransStart.value, roleTransEnd.value, rolePauseStart.value, rolePauseEnd.value].filter(Boolean)

  return groupMappings
    .filter(mapping => !usedRoles.includes(mapping.definition))
    .map(mapping => {
      const def = triggerDefinitions.value.find(d => d.id === mapping.definition)
      return { ...mapping, triggerName: def ? def.name : t('common.unknown'), triggerChar: def ? def.trigger_character : '?' }
    })
})

const getTriggerChar = (id) => {
  const tDef = triggerDefinitions.value.find(d => d.id === id)
  return tDef ? tDef.trigger_character : '0'
}

const activePlaylistItems = computed(() => {
  if (!selectedPlaylist.value) return []
  const playlist = playlists.value.find(p => p.id === selectedPlaylist.value)
  if (!playlist || !playlist.stimuli) return []
  const items = playlist.stimuli.map(id => allStimuli.value.find(s => s.id === id)).filter(Boolean)
  return flow.value.shuffle ? mixedOrder(items, orderSeed.value) : items
})

const currentItem = computed(() => {
  if (currentIndex.value >= 0 && currentIndex.value < activePlaylistItems.value.length) {
    return activePlaylistItems.value[currentIndex.value]
  }
  return null
})

const isTimedMedia = (item) => item && (item.type === 'VIDEO' || item.type === 'AUDIO')

const playlistPreviewData = computed(() => buildPlaylistSchedule(
  activePlaylistItems.value,
  { autoTransition: configAutoTransition.value, blackscreen: configBlackscreen.value, transitionTime: transitionTime.value },
  formatDuration,
  { dependsOnClick: t('views.session_control.depends_on_click'), manual: t('views.session_control.manual') }
))

const totalTime = computed(() => {
  const items = playlistPreviewData.value.items
  return `${formatElapsed(items.reduce((sum, item) => sum + (Number(item.duration) || 0), 0))}${items.some(item => item.isUntimed) ? ' +' : ''}`
})

const areTriggersAssigned = computed(() => {
  const requiresTrans = configAutoTransition.value && !configBlackscreen.value

  const baseAssigned = requiresTrans
    ? (!!roleStart.value && !!roleEnd.value && !!roleTransStart.value && !!roleTransEnd.value)
    : (!!roleStart.value && !!roleEnd.value)

  return configPauseEnabled.value ? (baseAssigned && !!rolePauseStart.value && !!rolePauseEnd.value) : baseAssigned
})

const isReadyToStart = computed(() => {
  return selectedPlaylist.value && selectedGroup.value && areTriggersAssigned.value && isEngineConnected.value
    && pulseState.value?.ok !== false && planState.value === 'ready' && !preloadFailed.value.length
})
const canStart = computed(() => !!isReadyToStart.value && preloadedMedia.value && !isStarting.value && !finishing.value)

const triggerCodeConflicts = computed(() => {
  const others = {
    [t('views.session_control.role_end')]: roleEnd.value ? getTriggerChar(roleEnd.value) : null,
    [t('views.session_control.role_trans_start')]: roleTransStart.value ? getTriggerChar(roleTransStart.value) : null,
    [t('views.session_control.role_trans_end')]: roleTransEnd.value ? getTriggerChar(roleTransEnd.value) : null,
    [t('views.session_control.role_pause_start')]: rolePauseStart.value ? getTriggerChar(rolePauseStart.value) : null,
    [t('views.session_control.role_pause_end')]: rolePauseEnd.value ? getTriggerChar(rolePauseEnd.value) : null,
  }
  activeHotkeys.value.forEach(h => { others[`${h.triggerName} (${h.key_code})`] = h.triggerChar })
  return findTriggerCodeConflicts(activePlaylistItems.value, others)
})

const preflightChecks = computed(() => [
  {
    key: 'playlist', go: '#control-playlist', ok: !!selectedPlaylist.value, todo: true, warn: !!otherPlaylist.value,
    label: otherPlaylist.value
      ? t('views.session_control.preflight_playlist_other', { name: otherPlaylist.value })
      : t(`views.session_control.preflight_playlist${selectedPlaylist.value ? '' : '_todo'}`),
    hint: suggested.value && suggested.value === selectedPlaylist.value ? t('views.session_control.suggested_last')
      : (plan.value?.planned.length > 1 && plannedNow.value?.name) || null
  },
  ...(plannedFlow.value ? [{ key: 'flow', go: 'options', ok: true, warn: flowDiffers.value, label: t(`presentation_flow.check${flowDiffers.value ? '_differs' : ''}`) }] : []),
  {
    key: 'group', go: '#control-group', ok: !!selectedGroup.value, todo: true, warn: !!otherGroup.value,
    label: otherGroup.value
      ? t('views.session_control.preflight_group_other', { name: otherGroup.value })
      : t(`views.session_control.preflight_group${selectedGroup.value ? '' : '_todo'}`)
  },
  ...(selectedGroup.value ? [{ key: 'roles', go: 'markers', ok: areTriggersAssigned.value, todo: true, label: t(`views.session_control.preflight_roles${areTriggersAssigned.value ? '' : '_todo'}`) }] : []),
  ...(selectedPlaylist.value
    ? [preloadFailed.value.length
        ? { key: 'media', ok: false, go: 'media', label: t('views.session_control.preflight_media_failed', { names: preloadFailed.value.map(item => item.name).join(', ') }), hint: t('views.session_control.preflight_again') }
        : { key: 'media', ok: preloadedMedia.value, waiting: !preloadedMedia.value, label: t('views.session_control.preflight_media', { loaded: preloadLoaded.value, total: preloadTotal.value }) }]
    : []),
  {
    key: 'engine', ok: isEngineConnected.value, waiting: engineConnection.value === 'connecting',
    warn: isEngineConnected.value && !!engineInfo.value.udp?.error,
    label: isEngineConnected.value
      ? t('views.session_control.preflight_engine')
      : t(engineConnection.value === 'connecting' ? 'views.session_control.engine_connecting' : 'views.session_control.preflight_engine_missing'),
    hint: engineInfo.value.udpTarget ? t('views.session_control.engine_target', { target: engineInfo.value.udpTarget }) : null
  },
  ...(pulseState.value ? [{ ...pulseState.value, go: linkedSessionId.value ? 'record' : '#control-session' }] : []),
  {
    key: 'codes', go: 'markers', ok: true, warn: triggerCodeConflicts.value.length > 0,
    label: triggerCodeConflicts.value.length
      ? t('views.session_control.preflight_codes_conflict', { count: triggerCodeConflicts.value.length })
      : t('views.session_control.preflight_codes_ok'),
    hint: triggerCodeConflicts.value.map(c => `${c.stimulus}: ${c.code} = ${c.usedBy}`).join(' · ') || null
  },
  planState.value === 'failed'
    ? { key: 'session', go: 'plan', ok: false, label: t('views.session_control.preflight_plan_failed'), hint: t('views.session_control.preflight_again') }
    : {
        key: 'session', go: '#control-session', ok: planState.value === 'ready', waiting: planState.value === 'loading', warn: !linkedSessionId.value,
        label: linkedSessionId.value ? t('views.session_control.preflight_session') : t('views.session_control.preflight_no_session')
      },
  ...(linkedSessionId.value && !isFullscreen.value && !participant.isOpen.value
    ? [{ key: 'view', go: 'fullscreen', ok: true, warn: true, label: t('views.session_control.preflight_view'), hint: t('views.session_control.preflight_view_hint') }]
    : [])
])

const openChecks = computed(() => preflightChecks.value.filter(check => !['ok', 'warn'].includes(preflightState(check))).length)
const startCodes = computed(() => (selectedGroup.value && roleStart.value
  ? activePlaylistItems.value.map(item => stimulusStartCode(item, getTriggerChar(roleStart.value)))
  : []))

const dock = ref(null)
const signalsOffered = computed(() => !auth.isHidden('/sessions/devices') && auth.canOpen('/sessions/devices'))
const panels = computed(() => [
  { id: 'record', icon: 'record', label: t('desk.record'), keep: true },
  ...(signalsOffered.value ? [{ id: 'signals', icon: 'pulse', label: t('desk.signals') }] : []),
  { id: 'markers', icon: 'flag', label: t('desk.markers') },
  { id: 'options', icon: 'sliders', label: t('desk.options') },
  { id: 'schedule', icon: 'list', label: t('desk.schedule') },
  { id: 'log', icon: 'text', label: t('desk.log'), dot: triggerProblems.value > 0 || syncError.value ? 'error' : '' }
])
const actions = { fullscreen: () => toggleFullscreen(), media: () => preloadMedia(), plan: () => loadPlan() }
const goTo = (target) => {
  if (actions[target]) actions[target]()
  else if (target.startsWith('#')) setTimeout(() => document.querySelector(target)?.focus(), 0)
  else dock.value?.show(target)
}

const shownItem = computed(() => activePlaylistItems.value[progress.value?.index ?? currentIndex.value] || null)

const sentence = computed(() => {
  const items = activePlaylistItems.value
  if (isCompleted.value) return engineInfo.value.udpTarget ? t('views.session_control.say_stop_recorder') : ''
  if (!items.length) return t('views.session_control.say_choose')
  if (!isRunning.value) return t('views.session_control.say_ready', { n: items.length, name: items[0].name }, items.length)
  const next = items[(progress.value?.index ?? currentIndex.value) + 1]?.name
  if (isBlackscreenActive.value) return t('views.session_control.say_hold', { next: next || '' })
  const now = t(isPaused.value ? 'views.session_control.say_paused' : 'views.session_control.say_now', { name: shownItem.value?.name || '' })
  return `${now} ${next ? t('views.session_control.say_next', { name: next }) : t('views.session_control.say_last')}`
})

const barState = computed(() => {
  const roundTrip = engineInfo.value.lastRoundTripMs
  const title = isEngineConnected.value && roundTrip != null ? t('views.session_control.round_trip', { ms: roundTrip.toFixed(1) }) : ''
  if (triggerProblems.value > 0) return { tone: 'error', icon: 'alert', text: t('views.session_control.trigger_problems', { count: triggerProblems.value }, triggerProblems.value), title }
  if (mediaProblem.value) return { tone: 'error', icon: 'alert', text: t('views.session_control.state_media_failed', { name: mediaProblem.value }), title: '' }
  if (syncError.value && (saving.value || (isRunning.value && runId.value))) return { tone: 'error', icon: 'alert', text: t('views.session_control.state_retrying'), title: syncError.value }
  if (isCompleted.value) {
    if (syncError.value) return { tone: 'error', icon: 'alert', text: t('views.session_control.log_sync_error', { error: syncError.value }), title: '' }
    if (!runId.value) return { tone: 'warn', icon: 'alert', text: t('views.session_control.state_not_saved'), title: '' }
    return saving.value || unsyncedCount.value
      ? { tone: 'idle', icon: 'refresh', text: t('views.session_control.state_saving'), title: '' }
      : { tone: 'ok', icon: 'check', text: t('views.session_control.state_saved'), title: '' }
  }
  if (!isEngineConnected.value) {
    const connecting = engineConnection.value === 'connecting'
    return { tone: connecting ? 'idle' : 'error', icon: connecting ? 'refresh' : 'alert', text: engineConnectionLabel.value, title }
  }
  if (isRunning.value && !runId.value) return { tone: 'warn', icon: 'alert', text: t('views.session_control.state_no_run'), title }
  if (isRunning.value && logs.value.some(log => log.status === 'confirmed')) return { tone: 'ok', icon: 'check', text: t('views.session_control.state_markers_ok'), title }
  return { tone: 'ok', icon: 'check', text: engineConnectionLabel.value, title }
})

const engineConnectionLabel = computed(() => t(`views.session_control.engine_${engineConnection.value}`))

const loadDjangoData = async () => {
  try {
    const [resPlaylists, resGroups, resDefs, resHotkeys, resStimuli, resSessions, resPlCats, resTgCats] = await Promise.all([
      api.get('playlists/'), api.get('triggers/groups/'), api.get('triggers/definitions/'),
      api.get('triggers/hotkeys/'), api.get('stimuli/'), api.get('sessions/'),
      api.get('category/playlist/'), api.get('category/trigger-group/')
    ])
    playlists.value = resPlaylists.data; triggerGroups.value = resGroups.data;
    triggerDefinitions.value = resDefs.data; hotkeyMappings.value = resHotkeys.data;
    allStimuli.value = resStimuli.data; sessions.value = resSessions.data
    playlistCategories.value = resPlCats.data; triggerGroupCategories.value = resTgCats.data
    await loadPlan()
    watch(linkedSessionId, loadPlan)
  } catch (error) {
    console.error(error)
  }
}

const rightNow = () => ({ epochMs: nowEpochMs(), perf: performance.now() })
const addLog = (msg, isWarning = false, extra = {}, { epochMs, perf } = rightNow()) => {
  logs.value.unshift({
    time: formatClock(epochMs),
    iso: new Date(epochMs).toISOString(),
    runElapsedS: runStartPerf ? (perf - runStartPerf) / 1000 : null,
    sessionDur: formatDuration(sessionDuration.value),
    msg, isWarning,
    kind: 'event', code: null, status: null, roundTripMs: null, engineWallNs: null, lslTime: null, error: null,
    ...tagEntry(),
    ...extra
  })
  return logs.value[0]
}

const clearLog = () => { logs.value = [] }

const statusText = (log) => triggerStatusText(log, t)

const exportFileBase = () => {
  const playlistName = playlists.value.find(p => p.id === selectedPlaylist.value)?.name || t('common.unknown')
  return { playlistName, fileBase: `EEG_Log_${fileStamp()}_${playlistName.replace(/\s+/g, '_')}` }
}

const exportLog = () => {
  if (logs.value.length === 0) return
  const { playlistName, fileBase } = exportFileBase()
  downloadText(buildLogTxt(logs.value, { playlistName, udpTarget: engineInfo.value.udpTarget, statusText }), `${fileBase}.txt`, 'text/plain')
}

const exportCsv = () => {
  if (logs.value.length === 0) return
  downloadText(buildLogCsv(logs.value), `${exportFileBase().fileBase}.csv`, 'text/csv')
}

watch(selectedPlaylist, () => {
  preloadRound++
  preloadedMedia.value = false
  preloadTotal.value = 0
  preloadLoaded.value = 0
  preloadFailed.value = []
  if (selectedPlaylist.value) preloadMedia()
  if (selectedPlaylist.value && !selectedGroup.value) {
    const last = loadChoice('marker-groups', selectedPlaylist.value)
    if (triggerGroups.value.some(group => group.id === last)) selectedGroup.value = last
    else if (triggerGroups.value.length === 1) selectedGroup.value = triggerGroups.value[0].id
  }
})

const preloadMedia = () => {
  const round = ++preloadRound
  const items = [...new Map(activePlaylistItems.value.filter(item => MEDIA_TYPES.includes(item.type)).map(item => [item.id, item])).values()]
  preloadTotal.value = items.length
  preloadLoaded.value = 0
  preloadFailed.value = []
  preloadedMedia.value = !items.length

  items.forEach(async item => {
    const works = !!item.file && await canOpenMedia(item.file, item.type)
    if (round !== preloadRound) return
    if (works) preloadLoaded.value++
    else preloadFailed.value.push(item)
    preloadedMedia.value = preloadLoaded.value + preloadFailed.value.length === items.length
  })
}

const toggleFullscreen = () => {
  if (!document.fullscreenElement) {
    presentationContainer.value?.requestFullscreen().catch(err => addLog(`Fullscreen Error: ${err.message}`, true))
  } else { document.exitFullscreen() }
}
const participant = useStageWindow({
  home: stageHome,
  host: stageHost,
  title: () => t('views.session_control.participant'),
  onKeydown: (event) => handleKeydown(event),
  beforeMove: () => (isRunning.value && mediaEl.value ? mediaEl.value.currentTime : null),
  afterMove: (seconds) => {
    const media = mediaEl.value
    if (seconds === null || !media) return
    const resume = () => {
      media.currentTime = seconds
      if (!isPaused.value) media.play()?.catch(() => {})
    }
    if (media.readyState >= 1 && media.currentTime > 0) resume()
    else media.addEventListener('loadedmetadata', resume, { once: true })
  },
  onLost: () => { if (isRunning.value) addLog(t('views.session_control.log_participant_closed'), true) },
  onHidden: (hidden) => { if (hidden && isRunning.value) addLog(t('views.session_control.log_participant_hidden'), true) }
})
const toggleParticipant = () => (participant.isOpen.value ? participant.close() : participant.open())

const handleFullscreenChange = () => { isFullscreen.value = !!document.fullscreenElement }

const startGlobalTimer = () => {
  clearInterval(timerInterval); timerInterval = setInterval(() => { sessionDuration.value++ }, 1000)
}

const sendFormattedTrigger = (code, descMsg) => {
  const sentAt = rightNow()
  const sending = sendWSTrigger(code, descMsg, { session_id: linkedSessionId.value, run_id: runId.value })
  const entry = addLog(t('views.session_control.log_trigger_sent', { code, desc: descMsg }), false, {
    kind: 'trigger', code, status: 'pending'
  }, sentAt)

  sending.then(result => {
    entry.roundTripMs = result.roundTripMs
    entry.engineWallNs = result.engineWallNs ?? null
    entry.lslTime = result.lslTime ?? null
    entry.error = result.error
    if (result.logError && !logErrorReported) {
      logErrorReported = true
      addLog(`Engine: ${result.logError}`, true)
    }
    if (result.ok) {
      entry.status = 'confirmed'
    } else {
      entry.status = !result.sent ? 'not_sent' : (result.acked ? 'udp_failed' : 'unconfirmed')
      entry.isWarning = true
      if (isRunning.value) triggerProblems.value++
    }
    markChanged(entry)
  })
}

const afterNextPaint = () => new Promise(resolve => participant.frame(() => participant.frame(resolve)))

const flashPhotodiode = () => {
  if (!configPhotodiode.value) return
  showPhotodiode.value = true
  participant.later(() => { showPhotodiode.value = false }, 100)
}

const triggerStimulusStart = (item, photodiodeAlreadyShown = false) => {
  const startCode = stimulusStartCode(item, getTriggerChar(roleStart.value))
  sendFormattedTrigger(startCode, `Start: ${item.name}`)
  if (!photodiodeAlreadyShown) flashPhotodiode()
  startPlaybackTimer(item)
  const token = stimulusToken
  setTimeout(() => {
    if (token === stimulusToken && isRunning.value) progress.value = { index: currentIndex.value, key: token, seconds: Number(item.duration) || 0 }
  }, 60)
}

const isUntimedItem = (item) => !item.duration || item.duration <= 0

const onMediaFailed = () => {
  if (!isRunning.value || mediaProblem.value || stimulusEnded) return
  mediaProblem.value = currentItem.value.name
  needsManualNext.value = true
  addLog(t(`views.session_control.${hasMediaStarted ? 'log_media_broke' : 'log_media_failed'}`, { name: currentItem.value.name }), true)
}
const expectMedia = (token) => participant.later(() => {
  if (token !== stimulusToken || !isRunning.value || hasMediaStarted) return
  if (isPaused.value) expectMedia(token)
  else onMediaFailed()
}, MEDIA_START_MS)

const onMediaPlaying = () => {
  if (!hasMediaStarted && isRunning.value) {
    hasMediaStarted = true
    mediaProblem.value = ''
    needsManualNext.value = isUntimedItem(currentItem.value)
    triggerStimulusStart(currentItem.value)
  }
}

const onMediaElementEnded = () => {
  const item = currentItem.value
  if (!isRunning.value || !item || stimulusEnded || needsManualNext.value) return
  const playedS = mediaEl.value ? mediaEl.value.currentTime : null
  if (playedS != null && item.duration && Math.abs(playedS - item.duration) > 0.05) {
    addLog(t('views.session_control.log_media_ended', { played: playedS.toFixed(3), planned: Number(item.duration).toFixed(3) }), true)
  }
  onMediaEnded()
}

const currentSettings = () => ({
  ...flowOf(flow.value),
  hotkeysEnabled: hotkeysEnabled.value,
  roles: {
    start: getTriggerChar(roleStart.value),
    end: getTriggerChar(roleEnd.value),
    transitionStart: roleTransStart.value ? getTriggerChar(roleTransStart.value) : null,
    transitionEnd: roleTransEnd.value ? getTriggerChar(roleTransEnd.value) : null,
    pauseStart: rolePauseStart.value ? getTriggerChar(rolePauseStart.value) : null,
    pauseEnd: rolePauseEnd.value ? getTriggerChar(rolePauseEnd.value) : null
  },
  stimuli: activePlaylistItems.value.map(s => ({ id: s.id, name: s.name, type: s.type, duration: s.duration, trigger_code: s.trigger_code || '' }))
})

const startEngine = async () => {
  if (isStarting.value) return
  isStarting.value = true
  const playlistName = playlists.value.find(p => p.id === selectedPlaylist.value)?.name || ''

  const recordings = await planCard.value.start()
  if (!recordings.ok) {
    isStarting.value = false
    addLog(t(recordings.reason === 'pulse' ? 'plan.pulse.presentation_not_started' : 'lsl.card.presentation_not_started'), true)
    return
  }

  const createdRunId = await startRun({
    session: linkedSessionId.value,
    component_id: plannedNow.value?.component_id ?? null,
    repeat: plannedNow.value?.repeat ?? 0,
    playlist: selectedPlaylist.value,
    trigger_group: selectedGroup.value,
    playlist_name: playlistName,
    settings: currentSettings(),
    udp_target: engineInfo.value.udpTarget || ''
  })
  isStarting.value = false

  saveChoice('marker-groups', selectedPlaylist.value, selectedGroup.value)
  saveChoice('marker-roles', selectedGroup.value, {
    start: roleStart.value, end: roleEnd.value, transition_start: roleTransStart.value, transition_end: roleTransEnd.value,
    pause_start: rolePauseStart.value, pause_end: rolePauseEnd.value
  })
  isRunning.value = true; isPaused.value = false; isCompleted.value = false; isBlackscreenActive.value = false
  sessionDuration.value = 0; currentIndex.value = 0; triggerProblems.value = 0; logErrorReported = false
  runStartPerf = performance.now()

  startGlobalTimer()
  addLog(t('views.session_control.log_started', { name: playlistName }))
  if (!createdRunId) addLog(t('views.session_control.log_run_not_saved'), true)
  runCurrentStimulus()
}

const runCurrentStimulus = async () => {
  if (currentIndex.value >= activePlaylistItems.value.length) { completeSession(); return }

  const item = currentItem.value
  const token = ++stimulusToken
  hasSentTransEnd = false; hasSentTransStart = false; hasMediaStarted = false; stimulusEnded = false
  isManualTransitioning.value = false; isBlackscreenActive.value = false
  mediaProblem.value = ''

  needsManualNext.value = isUntimedItem(item)

  if (isTimedMedia(item)) expectMedia(token)
  else {
    await nextTick()
    if (item.type === 'IMAGE') {
      const image = stage.value?.image
      try { await image?.decode() } catch {}
      if (image && !image.naturalWidth && isRunning.value) addLog(t('views.session_control.log_image_failed', { name: item.name }), true)
    }
    if (token !== stimulusToken || !isRunning.value) return
    if (configPhotodiode.value) showPhotodiode.value = true
    await afterNextPaint()
    if (token !== stimulusToken || !isRunning.value) return
    if (configPhotodiode.value) participant.later(() => { showPhotodiode.value = false }, 100)
    triggerStimulusStart(item, true)
  }
}

const startPlaybackTimer = (item) => {
  const durMs = (Number(item.duration) || 0) * 1000
  const transMs = (configBlackscreen.value || !configAutoTransition.value) ? 0 : (Number(transitionTime.value) * 1000)
  const isUntimed = needsManualNext.value
  const usesMediaClock = isTimedMedia(item)
  const token = stimulusToken

  const effectiveTransMs = isUntimed ? transMs : Math.min(transMs, durMs / 2)

  lastFrameTime = performance.now()
  stimulusStartTime = lastFrameTime

  const tick = (now) => {
    if (!isRunning.value || token !== stimulusToken) return
    const delta = now - lastFrameTime

    if (delta > 50 && !isPaused.value) {
      addLog(t('views.session_control.log_frame_drop', { lag: Math.round(delta) }), true)
    }

    if (isPaused.value || isBlackscreenActive.value) {
      stimulusStartTime += delta
      if (isManualTransitioning.value) manualTransitionStartTime += delta
      lastFrameTime = now; activeTimer = participant.frame(tick); return
    }

    const elapsed = (usesMediaClock && mediaEl.value)
      ? mediaEl.value.currentTime * 1000
      : now - stimulusStartTime
    lastFrameTime = now

    if (!hasSentTransEnd && effectiveTransMs > 0 && elapsed >= effectiveTransMs) {
      const code = getTriggerChar(roleTransEnd.value)
      sendFormattedTrigger(code, `Trans End: ${item.name}`)
      hasSentTransEnd = true
    }

    if (!isUntimed) {
      if (!configBlackscreen.value && !hasSentTransStart && elapsed >= (durMs - effectiveTransMs) && effectiveTransMs > 0 && currentIndex.value < activePlaylistItems.value.length - 1) {
        const code = getTriggerChar(roleTransStart.value)
        sendFormattedTrigger(code, `Trans Start Next`)
        hasSentTransStart = true
      }
      if (elapsed >= durMs) { onMediaEnded(); return }
    } else {
      if (isManualTransitioning.value && !configBlackscreen.value) {
        if ((now - manualTransitionStartTime) >= effectiveTransMs) { onMediaEnded(); return }
      }
    }

    activeTimer = participant.frame(tick)
  }
  activeTimer = participant.frame(tick)
}

const onManualNext = () => {
  if (isPaused.value) return
  if (isBlackscreenActive.value || (isTimedMedia(currentItem.value) && !hasMediaStarted)) {
    isBlackscreenActive.value = false; currentIndex.value++; runCurrentStimulus(); return
  }
  if (isManualTransitioning.value) return
  if (mediaProblem.value || configBlackscreen.value || !configAutoTransition.value) { onMediaEnded(); return }

  const effectiveTransMs = Number(transitionTime.value) * 1000
  if (!hasSentTransEnd && effectiveTransMs > 0) {
    const code = getTriggerChar(roleTransEnd.value)
    sendFormattedTrigger(code, `Trans End (Forced)`)
    hasSentTransEnd = true
  }

  if (effectiveTransMs > 0 && currentIndex.value < activePlaylistItems.value.length - 1) {
    const code = getTriggerChar(roleTransStart.value)
    sendFormattedTrigger(code, `Trans Start Next (Manual)`)
    isManualTransitioning.value = true
    manualTransitionStartTime = performance.now()
  } else {
    onMediaEnded()
  }
}

const onMediaEnded = () => {
  if (stimulusEnded) return
  stimulusEnded = true
  if (activeTimer) participant.cancel(activeTimer)
  needsManualNext.value = false

  const item = currentItem.value
  const isLast = (currentIndex.value === activePlaylistItems.value.length - 1)
  const desc = isLast ? `End: ${item.name} (Playlist End)` : `End: ${item.name}`
  const endCode = getTriggerChar(roleEnd.value)

  sendFormattedTrigger(endCode, desc)

  if (configBlackscreen.value && !isLast) {
    isBlackscreenActive.value = true
  } else {
    currentIndex.value++
    runCurrentStimulus()
  }
}

const completeSession = () => {
  isRunning.value = false; isCompleted.value = true; progress.value = null; mediaProblem.value = ''; clearInterval(timerInterval)
  addLog(t('views.session_control.session_completed'))
  finishRun('COMPLETED')
  planCard.value?.stop()
}

const resetSession = async () => {
  await resetRun()
  isCompleted.value = false; currentIndex.value = 0; sessionDuration.value = 0; clearLog()
  triggerProblems.value = 0; runStartPerf = 0
  if (plan.value?.planned.length < 2) return
  askedPlace.value = { next: true }
  await loadPlan()
}

const togglePause = () => {
  if (isPaused.value) {
    if (configPauseEnabled.value) {
      const code = getTriggerChar(rolePauseEnd.value); sendFormattedTrigger(code, `Pause End`)
    }
    mediaEl.value?.play()?.catch(() => {})
    isPaused.value = false; lastFrameTime = performance.now(); startGlobalTimer()
    addLog(t('views.session_control.log_resumed'))
  } else {
    if (configPauseEnabled.value) {
      const code = getTriggerChar(rolePauseStart.value); sendFormattedTrigger(code, `Pause Start`)
    }
    mediaEl.value?.pause()
    isPaused.value = true; clearInterval(timerInterval)
    addLog(t('views.session_control.log_paused'))
  }
}

const stopEngine = () => {
  stimulusToken++
  showPhotodiode.value = false
  isRunning.value = false; isPaused.value = false; isCompleted.value = false; isBlackscreenActive.value = false
  needsManualNext.value = false; isManualTransitioning.value = false; clearInterval(timerInterval)
  if (activeTimer) participant.cancel(activeTimer)
  if (mediaEl.value) { mediaEl.value.pause(); mediaEl.value.currentTime = 0 }
  progress.value = null; mediaProblem.value = ''
  if (document.fullscreenElement) document.exitFullscreen()
  addLog(t('views.session_control.log_stopped'))
  finishRun('STOPPED')
  planCard.value?.stop()
}

const handleKeydown = (event) => {
  if (!hotkeysEnabled.value || !isRunning.value || isPaused.value || isManualTransitioning.value || isBlackscreenActive.value) return
  const tag = event.target?.tagName
  if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || event.target?.isContentEditable) return
  if (event.repeat) return
  const hotkey = activeHotkeys.value.find(h => h.key_code.toLowerCase() === event.key.toLowerCase())
  if (hotkey) {
    event.preventDefault(); sendFormattedTrigger(hotkey.triggerChar, `Manual: ${hotkey.triggerName}`)
  }
}

watch(engineConnection, (state, previous) => {
  if (!isRunning.value) return
  if (state === 'disconnected' && previous === 'connected') {
    addLog(t('views.session_control.log_engine_lost'), true)
  } else if (state === 'connected' && previous !== 'connected') {
    addLog(t('views.session_control.log_engine_back'))
  }
})

onMounted(() => {
  loadDjangoData(); connectEngineWS(); window.addEventListener('keydown', handleKeydown)
  document.addEventListener('fullscreenchange', handleFullscreenChange)
})

onBeforeUnmount(() => { if (isRunning.value) stopEngine() })
onUnmounted(() => {
  window.removeEventListener('keydown', handleKeydown); document.removeEventListener('fullscreenchange', handleFullscreenChange)
  clearInterval(timerInterval); if (activeTimer) participant.cancel(activeTimer)
  disconnectEngineWS()
})
</script>

<style scoped>
.presentation-container.is-run { background: #000; }
.planned-flow { display: flex; align-items: center; justify-content: space-between; gap: var(--space-2); flex-wrap: wrap; margin-bottom: var(--space-3); padding: var(--space-2) var(--space-3); border-radius: var(--radius); background: var(--accent-subtle); font-size: var(--fs-sm); }
.planned-flow p { margin: 0; flex: 1; min-width: 180px; }
.planned-flow.is-changed { background: var(--warning-subtle); color: var(--warning-text); }
.stage-home, .stage-host { position: absolute; inset: 0; }
.stage-tools { position: absolute; top: 12px; right: 12px; z-index: 100; display: flex; flex-wrap: wrap; justify-content: flex-end; gap: var(--space-2); }
.is-run .stage-tools { opacity: 0.45; transition: opacity 0.2s; }
.is-run .stage-tools:hover, .is-run .stage-tools:focus-within { opacity: 1; }
.is-run.is-fullscreen .stage-tools { opacity: 0; }
.is-run.is-fullscreen .stage-tools:hover, .is-run.is-fullscreen .stage-tools:focus-within { opacity: 0.8; }
.is-fullscreen .stage-tools .stage-btn:not(.btn-fullscreen) { display: none; }

.stage-center { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: var(--space-3); padding: 56px var(--space-5) var(--space-5); text-align: center; }
.complete-message h2 { margin: 0; color: var(--terminal-ok); font-size: var(--fs-2xl); }
.complete-message p { margin: 0; color: var(--stage-muted); }
.stage-preview { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; padding: 24px; color: var(--stage-muted); }
.stage-preview img, .stage-mirror img { max-width: 100%; max-height: 100%; min-height: 0; object-fit: contain; }
.stage-preview p, .stage-mirror p { margin: 0; font-size: 1.75rem; color: var(--stage-text); }
.stage-preview.is-dim { opacity: 0.18; }
.stage-mirror { background: var(--stage); }
.stage-note { font-size: var(--fs-sm); color: var(--stage-muted); }
.stage-note.is-bad { padding: 6px 12px; border-radius: var(--radius); background: var(--danger); color: #fff; font-weight: var(--fw-semibold); }
.stage-check { position: absolute; z-index: 5; left: 50%; top: 50%; transform: translate(-50%, -50%); width: min(440px, calc(100% - 32px)); max-height: calc(100% - 24px); overflow-y: auto; margin: 0; }
.stage-check.is-corner { left: 12px; top: auto; bottom: 12px; transform: none; width: min(360px, calc(100% - 24px)); padding: var(--space-3); }
@media (max-width: 760px) { .stage-check, .stage-check.is-corner { left: 50%; top: auto; bottom: 12px; transform: translateX(-50%); max-height: calc(100% - 72px); } }
.btn-next { position: absolute; bottom: 20px; right: 20px; z-index: 10; min-height: 48px; padding: 0 var(--space-6); font-size: var(--fs-lg); box-shadow: var(--shadow-lg); }

.presentation-container:fullscreen { width: 100vw; height: 100vh; border-radius: 0; }
</style>

<style>
.participant-window { margin: 0; width: 100vw; height: 100vh; overflow: hidden; background: #000; cursor: none; }
.participant-window .stage-host { position: absolute; inset: 0; background: #000; }
.participant-window .participant-wait { position: absolute; inset: 0; margin: 0; display: flex; align-items: center; justify-content: center; color: #cbd5e1; font-family: system-ui, sans-serif; font-size: 2rem; text-align: center; padding: 40px; }
</style>
