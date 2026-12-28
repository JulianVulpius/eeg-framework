<template>
  <div class="desk control-page">
    <div class="desk-main">
      <header class="desk-head" data-tour="control-setup" data-testid="control-head">
        <h1>{{ $t('views.session_control.title') }}</h1>
        <button v-if="cameFromRunner" type="button" class="btn-secondary btn-sm" :disabled="locked" data-testid="control-back" @click="backToSession">
          <AppIcon name="arrowLeft" /> {{ $t('views.session_control.back_to_session') }}
        </button>
        <div class="desk-pick">
          <BaseSearchSelect v-model="session" input-id="control-session" :options="lists.sessionOptions.value" :disabled="locked"
                            :label="$t('views.session_control.linked_session')" :nullLabel="$t('views.session_control.no_session')"
                            :placeholder="$t('views.session_control.placeholder_session')" typing-clears />
        </div>
        <div class="desk-pick">
          <BaseSearchSelect v-model="playlist" input-id="control-playlist" :options="lists.playlistOptions.value" :disabled="locked"
                            :label="$t('views.session_control.select_playlist')" :nullLabel="$t('views.session_control.no_playlist')"
                            :placeholder="$t('views.session_control.placeholder_choose')" />
        </div>
        <div class="desk-pick">
          <BaseSearchSelect v-model="group" input-id="control-group" :options="lists.groupOptions.value" :disabled="locked"
                            :label="$t('views.session_control.select_group')" :nullLabel="$t('views.session_control.no_hotkeys')"
                            :placeholder="$t('views.session_control.placeholder_choose')" />
        </div>
      </header>

      <section ref="stageBox" class="desk-stage presentation-container" :class="{ 'is-fullscreen': isFullscreen, 'is-run': isRunning || isCompleted }"
               :aria-label="$t('views.session_control.stage')">
        <div ref="stageHome" class="stage-home">
          <div ref="stageHost" class="stage-host">
            <StimulusStage v-if="isRunning" ref="stage" :item="run.item.value" :index="run.index.value" :blank="isBlack"
                           :photodiode="run.showsPhotodiode.value" @playing="run.mediaPlaying" @ended="run.mediaEnded" @failed="run.mediaFailed" />
            <p v-else-if="hasParticipantWindow" class="participant-wait" data-testid="participant-wait">
              {{ isCompleted ? $t('views.session_control.participant_done') : $t('views.session_control.participant_wait') }}
            </p>
          </div>
        </div>

        <div class="stage-tools">
          <button v-if="!locked || hasParticipantWindow" type="button" class="stage-btn" :aria-pressed="hasParticipantWindow" :disabled="locked"
                  :title="$t('views.session_control.participant_hint')" data-testid="participant-toggle" @click="participant.toggle">
            <AppIcon name="user" />
            {{ hasParticipantWindow ? $t('views.session_control.participant_open') : $t('views.session_control.participant') }}
          </button>
          <button v-if="!hasParticipantWindow" type="button" class="stage-btn btn-fullscreen" @click="toggleFullscreen">
            <AppIcon :name="isFullscreen ? 'x' : 'expand'" />
            {{ isFullscreen ? $t('views.session_control.btn_exit_fullscreen') : $t('views.session_control.btn_fullscreen') }}
          </button>
        </div>

        <template v-if="isCompleted">
          <div class="stage-center complete-message">
            <h2>{{ $t('views.session_control.session_completed') }}</h2>
            <p>{{ shownTo ? $t('views.session_control.completed_session', { subject: shownTo }) : $t('views.session_control.completed_test') }}</p>
            <button v-if="cameFromRunner" type="button" class="btn-primary" :disabled="storing.saving.value" @click="backToSession">
              {{ $t('views.session_control.back_to_session') }} <AppIcon name="arrowRight" />
            </button>
          </div>
        </template>

        <template v-else-if="!isRunning">
          <StagePreview v-if="items.length" :item="items[0]" :isDim="Boolean(openCount)" />
          <PreflightCard class="stage-check" :class="{ 'is-corner': !openCount }" data-tour="control-preflight" :checks="checks" @go="goTo" />
          <button v-if="isFullscreen" type="button" class="btn btn-primary btn-next" :disabled="!canStart" data-testid="stage-start" @click="start">
            <AppIcon name="play" filled :size="18" /> {{ $t('actions.start') }}
          </button>
        </template>

        <StageMirror v-else-if="hasParticipantWindow" :item="desk.shownItem.value" :isBlack="isBlack" :isHidden="participant.hidden.value" />

        <button v-if="isRunning && (isBlack || run.needsClick.value)" type="button" class="btn btn-primary btn-next"
                :disabled="run.isLeaving.value || isPaused" @click="run.goOn">
          {{ run.isLeaving.value ? $t('views.session_control.transitioning') : $t('views.session_control.next_stimulus') }}
          <AppIcon v-if="!run.isLeaving.value" name="arrowRight" />
        </button>
      </section>
      <p v-if="participant.blocked.value" class="note note-warning m-0" role="alert">{{ $t('views.session_control.participant_blocked') }}</p>

      <StimulusStrip v-if="items.length" :items="schedule.items" :codes="startCodes" :progress="run.progress.value" :paused="isPaused || isBlack" />

      <PresentationBar :isRunning="isRunning" :isCompleted="isCompleted" :isPaused="isPaused" :isFinishing="storing.finishing.value"
                       :canStart="canStart" :canPause="flow.pauseEnabled" :seconds="clock.seconds.value" :totalTime="totalTime"
                       :sentence="desk.sentence.value" :state="desk.state.value"
                       @start="start" @stop="stop" @pause="run.togglePause" @again="again" />
    </div>

    <PanelDock ref="dock" name="presentation" :panels="panels" :defaults="['record']">
      <template #record>
        <RecordingPlanCard ref="planCard" :session-id="session" :watch-planned="!!planned.plan.value?.watch_planned"
                           :participant="subject" :task="playlistName"
                           :test-code="roles.start ? markerRoles.charOf(roles.start) : '1'" :locked="locked"
                           :log-busy="storing.finishing.value || storing.unsyncedCount.value > 0"
                           @pulse="pulsePlan = $event" @problem="log.add($event, true)" />
      </template>
      <template #signals><LiveSignalsPanel /></template>
      <template #markers>
        <p v-if="!group" class="hint">{{ $t('views.session_control.markers_need_group') }}</p>
        <template v-else>
          <TriggerRolesCard data-tour="control-roles" v-model:role-start="roles.start" v-model:role-end="roles.end"
                            v-model:role-trans-start="roles.transition_start" v-model:role-trans-end="roles.transition_end"
                            v-model:role-pause-start="roles.pause_start" v-model:role-pause-end="roles.pause_end"
                            :options="markerRoles.options.value" :show-transition-roles="hasTransitions" :show-pause-roles="flow.pauseEnabled"
                            :locked="locked" />
          <HotkeysCard v-model:enabled="hotkeysEnabled" :hotkeys="markerRoles.freeKeys.value" />
        </template>
      </template>
      <template #options>
        <PlannedFlowNote v-if="plannedFlow" :differs="presentationFlow.differs.value" :isOpen="isFlowOpen" :locked="locked"
                         @change="isFlowOpen = true" @back="presentationFlow.takePlanned" />
        <PresentationOptions v-model="flow" :locked="locked || (!!plannedFlow && !isFlowOpen)" :shortest="shortestDuration(items)" />
      </template>
      <template #schedule>
        <PlaylistPreviewCard v-if="items.length" :schedule="schedule" :show-transitions="hasTransitions" />
        <p v-else class="hint">{{ $t('views.session_control.preflight_playlist_todo') }}</p>
      </template>
      <template #log>
        <TriggerLogTerminal class="log-terminal" data-tour="control-log" :logs="logs" :running="isRunning || storing.finishing.value"
                            :sync="{ linked: !!storing.runId.value, unsynced: storing.unsyncedCount.value, error: storing.syncError.value }"
                            @export-txt="log.exportTxt" @export-csv="log.exportCsv" @clear="log.clear" />
      </template>
    </PanelDock>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, onUnmounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import HotkeysCard from '@/components/domain/presentation/HotkeysCard.vue'
