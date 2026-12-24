import { useAuth } from '@/composables/useAuth'

const KEY = 'eeg-export'

const read = () => {
  try { return JSON.parse(localStorage.getItem(KEY)) || {} } catch { return {} }
}

export function useExportMemory () {
  const auth = useAuth()
  const place = (study) => `${auth.user.value?.id ?? ''}|${study || 'all'}`

  const rememberExport = (study, settings, sessions) => {
    const all = read()
    all[place(study)] = { at: new Date().toISOString(), sessions, settings }
    try { localStorage.setItem(KEY, JSON.stringify(all)) } catch {}
  }

  const recallExport = (study) => {
    const found = read()[place(study)]
    return found?.settings && found.at ? found : null
  }

  return { rememberExport, recallExport }
}
