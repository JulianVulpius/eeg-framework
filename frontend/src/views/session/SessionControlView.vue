<template>
  <div class="category-manager control-page">
    <div class="page-header">
      <h1>{{ $t('views.session_control.title') }}</h1>
    </div>
    <p class="page-lead way-hint" data-testid="control-way">{{ $t('views.session_control.way_hint') }}</p>

    <div class="control-grid">

      <div class="control-column">
        <div v-if="isRunning" class="locked-banner">
          <strong>{{ $t('views.session_control.config_locked') }}</strong><br/>
          {{ $t('views.session_control.config_locked_info') }}
        </div>

        <PresentationSetupCard
          data-tour="control-setup"
          v-model:session="linkedSessionId"
          v-model:playlist="selectedPlaylist"
          v-model:trigger-group="selectedGroup"
          v-model:auto-transition="configAutoTransition"
          v-model:transition-time="transitionTime"
          v-model:blackscreen="configBlackscreen"
          v-model:photodiode="configPhotodiode"
          v-model:pause-enabled="configPauseEnabled"
          :sessions="sessionOptions"
          :playlists="playlistOptions"
          :trigger-groups="groupOptions"
          :locked="isRunning"
        />

        <RecordingPlanCard
          ref="planCard"
          :session-id="linkedSessionId"
          :participant="linkedSubject"
          :task="selectedPlaylistName"
          :test-code="roleStart ? getTriggerChar(roleStart) : '1'"
          :locked="isRunning || isStarting"
          :log-busy="finishing || unsyncedCount > 0"
          @pulse="pulsePlan = $event"
        />

        <PlaylistPreviewCard
          v-if="activePlaylistItems.length > 0 && !isRunning"
          :schedule="playlistPreviewData"
          :show-transitions="configAutoTransition && !configBlackscreen"
        />

        <TriggerRolesCard
          v-if="selectedGroup"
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
          :locked="isRunning"
        />

        <HotkeysCard v-if="selectedGroup" v-model:enabled="hotkeysEnabled" :hotkeys="activeHotkeys" :dimmed="isRunning" />
      </div>

      <div class="control-column">
        <PreflightCard v-if="!isRunning && !isCompleted" data-tour="control-preflight" :checks="preflightChecks" />

        <div class="card control-buttons">
          <button class="btn btn-primary" :disabled="!isReadyToStart || !preloadedMedia || isRunning || isCompleted || isStarting || finishing" @click="startEngine">
            <AppIcon name="play" /> {{ $t('actions.start') }}
          </button>

          <button v-if="configPauseEnabled" class="btn btn-warning btn-pause" :disabled="!isRunning || isCompleted" @click="togglePause">
            <AppIcon :name="isPaused ? 'play' : 'pause'" /> {{ isPaused ? $t('actions.resume') : $t('actions.pause') }}
          </button>

          <button class="btn btn-danger" :disabled="!isRunning" @click="stopEngine">
            <AppIcon name="stop" /> {{ $t('actions.stop') }}
          </button>
        </div>

        <div class="status-grid">
          <div class="status-stack">
            <div :class="statusBadgeClass">
              {{ $t('views.session_control.status') }}: <strong>{{ engineStatus }}</strong>
            </div>
            <div v-if="isEngineConnected || isRunning || isCompleted" class="status-block" :class="`engine-${engineConnection}`">
              {{ engineConnectionLabel }}
              <span v-if="isEngineConnected && engineInfo.lastRoundTripMs != null" class="faint">({{ engineInfo.lastRoundTripMs.toFixed(1) }} ms)</span>
            </div>
            <div v-if="triggerProblems > 0" class="status-block is-danger">
              <AppIcon name="alert" /> {{ $t('views.session_control.trigger_problems', { count: triggerProblems }) }}
            </div>
          </div>
          <div class="card metric-card elapsed-card">
            <span class="metric-label">{{ $t('views.session_control.elapsed_time') }}</span>
            <div class="metric-value">
              {{ formatDuration(sessionDuration) }}
            </div>
          </div>
        </div>

        <div ref="presentationContainer" v-if="isRunning || isCompleted" class="presentation-container card" :class="{ 'is-fullscreen': isFullscreen }">

          <button v-if="!isFullscreen" class="btn btn-secondary btn-fullscreen" @click="toggleFullscreen">
            <AppIcon name="expand" /> {{ $t('views.session_control.btn_fullscreen') }}
          </button>
          <button v-if="isFullscreen" class="btn btn-secondary btn-fullscreen exit-fullscreen" @click="toggleFullscreen">
            <AppIcon name="x" /> {{ $t('views.session_control.btn_exit_fullscreen') }}
          </button>

          <div v-if="showPhotodiode" class="photodiode-sync"></div>

          <div v-if="isCompleted" class="complete-message">
            <h2>{{ $t('views.session_control.session_completed') }}</h2>
            <button class="btn btn-primary btn-reset" :disabled="finishing" @click="resetSession">{{ $t('views.session_control.btn_reset') }}</button>
          </div>

          <div v-else-if="isBlackscreenActive" class="blackscreen-wrapper">
             <button class="btn btn-primary btn-next" @click="onManualNext">{{ $t('views.session_control.next_stimulus') }} <AppIcon name="arrowRight" /></button>
          </div>

          <div v-else-if="currentItem" class="media-wrapper">
            <img v-if="currentItem.type === 'IMAGE'" :key="`img-${currentIndex}`" :src="currentItem.file" :alt="currentItem.name || ''" class="media-element" />
            <video v-else-if="currentItem.type === 'VIDEO'" :key="`video-${currentIndex}`" ref="mediaEl" :src="currentItem.file" autoplay playsinline class="media-element" @playing="onMediaPlaying" @ended="onMediaElementEnded"></video>
            <div v-else-if="currentItem.type === 'CUSTOM'" class="custom-text">{{ currentItem.description }}</div>

            <div v-else-if="currentItem.type === 'AUDIO'" class="audio-wrapper">
              <div class="audio-placeholder"><AppIcon name="music" :size="22" /> {{ $t('views.session_control.playing_audio', { name: currentItem.name }) }}</div>
              <audio :key="`audio-${currentIndex}`" ref="mediaEl" :src="currentItem.file" autoplay class="hidden-audio" @playing="onMediaPlaying" @ended="onMediaElementEnded"></audio>
            </div>

            <button v-if="needsManualNext && !configBlackscreen" class="btn btn-primary btn-next" :disabled="isManualTransitioning" @click="onManualNext">
              {{ isManualTransitioning ? $t('views.session_control.transitioning') : $t('views.session_control.next_stimulus') }} <AppIcon v-if="!isManualTransitioning" name="arrowRight" />
            </button>
          </div>
        </div>

        <TriggerLogTerminal
          class="log-terminal" data-tour="control-log"
          :logs="logs"
          :running="isRunning || finishing"
          :sync="{ linked: !!runId, unsynced: unsyncedCount, error: syncError }"
          @export-txt="exportLog"
          @export-csv="exportCsv"
          @clear="clearLog"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import api from '@/services/api'