import PlannedFlowNote from '@/components/domain/presentation/PlannedFlowNote.vue'
import PlaylistPreviewCard from '@/components/domain/presentation/PlaylistPreviewCard.vue'
import PreflightCard from '@/components/domain/presentation/PreflightCard.vue'
import PresentationBar from '@/components/domain/presentation/PresentationBar.vue'
import PresentationOptions from '@/components/domain/presentation/PresentationOptions.vue'
import RecordingPlanCard from '@/components/domain/presentation/RecordingPlanCard.vue'
import StageMirror from '@/components/domain/presentation/StageMirror.vue'
import StagePreview from '@/components/domain/presentation/StagePreview.vue'
import StimulusStage from '@/components/domain/presentation/StimulusStage.vue'
import StimulusStrip from '@/components/domain/presentation/StimulusStrip.vue'
import TriggerLogTerminal from '@/components/domain/presentation/TriggerLogTerminal.vue'
import TriggerRolesCard from '@/components/domain/presentation/TriggerRolesCard.vue'
import LiveSignalsPanel from '@/components/domain/signals/LiveSignalsPanel.vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import PanelDock from '@/components/ui/PanelDock.vue'
import { useDeskLists } from '@/composables/presentation/useDeskLists'
import { useDeskState } from '@/composables/presentation/useDeskState'
import { useFreeKeys } from '@/composables/presentation/useFreeKeys'
import { useFullscreen } from '@/composables/presentation/useFullscreen'
import { useMarkerRoles } from '@/composables/presentation/useMarkerRoles'
import { useMarkerSender } from '@/composables/presentation/useMarkerSender'
import { useMediaPreload } from '@/composables/presentation/useMediaPreload'
import { useParticipantStage } from '@/composables/presentation/useParticipantStage'
import { usePlannedPresentation } from '@/composables/presentation/usePlannedPresentation'
import { usePreflightChecks } from '@/composables/presentation/usePreflightChecks'
import { usePresentationFlow } from '@/composables/presentation/usePresentationFlow'
import { useRunClock } from '@/composables/presentation/useRunClock'
import { useRunLog } from '@/composables/presentation/useRunLog'
import { useStimulusRun } from '@/composables/presentation/useStimulusRun'
import { useAuth } from '@/composables/useAuth'
import { useFormatters } from '@/composables/useFormatters'
import { holdAwake, releaseAwake } from '@/composables/useIdleLogout'
import { usePresentationRun } from '@/composables/presentation/usePresentationRun'
import { askBeforeLeaving, useUnsaved } from '@/composables/useUnsaved'
import { connectEngineWS, disconnectEngineWS, engineConnection, engineInfo } from '@/services/engineApi'
import { formatElapsed } from '@/utils/signals/biosignal'
import { loadChoice, saveChoice } from '@/utils/sessions/desk'
import { buildPlaylistSchedule, shortestDuration } from '@/utils/sessions/presentation'
import { flowOf, mixedOrder } from '@/utils/sessions/presentationFlow'
import { shownNumber } from '@/utils/numberText'
import { randomInt } from '@/utils/random'

