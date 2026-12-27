import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { engineConnection, engineInfo } from '@/services/engineApi'
import { fixedNumber } from '@/utils/numberText'

const failed = (text, title = '') => ({ tone: 'error', icon: 'alert', text, title })
const warned = (text, title = '') => ({ tone: 'warn', icon: 'alert', text, title })
const busy = (text, title = '') => ({ tone: 'idle', icon: 'refresh', text, title })
const fine = (text, title = '') => ({ tone: 'ok', icon: 'check', text, title })

export function useDeskState ({ items, run, session, isRunning, isPaused, storing, logs, problems }) {
  const { t } = useI18n()
  const say = (key, ...params) => t(`views.session_control.${key}`, ...params)

  const shownIndex = computed(() => run.progress.value?.index ?? run.index.value)
  const shownItem = computed(() => items.value[shownIndex.value] || null)

  const sentence = computed(() => {
    if (run.isCompleted.value) return engineInfo.value.udpTarget ? say('say_stop_recorder') : ''
    const count = items.value.length
    if (!count) return say('say_choose')
    if (run.wasStopped.value) return say(session.value && storing.runId.value ? 'say_stopped_in_report' : 'say_stopped')
    if (!isRunning.value) return say('say_ready', { n: count, name: items.value[0].name }, count)
    const next = items.value[shownIndex.value + 1]?.name
    if (run.isBlack.value) return say('say_hold', { next: next || '' })
    const now = say(isPaused.value ? 'say_paused' : 'say_now', { name: shownItem.value?.name || '' })
    return `${now} ${next ? say('say_next', { name: next }) : say('say_last')}`
  })

  const roundTrip = () => {
    const ms = engineInfo.value.lastRoundTripMs
    return engineConnection.value === 'connected' && ms != null ? say('round_trip', { ms: fixedNumber(ms, 1) }) : ''
  }
  const engineText = () => say(`engine_${engineConnection.value}`)

  const problemState = () => {
    if (problems.value > 0) return failed(say('trigger_problems', { count: problems.value }, problems.value), roundTrip())
    if (run.mediaProblem.value) return failed(say('state_media_failed', { name: run.mediaProblem.value }))
    const isStoring = storing.saving.value || (isRunning.value && storing.runId.value)
    return storing.syncError.value && isStoring ? failed(say('state_retrying'), storing.syncError.value) : null
  }
  const completedState = () => {
    if (!run.isCompleted.value) return null
    if (!storing.runId.value) return warned(say('state_not_saved'))
    if (storing.syncError.value) return failed(say('log_sync_error', { error: storing.syncError.value }))
    return storing.saving.value || storing.unsyncedCount.value ? busy(say('state_saving')) : fine(say('state_saved'))
  }
  const engineState = () => {
    if (engineConnection.value === 'connecting') return busy(engineText(), roundTrip())
    if (engineConnection.value !== 'connected') return failed(engineText(), roundTrip())
    if (isRunning.value && !storing.runId.value) return warned(say('state_no_run'), roundTrip())
    const isConfirmed = isRunning.value && logs.value.some(entry => entry.status === 'confirmed')
    return fine(isConfirmed ? say('state_markers_ok') : engineText(), roundTrip())
  }
  const state = computed(() => problemState() || completedState() || engineState())

  return { shownItem, sentence, state }
}