import { connectEngineWS, disconnectEngineWS, sendWSTrigger, engineConnection, engineInfo, nowEpochMs } from '@/services/engineApi'
import { useFormatters } from '@/composables/useFormatters'
import { usePresentationRun } from '@/composables/usePresentationRun'
import { holdAwake, releaseAwake } from '@/composables/useIdleLogout'
import { buildPlaylistSchedule, formatClock, buildLogCsv, buildLogTxt, triggerStatusText, stimulusStartCode, findTriggerCodeConflicts } from '@/utils/presentation'
import PresentationSetupCard from '@/components/domain/presentation/PresentationSetupCard.vue'
import PlaylistPreviewCard from '@/components/domain/presentation/PlaylistPreviewCard.vue'
import TriggerRolesCard from '@/components/domain/presentation/TriggerRolesCard.vue'
import HotkeysCard from '@/components/domain/presentation/HotkeysCard.vue'
import PreflightCard from '@/components/domain/presentation/PreflightCard.vue'
import TriggerLogTerminal from '@/components/domain/presentation/TriggerLogTerminal.vue'
import RecordingPlanCard from '@/components/domain/presentation/RecordingPlanCard.vue'
import { pulseCheck } from '@/utils/recordingPlan'

const { t } = useI18n()
const route = useRoute()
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
const transitionTime = ref(15)
const hotkeysEnabled = ref(false)
const configPhotodiode = ref(false)
const configBlackscreen = ref(false)
const configPauseEnabled = ref(false)
const configAutoTransition = ref(false)