const { t } = useI18n()
const { formatDuration } = useFormatters()
const auth = useAuth()
const route = useRoute()
const router = useRouter()
const text = (key, params = {}) => t(`views.session_control.${key}`, params)

const session = ref(route.query.sessionId ? Number(route.query.sessionId) : null)
const playlist = ref(null)
const group = ref(null)
const isRunning = ref(false)
const isStarting = ref(false)
const isPaused = ref(false)
const locked = computed(() => isRunning.value || isStarting.value)

const lists = useDeskLists()
const subject = computed(() => lists.find('sessions', session.value)?.subject_identifier || '')
const shownTo = ref('')
const playlistName = computed(() => lists.nameOf('playlists', playlist.value))

const firstPlace = { component: Number(route.query.component) || null, repeat: Number(route.query.repeat) || 0 }
const planned = usePlannedPresentation({ session, playlist, group, lists, locked, firstPlace })
const presentationFlow = usePresentationFlow(planned)
const { flow, isOpen: isFlowOpen, plannedFlow, hasTransitions } = presentationFlow

const testOrder = randomInt(1e9)
const orderSeed = computed(() => {
  if (!session.value) return `test:${testOrder}`
  return [session.value, playlist.value, planned.current.value?.component_id || 0, planned.current.value?.repeat || 0].join(':')
})
const items = computed(() => {
  const listed = (lists.find('playlists', playlist.value)?.stimuli || []).map(id => lists.find('stimuli', id)).filter(Boolean)
  return flow.value.shuffle ? mixedOrder(listed, orderSeed.value) : listed
})

