import { plainCode } from '@/utils/participants/invitation'

export const ENROLMENT_FIELDS = ['firstname', 'lastname', 'birthday', 'gender']
export const POLL_PHONE = 4000
export const POLL_TEAM = 5000

const KEY = 'eeg-enrolment'

export function recallEnrolment () {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) || 'null')
    return saved && typeof saved.code === 'string' ? saved : null
  } catch { return null }
}

export function keepEnrolment (code, token = '') {
  try { localStorage.setItem(KEY, JSON.stringify({ code: plainCode(code), token })) } catch {}
}

export const sameCode = (one, other) => !!plainCode(one) && plainCode(one) === plainCode(other)

export function personLine (row) {
  return [row.firstname, row.lastname].filter(Boolean).join(' ')
}