const roleStart = ref(null)
const roleEnd = ref(null)
const roleTransStart = ref(null)
const roleTransEnd = ref(null)
const rolePauseStart = ref(null)
const rolePauseEnd = ref(null)

watch(selectedGroup, () => {
  const defaults = triggerGroups.value.find(g => g.id === selectedGroup.value)?.default_roles || {}
  roleStart.value = defaults.start ?? null; roleEnd.value = defaults.end ?? null
  roleTransStart.value = defaults.transition_start ?? null; roleTransEnd.value = defaults.transition_end ?? null
  rolePauseStart.value = defaults.pause_start ?? null; rolePauseEnd.value = defaults.pause_end ?? null
})

const isRunning = ref(false)
watch(isRunning, (running) => (running ? holdAwake('presentation') : releaseAwake('presentation')))
onUnmounted(() => releaseAwake('presentation'))
const isStarting = ref(false)
const isPaused = ref(false)
const isCompleted = ref(false)
const logs = ref([])
const sessionDuration = ref(0)
let timerInterval = null
let runStartPerf = 0

const triggerProblems = ref(0)
let logErrorReported = false

const { runId, syncError, unsyncedCount, finishing, tagEntry, markChanged, startRun, finishRun, resetRun } = usePresentationRun(logs)

const presentationContainer = ref(null)
const mediaEl = ref(null)
const isFullscreen = ref(false)

const currentIndex = ref(0)
const needsManualNext = ref(false)
const isManualTransitioning = ref(false)
const isBlackscreenActive = ref(false)
const showPhotodiode = ref(false)

const preloadedMedia = ref(false)
const preloadTotal = ref(0)
const preloadLoaded = ref(0)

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
  return playlist.stimuli.map(id => allStimuli.value.find(s => s.id === id)).filter(Boolean)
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

const areTriggersAssigned = computed(() => {
  const requiresTrans = configAutoTransition.value && !configBlackscreen.value

  const baseAssigned = requiresTrans
    ? (!!roleStart.value && !!roleEnd.value && !!roleTransStart.value && !!roleTransEnd.value)
    : (!!roleStart.value && !!roleEnd.value)

  return configPauseEnabled.value ? (baseAssigned && !!rolePauseStart.value && !!rolePauseEnd.value) : baseAssigned
})

const isReadyToStart = computed(() => {
  return selectedPlaylist.value && selectedGroup.value && areTriggersAssigned.value && isEngineConnected.value
    && pulseState.value?.ok !== false
})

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
  { key: 'playlist', ok: !!selectedPlaylist.value, todo: true, label: t(`views.session_control.preflight_playlist${selectedPlaylist.value ? '' : '_todo'}`) },
  { key: 'group', ok: !!selectedGroup.value, todo: true, label: t(`views.session_control.preflight_group${selectedGroup.value ? '' : '_todo'}`) },
  { key: 'roles', ok: areTriggersAssigned.value, todo: true, label: t(`views.session_control.preflight_roles${areTriggersAssigned.value ? '' : '_todo'}`) },
  ...(selectedPlaylist.value
    ? [{ key: 'media', ok: preloadedMedia.value, waiting: !preloadedMedia.value, todo: true, label: t('views.session_control.preflight_media', { loaded: preloadLoaded.value, total: preloadTotal.value }) }]
    : []),
  {
    key: 'engine', ok: isEngineConnected.value, waiting: engineConnection.value === 'connecting',
    warn: isEngineConnected.value && !!engineInfo.value.udp?.error,
    label: isEngineConnected.value
      ? t('views.session_control.preflight_engine')
      : t(engineConnection.value === 'connecting' ? 'views.session_control.engine_connecting' : 'views.session_control.preflight_engine_missing'),
    hint: engineInfo.value.udpTarget ? t('views.session_control.engine_target', { target: engineInfo.value.udpTarget }) : null
  },
  ...(pulseState.value ? [pulseState.value] : []),
  {
    key: 'codes', ok: true, warn: triggerCodeConflicts.value.length > 0,
    label: triggerCodeConflicts.value.length
      ? t('views.session_control.preflight_codes_conflict', { count: triggerCodeConflicts.value.length })
      : t('views.session_control.preflight_codes_ok'),
    hint: triggerCodeConflicts.value.map(c => `${c.stimulus}: ${c.code} = ${c.usedBy}`).join(' · ') || null
  },
  {
    key: 'session', ok: true, warn: !linkedSessionId.value,
    label: linkedSessionId.value ? t('views.session_control.preflight_session') : t('views.session_control.preflight_no_session')
  }
])