const markerRoles = useMarkerRoles({ group, lists, flow, hasTransitions, items })
const { roles } = markerRoles
const startCodes = computed(() => (group.value && roles.start ? items.value.map(markerRoles.startCodeOf) : []))

const schedule = computed(() => buildPlaylistSchedule(
  items.value,
  { autoTransition: flow.value.autoTransition, blackscreen: flow.value.blackscreen, transitionTime: flow.value.transitionTimeS },
  formatDuration,
  { dependsOnClick: text('depends_on_click'), afterClick: (seconds) => text('after_click', { seconds: shownNumber(seconds) }), manual: text('manual') }
))
const totalTime = computed(() => {
  if (!items.value.length) return ''
  const seconds = schedule.value.items.reduce((sum, item) => sum + (Number(item.duration) || 0), 0)
  return `${formatElapsed(seconds)}${schedule.value.items.some(item => item.isUntimed) ? ' +' : ''}`
})

const logs = ref([])
const storing = usePresentationRun(logs)
const clock = useRunClock()
const log = useRunLog({ logs, clock, tagEntry: storing.tagEntry, playlistName })
const markers = useMarkerSender({ log, session, runId: storing.runId, isRunning, markChanged: storing.markChanged })
const warn = (key, params) => log.add(text(key, params), true)

const stageBox = ref(null)
const stageHome = ref(null)
const stageHost = ref(null)
const stage = ref(null)
const media = () => stage.value?.media ?? null
const image = () => stage.value?.image

const hotkeysEnabled = ref(false)
const canUseKeys = () => hotkeysEnabled.value && isRunning.value && !isPaused.value && !run.isLeaving.value && !run.isBlack.value
const freeKeys = useFreeKeys({ keys: markerRoles.freeKeys, isActive: canUseKeys, send: markers.send })
const participant = useParticipantStage({ home: stageHome, host: stageHost, media, isRunning, isPaused, warn, onKeydown: freeKeys.press })
const hasParticipantWindow = participant.isOpen
const { isFullscreen, toggle: toggleFullscreen, leave: leaveFullscreen } = useFullscreen(
  stageBox, error => log.add(`Fullscreen Error: ${error.message}`, true))

const planCard = ref(null)
const finish = (status, message) => {
  log.add(text(message))
  storing.finishRun(status)
  planCard.value?.stop()
}
const run = useStimulusRun({
  items, flow, roles: markerRoles, hasTransitions, isRunning, isPaused, stage: { media, image }, screen: participant, clock, log,
  send: markers.send, onCompleted: () => finish('COMPLETED', 'session_completed')
})
const { isCompleted, isBlack } = run

