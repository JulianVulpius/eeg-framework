import { useAuth } from '@/composables/useAuth'
import { onlyStudy } from '@/utils/studies/studies'

const KEY = 'eeg-study'

const read = () => {
  try { return JSON.parse(localStorage.getItem(KEY)) || {} } catch { return {} }
}

export function useStudyMemory () {
  const auth = useAuth()
  const me = () => String(auth.user.value?.id ?? '')

  const rememberStudy = (id) => {
    const all = read()
    if (id) all[me()] = Number(id)
    else delete all[me()]
    try { localStorage.setItem(KEY, JSON.stringify(all)) } catch {}
  }

  const recallStudy = (studies, wanted = null) => {
    const known = (id) => (Array.isArray(studies) ? studies : []).some(study => study.id === id)
    return [Number(wanted), read()[me()], onlyStudy(studies)].find(known) ?? null
  }

  return { rememberStudy, recallStudy }
}