const engineStatus = computed(() => {
  if (isCompleted.value) return t('views.session_control.status_completed')
  if (!isRunning.value) return t('views.session_control.status_ready')
  if (isPaused.value) return t('views.session_control.status_paused')
  if (isBlackscreenActive.value) return t('views.session_control.status_hold')
  return t('views.session_control.status_running')
})

const statusBadgeClass = computed(() => {
  if (isCompleted.value) return 'status-block status-lg is-success'
  if (!isRunning.value) return 'status-block status-lg'
  if (isPaused.value) return 'status-block status-lg is-warning'
  if (isBlackscreenActive.value) return 'status-block status-lg is-violet'
  return 'status-block status-lg is-danger is-live'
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
  } catch (error) {
    console.error(error)
  }
}

const addLog = (msg, isWarning = false, extra = {}) => {
  const epochMs = nowEpochMs()
  logs.value.unshift({
    time: formatClock(epochMs),
    iso: new Date(epochMs).toISOString(),
    runElapsedS: runStartPerf ? (performance.now() - runStartPerf) / 1000 : null,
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
  const dateStr = new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-')
  return { playlistName, fileBase: `EEG_Log_${dateStr}_${playlistName.replace(/\s+/g, '_')}` }
}

const downloadText = (content, filename, type) => {
  const blob = new Blob([content], { type })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a'); a.href = url; a.download = filename; a.click(); URL.revokeObjectURL(url)
}

const exportLog = () => {
  if (logs.value.length === 0) return
  const { playlistName, fileBase } = exportFileBase()
  downloadText(buildLogTxt(logs.value, { playlistName, udpTarget: engineInfo.value.udpTarget, statusText }), `${fileBase}.txt`, 'text/plain;charset=utf-8')
}

const exportCsv = () => {
  if (logs.value.length === 0) return
  downloadText(buildLogCsv(logs.value), `${exportFileBase().fileBase}.csv`, 'text/csv;charset=utf-8')
}

watch(selectedPlaylist, () => {
  preloadedMedia.value = false
  preloadTotal.value = 0
  preloadLoaded.value = 0
  if (selectedPlaylist.value) preloadMedia()
})

const preloadMedia = () => {
  const mediaItems = activePlaylistItems.value.filter(i => ['IMAGE', 'VIDEO', 'AUDIO'].includes(i.type) && i.file)
  preloadTotal.value = mediaItems.length
  preloadLoaded.value = 0
  preloadedMedia.value = false

  if (preloadTotal.value === 0) {
    preloadedMedia.value = true
    return
  }

  const checkDone = () => {
    preloadLoaded.value++
    if (preloadLoaded.value >= preloadTotal.value) { preloadedMedia.value = true }
  }

  mediaItems.forEach(item => {
    if (item.type === 'IMAGE') {
      const img = new Image(); img.onload = checkDone; img.onerror = checkDone; img.src = item.file
    } else {
      const media = document.createElement(item.type === 'VIDEO' ? 'video' : 'audio')
      media.oncanplaythrough = checkDone; media.onerror = checkDone; media.preload = 'auto'; media.src = item.file
    }
  })
}

const toggleFullscreen = () => {
  if (!document.fullscreenElement) {
    presentationContainer.value?.requestFullscreen().catch(err => addLog(`Fullscreen Error: ${err.message}`, true))
  } else { document.exitFullscreen() }
}
const handleFullscreenChange = () => { isFullscreen.value = !!document.fullscreenElement }

const startGlobalTimer = () => {
  clearInterval(timerInterval); timerInterval = setInterval(() => { sessionDuration.value++ }, 1000)
}

const sendFormattedTrigger = (code, descMsg) => {
  const entry = addLog(t('views.session_control.log_trigger_sent', { code, desc: descMsg }), false, {
    kind: 'trigger', code, status: 'pending'
  })

  sendWSTrigger(code, descMsg, { session_id: linkedSessionId.value, run_id: runId.value }).then(result => {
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

const afterNextPaint = () => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))

const flashPhotodiode = () => {
  if (!configPhotodiode.value) return
  showPhotodiode.value = true
  setTimeout(() => { showPhotodiode.value = false }, 100)
}

const triggerStimulusStart = (item, photodiodeAlreadyShown = false) => {
  const startCode = stimulusStartCode(item, getTriggerChar(roleStart.value))
  sendFormattedTrigger(startCode, `Start: ${item.name}`)
  if (!photodiodeAlreadyShown) flashPhotodiode()
  startPlaybackTimer(item)
}

const onMediaPlaying = () => {
  if (!hasMediaStarted && isRunning.value) {
    hasMediaStarted = true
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
  autoTransition: configAutoTransition.value,
  transitionTimeS: Number(transitionTime.value) || 0,
  blackscreen: configBlackscreen.value,
  photodiode: configPhotodiode.value,
  pauseEnabled: configPauseEnabled.value,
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
    playlist: selectedPlaylist.value,
    trigger_group: selectedGroup.value,
    playlist_name: playlistName,
    settings: currentSettings(),
    udp_target: engineInfo.value.udpTarget || ''
  })
  isStarting.value = false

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

  needsManualNext.value = (!item.duration || item.duration <= 0)

  if (!isTimedMedia(item)) {
    await nextTick()
    if (item.type === 'IMAGE') {
      const img = presentationContainer.value?.querySelector('img.media-element')
      try { await img?.decode() } catch {}
    }
    if (token !== stimulusToken || !isRunning.value) return
    if (configPhotodiode.value) showPhotodiode.value = true
    await afterNextPaint()
    if (token !== stimulusToken || !isRunning.value) return
    if (configPhotodiode.value) setTimeout(() => { showPhotodiode.value = false }, 100)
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
      lastFrameTime = now; activeTimer = requestAnimationFrame(tick); return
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

    activeTimer = requestAnimationFrame(tick)
  }
  activeTimer = requestAnimationFrame(tick)
}

const onManualNext = () => {
  if (isBlackscreenActive.value) {
    isBlackscreenActive.value = false; currentIndex.value++; runCurrentStimulus(); return
  }
  if (isManualTransitioning.value) return
  if (configBlackscreen.value || !configAutoTransition.value) { onMediaEnded(); return }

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
  if (activeTimer) cancelAnimationFrame(activeTimer)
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
  isRunning.value = false; isCompleted.value = true; clearInterval(timerInterval)
  addLog(t('views.session_control.session_completed'))
  finishRun('COMPLETED')
  planCard.value?.stop()
}

const resetSession = async () => {
  await resetRun()
  isCompleted.value = false; currentIndex.value = 0; sessionDuration.value = 0; clearLog()
  triggerProblems.value = 0; runStartPerf = 0
}

const togglePause = () => {
  if (isPaused.value) {
    if (configPauseEnabled.value) {
      const code = getTriggerChar(rolePauseEnd.value); sendFormattedTrigger(code, `Pause End`)
    }
    const media = document.querySelectorAll('.media-element, audio'); media.forEach(m => { if (m.play) m.play() })
    isPaused.value = false; lastFrameTime = performance.now(); startGlobalTimer()
    addLog(t('views.session_control.log_resumed'))
  } else {
    if (configPauseEnabled.value) {
      const code = getTriggerChar(rolePauseStart.value); sendFormattedTrigger(code, `Pause Start`)
    }
    const media = document.querySelectorAll('.media-element, audio'); media.forEach(m => { if (m.pause) m.pause() })
    isPaused.value = true; clearInterval(timerInterval)
    addLog(t('views.session_control.log_paused'))
  }
}

const stopEngine = () => {
  stimulusToken++
  showPhotodiode.value = false
  isRunning.value = false; isPaused.value = false; isCompleted.value = false; isBlackscreenActive.value = false
  needsManualNext.value = false; isManualTransitioning.value = false; clearInterval(timerInterval)
  if (activeTimer) cancelAnimationFrame(activeTimer)
  const media = document.querySelectorAll('.media-element, audio'); media.forEach(m => { if (m.pause) { m.pause(); m.currentTime = 0; } })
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

onUnmounted(() => {
  window.removeEventListener('keydown', handleKeydown); document.removeEventListener('fullscreenchange', handleFullscreenChange)
  clearInterval(timerInterval); if (activeTimer) cancelAnimationFrame(activeTimer)
  if (isRunning.value) stopEngine()
  disconnectEngineWS()
})
</script>

<style scoped>
.control-page { padding-bottom: var(--space-8); }
.control-grid { display: grid; grid-template-columns: minmax(320px, 1fr) 2fr; gap: var(--space-6); }
.control-grid :deep(.card) { margin-bottom: 0; }
.control-column { display: flex; flex-direction: column; gap: var(--space-4); }

.locked-banner { background-color: var(--accent-subtle); color: var(--accent-text); padding: var(--space-3) var(--space-4); border-radius: var(--radius); border: 1px solid var(--accent-border); font-size: var(--fs-base); line-height: 1.45; }

.control-buttons { display: flex; gap: var(--space-3); padding: var(--space-4); }
.control-buttons .btn { flex: 1; min-height: 48px; font-size: var(--fs-md); }

.status-grid { display: grid; grid-template-columns: 1fr 1fr; gap: var(--space-4); }
.status-stack { display: flex; flex-direction: column; gap: var(--space-2); }
.status-lg { font-size: var(--fs-lg); padding: var(--space-3); }
.engine-connected { background: var(--success-subtle); color: var(--success-text); border-color: var(--success-border); }
.engine-connecting { background: var(--warning-subtle); color: var(--warning-text); border-color: var(--warning-border); }
.engine-disconnected { background: var(--danger-subtle); color: var(--danger-text); border-color: var(--danger-border); }
.elapsed-card { margin: 0; padding: var(--space-3); display: flex; flex-direction: column; justify-content: center; }
.elapsed-card .metric-label { margin-bottom: var(--space-1); }
.elapsed-card .metric-value { font-size: var(--fs-3xl); }
.faint { opacity: 0.75; font-weight: var(--fw-normal); }
.log-terminal { flex-grow: 1; }

.presentation-container {
  width: 100%; aspect-ratio: 16 / 9; height: auto; min-height: 280px; max-height: 70vh;
  padding: 0; background: #000; display: flex; align-items: center; justify-content: center;
  position: relative; overflow: hidden; border-radius: 0; border-color: #000;
}
.presentation-container:-webkit-full-screen { width: 100vw; height: 100vh; max-height: none; aspect-ratio: auto; border-radius: 0; }
.presentation-container:fullscreen { width: 100vw; height: 100vh; max-height: none; aspect-ratio: auto; border-radius: 0; }

.btn-fullscreen { position: absolute; top: 10px; right: 10px; z-index: 100; opacity: 0.5; transition: opacity 0.3s; }
.btn-fullscreen:hover, .btn-fullscreen:focus-visible { opacity: 1; }
.exit-fullscreen { opacity: 0.8; }

.media-wrapper, .blackscreen-wrapper, .audio-wrapper { width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; position: relative; }
.media-element { max-width: 100%; max-height: 100%; object-fit: contain; }
.custom-text { color: #fff; font-size: 2.5rem; text-align: center; padding: 40px; }
.audio-placeholder { color: #fff; font-size: 1.5rem; font-style: italic; }
.hidden-audio { display: none; }

.photodiode-sync { position: absolute; bottom: 0; right: 0; width: 80px; height: 80px; background-color: #ffffff; z-index: 100; }

.complete-message { text-align: center; color: var(--terminal-ok); }
.complete-message h2 { color: inherit; }
.btn-reset { margin-top: var(--space-4); }
.btn-next { position: absolute; bottom: 20px; right: 20px; z-index: 10; min-height: 48px; padding: 0 var(--space-6); font-size: var(--fs-lg); box-shadow: var(--shadow-lg); }

@media (max-width: 1100px) { .control-grid { grid-template-columns: 1fr; } }
</style>