const files = useMediaPreload(items)
watch(playlist, () => {
  files.clear()
  if (!playlist.value) return
  files.load()
  if (!group.value) group.value = usualGroup()
})
const usualGroup = () => {
  const last = loadChoice('marker-groups', playlist.value)
  if (lists.find('groups', last)) return last
  return lists.groups.value.length === 1 ? lists.groups.value[0].id : null
}

const pulsePlan = ref({ wanted: false, live: false })
const { checks, openCount, isReady } = usePreflightChecks({
  session, playlist, group, planned, presentationFlow, markerRoles, media: files, pulsePlan,
  isAlone: computed(() => !isFullscreen.value && !hasParticipantWindow.value)
})
const canStart = computed(() => isReady.value && !isStarting.value && !storing.finishing.value)
const desk = useDeskState({ items, run, session, isRunning, isPaused, storing, logs, problems: markers.problems })

const settingsOfRun = () => ({
  ...flowOf(flow.value),
  hotkeysEnabled: hotkeysEnabled.value,
  roles: markerRoles.codes(),
  stimuli: items.value.map(({ id, name, type, duration, trigger_code: code }) => ({ id, name, type, duration, trigger_code: code || '' }))
})
const storeRun = () => storing.startRun({
  session: session.value,
  component_id: planned.current.value?.component_id ?? null,
  repeat: planned.current.value?.repeat ?? 0,
  playlist: playlist.value,
  trigger_group: group.value,
  playlist_name: playlistName.value,
  settings: settingsOfRun(),
  udp_target: engineInfo.value.udpTarget || ''
})

let hasLeft = false
const start = async () => {
  if (isStarting.value) return
  isStarting.value = true
  const name = playlistName.value
  const recordings = await planCard.value.start()
  if (!recordings.ok) {
    isStarting.value = false
    log.add(t(recordings.reason === 'pulse' ? 'plan.pulse.presentation_not_started' : 'lsl.card.presentation_not_started'), true)
    return
  }
  const runId = await storeRun()
  isStarting.value = false
  if (hasLeft) {
    stop()
    return
  }

  shownTo.value = subject.value
  saveChoice('marker-groups', playlist.value, group.value)
  markerRoles.remember()
  run.begin()
  markers.begin()
  clock.begin()
  log.add(text('log_started', { name }))
  if (!runId) warn('log_run_not_saved')
  run.show()
}

const stop = () => {
  run.stop()
  leaveFullscreen()
  finish('STOPPED', 'log_stopped')
}

const isUnstored = computed(() => log.hasOnlyHere.value && !isRunning.value && !storing.runId.value && !!storing.syncError.value)
const again = async () => {
  if (isUnstored.value && !(await askBeforeLeaving())) return
  await storing.resetRun()
  run.reset()
  log.clear()
  markers.problems.value = 0
  clock.reset()
  await planned.goOn()
}

const dock = ref(null)
const signalsOffered = computed(() => !auth.isHidden('/sessions/devices') && auth.canOpen('/sessions/devices'))
const panels = computed(() => [
  { id: 'record', icon: 'record', label: t('desk.record'), keep: true },
  ...(signalsOffered.value ? [{ id: 'signals', icon: 'pulse', label: t('desk.signals') }] : []),
  { id: 'markers', icon: 'flag', label: t('desk.markers') },
  { id: 'options', icon: 'sliders', label: t('desk.options') },
  { id: 'schedule', icon: 'list', label: t('desk.schedule') },
  { id: 'log', icon: 'text', label: t('desk.log'), dot: markers.problems.value > 0 || storing.syncError.value ? 'error' : '' }
])
const actions = { fullscreen: toggleFullscreen, media: files.load, plan: planned.load }
const goTo = (target) => {
  if (actions[target]) actions[target]()
  else if (target.startsWith('#')) setTimeout(() => document.querySelector(target)?.focus(), 0)
  else dock.value?.show(target)
}

