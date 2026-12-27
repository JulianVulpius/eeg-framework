import { plainCode } from '@/utils/participants/invitation'
import { readStored, writeStored } from '@/utils/storage'

export const ENROLMENT_FIELDS = ['firstname', 'lastname', 'birthday', 'gender']
export const POLL_PHONE = 4000
export const POLL_TEAM = 5000

const KEY = 'eeg-enrolment'

export function recallEnrolment () {
  const saved = readStored(KEY)
  return typeof saved?.code === 'string' ? saved : null
}

export const keepEnrolment = (code, token = '') => writeStored(KEY, { code: plainCode(code), token })

export const sameCode = (one, other) => !!plainCode(one) && plainCode(one) === plainCode(other)
