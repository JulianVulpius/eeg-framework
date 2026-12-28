import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { engineConnection, engineInfo } from '@/services/engineApi'
import { validateValue } from '@/utils/forms/metadataValues'
import { preflightState } from '@/utils/sessions/preflight'
import { pulseCheck } from '@/utils/signals/recordingPlan'

const TRANSITION_TIME = { expected_data_type: 'FLOAT', min_value: 0 }

export function usePreflightChecks ({ session, playlist, group, planned, presentationFlow, markerRoles, media, pulsePlan, isAlone }) {
  const { t } = useI18n()
  const say = (key, params = {}) => t(`views.session_control.${key}`, params)
  const isConnected = computed(() => engineConnection.value === 'connected')
  const pulse = computed(() => pulseCheck({ ...pulsePlan.value, sessionId: session.value }, t))

  const playlistHint = () => {
    if (planned.suggested.value && planned.suggested.value === playlist.value) return say('suggested_last')
    return (planned.plan.value?.planned.length > 1 && planned.current.value?.name) || null
  }
  const choiceLabel = (key, isChosen, other) => {
    if (other) return say(`${key}_other`, { name: other })
    return say(isChosen ? key : `${key}_todo`)
  }
  const checkPlaylist = () => ({
    key: 'playlist', go: '#control-playlist', ok: !!playlist.value, todo: true, warn: !!planned.otherPlaylist.value,
    label: choiceLabel('preflight_playlist', playlist.value, planned.otherPlaylist.value), hint: playlistHint()
  })
  const checkFlow = () => presentationFlow.plannedFlow.value && {
    key: 'flow', go: 'options', ok: true, warn: presentationFlow.differs.value,
    label: t(`presentation_flow.check${presentationFlow.differs.value ? '_differs' : ''}`)
  }
  const transitionProblem = computed(() => (presentationFlow.hasTransitions.value
    ? validateValue(TRANSITION_TIME, presentationFlow.flow.value.transitionTimeS, true, t) : ''))
  const checkTransition = () => transitionProblem.value && {
    key: 'transition', go: 'options', ok: false, label: `${say('transition_time')}: ${transitionProblem.value}`
  }
  const checkGroup = () => ({
    key: 'group', go: '#control-group', ok: !!group.value, todo: true, warn: !!planned.otherGroup.value,
    label: choiceLabel('preflight_group', group.value, planned.otherGroup.value)
  })
  const checkRoles = () => group.value && {
    key: 'roles', go: 'markers', ok: markerRoles.areAssigned.value, todo: true,
    label: choiceLabel('preflight_roles', markerRoles.areAssigned.value)
  }
  const checkMedia = () => {
    if (!playlist.value) return null
    if (media.failed.value.length) {
      return {
        key: 'media',
        ok: false,
        go: 'media',
        label: say('preflight_media_failed', { names: media.failedNames.value }),
        hint: say('preflight_again')
      }
    }
    return {
      key: 'media', ok: media.isDone.value, waiting: !media.isDone.value,
      label: say('preflight_media', { loaded: media.loaded.value, total: media.total.value })
    }
  }
  const engineLabel = () => {
    if (isConnected.value) return say('preflight_engine')
    return say(engineConnection.value === 'connecting' ? 'engine_connecting' : 'preflight_engine_missing')
  }
  const checkEngine = () => ({
    key: 'engine', ok: isConnected.value, waiting: engineConnection.value === 'connecting',
    warn: isConnected.value && !!engineInfo.value.udp?.error, label: engineLabel(),
    hint: engineInfo.value.udpTarget ? say('engine_target', { target: engineInfo.value.udpTarget }) : null
  })
  const checkPulse = () => pulse.value && { ...pulse.value, go: session.value ? 'record' : '#control-session' }
  const checkCodes = () => {
    const conflicts = markerRoles.conflicts.value
    return {
      key: 'codes', go: 'markers', ok: true, warn: conflicts.length > 0,
      label: conflicts.length ? say('preflight_codes_conflict', { count: conflicts.length }) : say('preflight_codes_ok'),
      hint: conflicts.map(conflict => `${conflict.stimulus}: ${conflict.code} = ${conflict.usedBy}`).join(' · ') || null
    }
  }
  const isDecided = computed(() => session.value !== undefined)
  const checkSession = () => {
    if (!isDecided.value) return { key: 'session', go: '#control-session', ok: false, todo: true, label: say('preflight_session_todo') }
    if (planned.state.value === 'failed') {
      return { key: 'session', go: 'plan', ok: false, label: say('preflight_plan_failed'), hint: say('preflight_again') }
    }
    return {
      key: 'session', go: '#control-session', ok: planned.state.value === 'ready', waiting: planned.state.value === 'loading',
      warn: !session.value, label: say(session.value ? 'preflight_session' : 'preflight_no_session')
    }
  }
  const checkView = () => session.value && isAlone.value && {
    key: 'view', go: 'fullscreen', ok: true, warn: true, label: say('preflight_view'), hint: say('preflight_view_hint')
  }

  const checks = computed(() => [
    checkPlaylist(), checkFlow(), checkTransition(), checkGroup(), checkRoles(), checkMedia(), checkEngine(), checkPulse(), checkCodes(),
    checkSession(), checkView()
  ].filter(Boolean))
  const openCount = computed(() => checks.value.filter(check => !['ok', 'warn'].includes(preflightState(check))).length)
  const isReady = computed(() => Boolean(
    isDecided.value && playlist.value && group.value && markerRoles.areAssigned.value && !transitionProblem.value
    && isConnected.value && pulse.value?.ok !== false
    && planned.state.value === 'ready' && !media.failed.value.length && media.isDone.value))

  return { checks, openCount, isReady }
}