const cameFromRunner = computed(() => route.query.from === 'runner' && Boolean(session.value))
const backToSession = () => {
  const { scope, page } = route.query
  router.push({ path: '/sessions/runner', query: { sessionId: session.value, ...(scope && { scope }), ...(page && { page }) } })
}

let areListsLoaded = false
const loadLists = async () => {
  try {
    await lists.load()
    areListsLoaded = true
    await planned.load()
  } catch (error) {
    console.error(error)
  }
}
watch(session, () => { if (areListsLoaded) planned.load() })
watch([session, playlist], () => { run.wasStopped.value = false })

watch(isRunning, (running) => (running ? holdAwake('presentation') : releaseAwake('presentation')))
watch(engineConnection, (state, before) => {
  if (!isRunning.value) return
  if (state === 'disconnected' && before === 'connected') warn('log_engine_lost')
  else if (state === 'connected' && before !== 'connected') log.add(text('log_engine_back'))
})
useUnsaved(() => locked.value || (storing.saving.value && !!storing.syncError.value), { text: text('leave_confirm') })
useUnsaved(() => isUnstored.value, { text: text('log_run_not_saved') })

onMounted(() => {
  loadLists()
  connectEngineWS()
})
onBeforeUnmount(() => { if (isRunning.value) stop() })
onUnmounted(() => {
  hasLeft = true
  releaseAwake('presentation')
  disconnectEngineWS()
})
</script>

<style scoped>
.presentation-container.is-run { background: #000; }
.stage-home, .stage-host { position: absolute; inset: 0; }
.stage-tools { position: absolute; top: 12px; right: 12px; z-index: 100; display: flex; flex-wrap: wrap; justify-content: flex-end;
  gap: var(--space-2); }
.is-run .stage-tools { opacity: 0.45; transition: opacity 0.2s; }
.is-run .stage-tools:hover, .is-run .stage-tools:focus-within { opacity: 1; }
.is-run.is-fullscreen .stage-tools { opacity: 0; }
.is-run.is-fullscreen .stage-tools:hover, .is-run.is-fullscreen .stage-tools:focus-within { opacity: 0.8; }
.is-fullscreen .stage-tools .stage-btn:not(.btn-fullscreen) { display: none; }

.stage-center { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: var(--space-3);
  padding: 56px var(--space-5) var(--space-5); text-align: center; }
.complete-message h2 { margin: 0; color: var(--terminal-ok); font-size: var(--fs-2xl); }
.complete-message p { margin: 0; color: var(--stage-muted); }
.stage-check { position: absolute; z-index: 5; left: 50%; top: 50%; transform: translate(-50%, -50%); width: min(440px, calc(100% - 32px));
  max-height: calc(100% - 24px); overflow-y: auto; margin: 0; }
.stage-check.is-corner { left: 12px; top: auto; bottom: 12px; transform: none; width: min(360px, calc(100% - 24px)); padding: var(--space-3); }
@media (max-width: 760px) {
  .stage-check, .stage-check.is-corner { left: 50%; top: auto; bottom: 12px; transform: translateX(-50%); max-height: calc(100% - 72px); }
}
.btn-next { position: absolute; bottom: 20px; right: 20px; z-index: 10; min-height: 48px; padding: 0 var(--space-6); font-size: var(--fs-lg);
  box-shadow: var(--shadow-lg); }

.presentation-container:fullscreen { width: 100vw; height: 100vh; border-radius: 0; }
</style>

<style>
.participant-window { margin: 0; width: 100vw; height: 100vh; overflow: hidden; background: #000; cursor: none; }
.participant-window .stage-host { position: absolute; inset: 0; background: #000; }
.participant-window .participant-wait { position: absolute; inset: 0; margin: 0; display: flex; align-items: center; justify-content: center;
  color: #cbd5e1; font-family: system-ui, sans-serif; font-size: 2rem; text-align: center; padding: 40px; }
</style>
