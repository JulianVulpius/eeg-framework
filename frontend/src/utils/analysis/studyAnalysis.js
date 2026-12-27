import { fixedNumber } from '@/utils/numberText'
import { isGiven } from '@/utils/values'

export const PROGRESS_STATES = ['complete', 'started', 'empty', 'missing']

const ICONS = { complete: { name: 'check', tone: 'ok' }, started: { name: 'halfCircle', tone: 'warn' }, empty: { name: 'circle', tone: 'muted' },
  missing: { name: 'minus', tone: 'muted' } }

export function stateIcon(state) {
  return ICONS[state] || { name: 'info', tone: 'muted' }
}

export function analysisParams(filters) {
  const params = {}
  if (filters?.event) params.event = filters.event
  if (filters?.group) params.group = filters.group
  if (filters?.pageGroup) params.page_group = filters.pageGroup
  if (filters?.dateFrom) params.date_from = filters.dateFrom
  if (filters?.dateTo) params.date_to = filters.dateTo
  return params
}

export function conditionParams(value) {
  const match = /^(subject|session):(\d+)$/.exec(String(value || ''))
  return match ? { condition_question: match[2], condition_from: match[1] } : {}
}

export function questionCellLabel(cell, { noAnswer = '-', option = (value) => value } = {}) {
  if (!cell) return ''
  if (cell.condition !== undefined && cell.condition !== null) {
    const answer = cell.condition === '' ? noAnswer : option(cell.condition)
    return `${answer} · ${phaseLabel({ ...cell, group: '' })}`
  }
  return cell.group ? phaseLabel(cell) : (cell.phase || '')
}

export function formatNumber(value, digits = 2) {
  if (!isGiven(value) || !Number.isFinite(Number(value))) return '-'
  const number = Number(value)
  return Number.isInteger(number) && digits > 0 && Math.abs(number) >= 1000 ? String(number) : fixedNumber(number, digits)
}

export function percent(count, total) {
  const n = Number(total)
  return n > 0 ? Math.round((Number(count) / n) * 100) : 0
}

export function categoryRows(summary) {
  const total = summary?.n || 0
  return Object.entries(summary?.counts || {}).map(([option, count]) => ({ option, count, pct: percent(count, total) }))
}

export function rankRows(summary) {
  return Object.entries(summary?.ranks || {}).map(([option, rank]) => ({ option, rank }))
}

export function phaseLabel(cell) {
  if (!cell) return ''
  return `${cell.phase_order ? `${cell.phase_order}. ` : ''}${cell.phase || ''}${cell.group ? ` (${cell.group})` : ''}`
}

export function phaseCounts(counts) {
  return PROGRESS_STATES.filter(state => counts?.[state]).map(state => ({ state, count: counts[state] }))
}

export function groupCounts(group) {
  const total = {}
  for (const phase of group?.phases || []) {
    for (const state of PROGRESS_STATES) total[state] = (total[state] || 0) + (phase.counts?.[state] || 0)
  }
  return total
}

export function progressShares(counts) {
  const parts = PROGRESS_STATES.map(state => ({ state, count: Number(counts?.[state] || 0) })).filter(part => part.count > 0)
  const total = parts.reduce((sum, part) => sum + part.count, 0)
  if (!total) return []
  let used = 0
  return parts.map((part, index) => {
    const isLast = index === parts.length - 1
    const pct = Math.round((isLast ? 100 - used : (part.count / total) * 100) * 10) / 10
    used += pct
    return { ...part, pct }
  })
}
