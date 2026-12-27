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
  if (row.link?.done) return 'link_done'
  if (row.state === 'complete' || row.filled) return 'lab_done'
  if (row.take_home?.created_at) return 'waiting'
  if (row.link) return row.link.ended ? 'link_ended' : 'linked'
  if (row.state === 'started') return 'lab'
  return 'open'
}

export function selectable (row, phases) {
  return !!phases?.[row.phase]?.usable && !!row.allowed
}

export function rowsOf (overview, order) {
  const phases = overview?.phases || {}
  return (overview?.rows || [])
    .filter(row => row.order === order)
    .map(row => ({
      ...row, key: `${row.subject}:${row.phase}`, status: rowState(row, phases),
      selectable: selectable(row, phases), group_name: phases[row.phase]?.group_name || ''
    }))
    .sort((a, b) => String(a.identifier).localeCompare(String(b.identifier), undefined, { numeric: true }) ||
      String(a.group_name).localeCompare(String(b.group_name)))
}

const SENT = ['answered', 'waiting', 'linked', 'link_ended', 'link_done']
export const missing = (rows) => rows.filter(row => row.selectable && ['waiting', 'linked', 'link_ended'].includes(row.status))
export const reminded = (rows) => missing(rows).filter(row => row.status !== 'link_ended')
export const wayOf = (rows) => {
  const ways = new Set(rows.map(row => (row.status === 'linked' ? 'link' : 'file')))
  return ways.size > 1 ? 'both' : [...ways][0] || 'file'
}

export function startOrder (overview) {
  const usable = appointments(overview).filter(option => option.usable)
  const createdAt = (row) => row.take_home?.created_at || row.link?.created_at || ''
  const since = (option) => reminded(rowsOf(overview, option.order)).map(createdAt).sort().at(-1)
  const open = usable
    .map((option) => [option, since(option)])
    .filter(([, day]) => day !== undefined)
    .sort((a, b) => b[1].localeCompare(a[1]) || b[0].order - a[0].order)
  return (open[0]?.[0] || usable[0] || appointments(overview)[0] || { order: null }).order
}

export function suggested (rows) {
  if (rows.some(row => ['lab', 'lab_done'].includes(row.status)) && !rows.some(row => SENT.includes(row.status))) return []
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

export const chosenItems = (rows, chosen) =>
  rows.filter(row => chosen.includes(row.key) && row.selectable).map(row => ({ subject: row.subject, phase: row.phase }))

export function filesRequest (rows, chosen, replyTo, note, mail = null) {
  return {
    items: chosenItems(rows, chosen),
    reply_to: String(replyTo || '').trim(),
    note: String(note || '').trim(),
    ...(mail ? { mail } : {})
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

export function problemText (data, t, te) {
  const key = `take_home.problem.${data?.code}`
  return data?.code && te(key) ? t(key, data.params || {}) : (data?.detail || data?.message || '')
}

const PLACE = { error: 0, ok: 1, nothing: 2 }
export const problemsFirst = (rows) =>
  [...rows].sort((a, b) => PLACE[answerOutcome(a)] - PLACE[answerOutcome(b)])

export function answerOutcome (row) {
  if (row.status === 'skipped') return 'nothing'
  if (row.status !== 'ok') return 'error'
  return row.summary.save ? 'ok' : 'nothing'
}

export function replyAddressOk (value) {
  const text = String(value || '').trim()
  return text === '' || /^[^\s@<>"]+@[^\s@<>"]+\.[^\s@<>"]+$/.test(text)
}

export function mailTemplate ({ study, n, reply, deadline, kind = 'first', way = 'file' }, t) {
  const back = reply ? t('take_home.mail_back_to', { address: reply }) : t('take_home.mail_back_reply')
  const steps = [
    `1. ${t(kind === 'reminder' ? 'take_home.mail_step_open_again' : 'take_home.mail_step_open')}`,
    `2. ${t('take_home.mail_step_fill')}`,
    `3. ${back}`,
    '',
    t('take_home.mail_code')
  ]
  const text = {
    first: [t('take_home.mail_intro', { study }), '', ...steps],
    reminder: [
      t('take_home.mail_remind', { study }), '', t(`take_home.mail_remind_${way}`), ...(way === 'file' ? ['', ...steps] : []),
      '', t('take_home.mail_remind_lost')
    ],
    link: [t('take_home.mail_link', { study }), '', t('take_home.mail_link_place'), '', t('take_home.mail_link_how')]
  }[kind]
  const until = deadline ? [t('take_home.mail_until', { date: deadline })] : []
  const lines = [t('take_home.mail_hello'), '', ...text, ...until, '', t('take_home.mail_thanks')]
  const subject = t(kind === 'reminder' ? 'take_home.mail_subject_remind' : 'take_home.mail_subject_text', { study, n })
  return { subject, body: lines.join('\n') }
}

export const mailLink = (subject, body) =>
  `mailto:?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(String(body).replace(/\r?\n/g, '\r\n'))}`
