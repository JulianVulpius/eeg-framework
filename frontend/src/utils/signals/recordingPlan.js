import { triggerStatus } from '@/utils/sessions/presentation'

export const LSL_AUTO_KEY = 'eeg.lsl.auto_with_presentation'
export const PLAN_KEYS = { pulse: 'eeg.plan.pulse', lsl: 'eeg.plan.lsl' }

export function markerTestText(answer, { code, target, time }, t) {
  if (!answer.sent || !answer.acked) return { ok: false, text: t('plan.recorder.test_not_sent', { error: answer.error || '' }) }
  const isLslMissing = triggerStatus(answer) === 'lsl_failed'
  if (!answer.ok && !isLslMissing) return { ok: false, text: t('plan.recorder.test_failed', { target, error: answer.error || '' }) }
  const parts = []
  if (answer.udp !== 'off' && target) parts.push(t('plan.recorder.test_sent', { code, target, time }))
  if (isLslMissing) parts.push(t('plan.recorder.test_lsl_failed', { code }))
  else if (answer.lslTime !== null && answer.lslTime !== undefined) parts.push(t('plan.recorder.test_lsl', { code }))
  if (!parts.length) parts.push(t('plan.recorder.test_nowhere'))
  return { ok: answer.ok, text: parts.join(' ') }
}

export function pulseCheck({ wanted, sessionId, live }, t) {
  if (!wanted) return live ? { key: 'pulse', ok: true, warn: true, label: t('plan.pulse.check_unrecorded') } : null
  if (!sessionId) return { key: 'pulse', ok: false, todo: true, label: t('plan.pulse.check_session') }
  return live
    ? { key: 'pulse', ok: true, label: t('plan.pulse.check_live') }
    : { key: 'pulse', ok: true, warn: true, label: t('plan.pulse.check_waiting') }
}
