import { formatElapsed } from '@/utils/signals/biosignal'
import { finiteOrNull } from '@/utils/values'

export function formatFileTime(seconds) {
  const given = finiteOrNull(seconds)
  if (given === null) return '-'
  const totalMs = Math.max(0, Math.round(given * 1000))
  return `${formatElapsed(Math.floor(totalMs / 1000))}.${String(totalMs % 1000).padStart(3, '0')}`
}

export function verdict(summary) {
  if (!summary) return 'empty'
  if (!summary.file_triggers && !summary.log_triggers) return 'empty'
  if (!summary.aligned) return 'unaligned'
  return summary.missing === 0 && summary.extra === 0 ? 'ok' : 'problems'
}

export function visibleRows(rows, onlyProblems) {
  return onlyProblems ? (rows || []).filter(row => row.result !== 'ok') : (rows || [])
}

export function isAnalysable(fileName) {
  return /\.(csv|tsv|txt|bdf|edf)$/i.test(fileName || '')
}
