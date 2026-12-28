import { csvText } from '@/utils/files/csv'
import { localDay } from '@/utils/dates'

const NO_TIME = '-'

function timesOf (startS, durationS, transitionS, { announcesNext, formatDuration, labels }) {
  const startStr = formatDuration(startS)
  const transEndStr = transitionS > 0 ? formatDuration(startS + transitionS) : NO_TIME
  if (durationS <= 0) {
    return {
      startStr, transEndStr, transStartStr: announcesNext ? labels.afterClick(0) : NO_TIME,
      endStr: labels.afterClick(announcesNext ? transitionS : 0)
    }
  }
  return {
    startStr, transEndStr, transStartStr: announcesNext ? formatDuration(startS + durationS - transitionS) : NO_TIME,
    endStr: formatDuration(startS + durationS)
  }
}

export function buildPlaylistSchedule(items, { autoTransition, blackscreen, transitionTime }, formatDuration, labels) {
  const wantedTransitionS = autoTransition && !blackscreen ? Number(transitionTime) || 0 : 0
  const anyTime = labels.dependsOnClick
  let elapsedS = 0
  let waitsForClick = false

  const scheduled = items.map((item, index) => {
    const durationS = Number(item.duration) || 0
    const isUntimed = durationS <= 0
    const isTooShort = !isUntimed && !waitsForClick && durationS / 2 < wantedTransitionS
    const transitionS = isTooShort ? durationS / 2 : wantedTransitionS
    const announcesNext = transitionS > 0 && index < items.length - 1
    const times = waitsForClick
      ? { startStr: anyTime, transEndStr: anyTime, transStartStr: announcesNext ? anyTime : NO_TIME, endStr: anyTime }
      : timesOf(elapsedS, durationS, transitionS, { announcesNext, formatDuration, labels })
    waitsForClick = waitsForClick || isUntimed
    elapsedS += durationS
    return { ...item, ...times, isUntimed, hasOverlapWarning: isTooShort, effectiveTransS: transitionS }
  })

  const total = formatDuration(elapsedS)
  return { items: scheduled, totalExpected: waitsForClick ? `${total}+ (${labels.manual})` : total }
}

export const shortestDuration = (items) => Math.min(...items.map(item => Number(item.duration)).filter(seconds => seconds > 0))

const pad = (n, len = 2) => String(n).padStart(len, '0')

export function formatClock(epochMs) {
  const d = new Date(epochMs)
  return `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}.${pad(d.getMilliseconds(), 3)}`
}

const LOG_CSV_HEADER = [
  'client_time_iso', 'run_elapsed_s', 'kind', 'trigger_value', 'message', 'status', 'roundtrip_ms', 'engine_wall_ns', 'error',
  'warning'
]

const rounded = (value, digits) => (value === null || value === undefined ? null : Number(value.toFixed(digits)))

export const buildLogCsv = (logs) => csvText([LOG_CSV_HEADER, ...[...logs].reverse().map(log => [
  log.iso, rounded(log.runElapsedS, 4), log.kind, log.code, log.msg, log.status, rounded(log.roundTripMs, 2), log.engineWallNs, log.error,
  log.isWarning ? 1 : 0
])])

export function buildLogTxt(logs, { playlistName, udpTarget, statusText }) {
  let content = `EEG Session Export\nDate: ${localDay()}\nPlaylist: ${playlistName}\nUDP target: ${udpTarget || '-'}\n\n[TIME | SESSION_DUR] - [EVENT] [TRIGGER STATUS]\n`
  content += '---------------------------------------------------\n'
  ;[...logs].reverse().forEach(log => {
    const status = log.kind === 'trigger' ? `  ${statusText(log)}` : ''
    content += `[${log.time} | ${log.sessionDur}] ${log.isWarning ? 'WARNING: ' : ''}${log.msg}${status}\n`
  })
  return content
}

export function toTriggerEventPayload(entry) {
  return {
    sequence: entry.sequence,
    kind: entry.kind === 'trigger' ? 'trigger' : 'event',
    trigger_value: entry.code != null ? String(entry.code) : '',
    message: entry.msg || '',
    status: entry.status || '',
    client_time: entry.iso,
    run_elapsed_s: entry.runElapsedS,
    roundtrip_ms: entry.roundTripMs,
    engine_wall_ns: entry.engineWallNs != null ? String(entry.engineWallNs) : '',
    lsl_time: typeof entry.lslTime === 'number' ? entry.lslTime : null,
    error: entry.error || '',
    is_warning: !!entry.isWarning
  }
}

export function triggerStatus(result) {
  if (result?.ok) return 'confirmed'
  if (!result?.sent) return 'not_sent'
  if (!result.acked) return 'unconfirmed'
  return ['sent', 'off'].includes(result.udp) ? 'lsl_failed' : 'udp_failed'
}

export function triggerStatusText(log, t) {
  if (log.status === 'pending') return '…'
  if (log.status === 'confirmed') return log.roundTripMs != null ? `OK ${log.roundTripMs.toFixed(1)} ms` : 'OK'
  if (log.status === 'not_sent') return t('views.session_control.trigger_not_sent')
  if (log.status === 'unconfirmed') return t('views.session_control.trigger_unconfirmed')
  if (log.status === 'udp_failed') return `UDP: ${log.error}`
  if (log.status === 'lsl_failed') return t('views.session_control.trigger_lsl_failed')
  return ''
}

export function triggerStatusIcon(log) {
  return { confirmed: { name: 'check', tone: 'ok' }, not_sent: { name: 'x', tone: 'error' }, unconfirmed: { name: 'alert', tone: 'warn' },
    udp_failed: { name: 'x', tone: 'error' }, lsl_failed: { name: 'x', tone: 'error' } }[log.status] || null
}

export function stimulusStartCode(item, fallbackCode) {
  const own = item && item.trigger_code != null ? String(item.trigger_code).trim() : ''
  return own || fallbackCode
}

export function findTriggerCodeConflicts(items, otherCodes) {
  const used = Object.entries(otherCodes)
    .filter(([, code]) => code != null && String(code).trim() !== '')
    .map(([label, code]) => [label, String(code).trim()])
  const conflicts = []
  const seen = new Set()
  for (const item of items) {
    const code = item && item.trigger_code != null ? String(item.trigger_code).trim() : ''
    if (!code || seen.has(`${item.id}:${code}`)) continue
    const match = used.find(([, value]) => value === code)
    if (match) {
      conflicts.push({ stimulus: item.name, code, usedBy: match[0] })
      seen.add(`${item.id}:${code}`)
    }
  }
  return conflicts
}
