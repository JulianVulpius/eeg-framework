import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { sendWSTrigger } from '@/services/engineApi'
import { rightNow } from './useRunLog'

const statusOf = (result) => {
  if (result.ok) return 'confirmed'
  if (!result.sent) return 'not_sent'
  return result.acked ? 'udp_failed' : 'unconfirmed'
}

export function useMarkerSender ({ log, session, runId, isRunning, markChanged }) {
  const { t } = useI18n()
  const problems = ref(0)
  let isLogErrorKnown = false

  const send = (code, description) => {
    const sentAt = rightNow()
    const sending = sendWSTrigger(code, description, { session_id: session.value, run_id: runId.value })
    const entry = log.add(t('views.session_control.log_trigger_sent', { code, desc: description }), false, {
      kind: 'trigger', code, status: 'pending'
    }, sentAt)
    sending.then(result => note(entry, result))
  }

  const note = (entry, result) => {
    entry.roundTripMs = result.roundTripMs
    entry.engineWallNs = result.engineWallNs ?? null
    entry.lslTime = result.lslTime ?? null
    entry.error = result.error
    if (result.logError && !isLogErrorKnown) {
      isLogErrorKnown = true
      log.add(`Engine: ${result.logError}`, true)
    }
    entry.status = statusOf(result)
    if (!result.ok) {
      entry.isWarning = true
      if (isRunning.value) problems.value++
    }
    markChanged(entry)
  }

  const begin = () => {
    problems.value = 0
    isLogErrorKnown = false
  }

  return { problems, send, begin }
}
