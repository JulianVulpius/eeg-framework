
export function formatFileTime(seconds) {
  if (seconds === null || seconds === undefined || !Number.isFinite(Number(seconds))) return '-'
  const totalMs = Math.max(0, Math.round(Number(seconds) * 1000))
  const ms = String(totalMs % 1000).padStart(3, '0')
  const total = Math.floor(totalMs / 1000)
  const h = Math.floor(total / 3600)
  const m = Math.floor((total % 3600) / 60)
  const s = String(total % 60).padStart(2, '0')
  return h > 0 ? `${h}:${String(m).padStart(2, '0')}:${s}.${ms}` : `${m}:${s}.${ms}`
}

export function verdict(summary) {
  if (!summary) return 'empty'
  if (!summary.file_triggers && !summary.log_triggers) return 'empty'
  if (!summary.aligned) return 'unaligned'
  return summary.missing === 0 && summary.extra === 0 ? 'ok' : 'problems'
}

export function visibleRows(rows, onlyProblems) {
  return onlyProblems ? (rows || []).filter(r => r.result !== 'ok') : (rows || [])
}

export function isAnalysable(fileName) {
  return /\.(csv|tsv|txt|bdf|edf)$/i.test(fileName || '')
}
