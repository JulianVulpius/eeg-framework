export function appointments (overview) {
  const byOrder = new Map()
  for (const phase of Object.values(overview?.phases || {})) {
    const entry = byOrder.get(phase.order) || { order: phase.order, names: [], usable: false }
    if (phase.page_group_name && !entry.names.includes(phase.page_group_name)) entry.names.push(phase.page_group_name)
    entry.usable = entry.usable || !!phase.usable
    byOrder.set(phase.order, entry)
  }
  return [...byOrder.values()].sort((a, b) => a.order - b.order)
}

export function rowState (row, phases) {
  if (!phases?.[row.phase]?.usable) return 'none'
  if (row.take_home?.imported_at) return 'answered'
  if (row.take_home?.created_at) return 'waiting'
  if (row.state === 'started' || row.state === 'complete') return 'lab'
  return 'open'
}

export function selectable (row, phases) {
  return !!phases?.[row.phase]?.usable && !!row.allowed
}

export function rowsOf (overview, order) {
  const phases = overview?.phases || {}
  return (overview?.rows || [])
    .filter(row => row.order === order)
    .map(row => ({ ...row, key: `${row.subject}:${row.phase}`, status: rowState(row, phases),
                   selectable: selectable(row, phases), group_name: phases[row.phase]?.group_name || '' }))
    .sort((a, b) => String(a.identifier).localeCompare(String(b.identifier), undefined, { numeric: true }) ||
      String(a.group_name).localeCompare(String(b.group_name)))
}

export function suggested (rows) {
  return rows.filter(row => row.selectable && row.status === 'open').map(row => row.key)
}

export function contentOf (overview, order) {
  const phases = Object.values(overview?.phases || {}).filter(phase => phase.order === order && phase.usable)
  const byType = new Map()
  for (const phase of phases) {
    for (const item of phase.left_out || []) {
      const names = byType.get(item.type) || []
      if (item.name && !names.includes(item.name)) names.push(item.name)
      byType.set(item.type, names)
    }
  }
  return {
    pages: Math.max(0, ...phases.map(phase => phase.pages || 0)),
    questions: Math.max(0, ...phases.map(phase => phase.questions || 0)),
    leftOut: [...byType.entries()].map(([type, names]) => ({ type, names })),
    teamPages: Math.max(0, ...phases.map(phase => phase.team_pages || 0))
  }
}

export function filesRequest (rows, chosen, replyTo, note) {
  return {
    items: rows.filter(row => chosen.includes(row.key) && row.selectable).map(row => ({ subject: row.subject, phase: row.phase })),
    reply_to: String(replyTo || '').trim(),
    note: String(note || '').trim()
  }
}

export function answersFormData (files, text, mode, dryRun) {
  const data = new FormData()
  for (const file of files || []) data.append('files', file)
  if (String(text || '').trim()) data.append('text', text)
  data.append('mode', mode === 'overwrite' ? 'overwrite' : 'fill')
  data.append('dry_run', dryRun ? '1' : '0')
  return data
}

export function fileNameOf (disposition, fallback) {
  const match = String(disposition || '').match(/filename="([^"]+)"/)
  return match ? match[1] : fallback
}

export async function blobJson (blob) {
  try {
    return JSON.parse(await blob.text())
  } catch {
    return null
  }
}

export function problemText (data, t, te) {
  const key = `take_home.problem.${data?.code}`
  return data?.code && te(key) ? t(key, data.params || {}) : (data?.detail || data?.message || '')
}

export function answerOutcome (row) {
  if (row.status !== 'ok') return 'error'
  return row.summary.save ? 'ok' : 'nothing'
}

export function replyAddressOk (value) {
  const text = String(value || '').trim()
  return text === '' || /^[^\s@<>"]+@[^\s@<>"]+\.[^\s@<>"]+$/.test(text)
}

export function mailTemplate ({ study, n, reply, deadline }, t) {
  const back = reply ? t('take_home.mail_back_to', { address: reply }) : t('take_home.mail_back_reply')
  const lines = [t('take_home.mail_hello'), '', t('take_home.mail_intro', { study }), '',
    `1. ${t('take_home.mail_step_open')}`, `2. ${t('take_home.mail_step_fill')}`, `3. ${back}`, '', t('take_home.mail_code')]
  if (deadline) lines.push(t('take_home.mail_until', { date: deadline }))
  lines.push('', t('take_home.mail_thanks'))
  return { subject: t('take_home.mail_subject_text', { study, n }), body: lines.join('\n') }
}

export const mailLink = (subject, body) =>
  `mailto:?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(String(body).replace(/\r?\n/g, '\r\n'))}`
