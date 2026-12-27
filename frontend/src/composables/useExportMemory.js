import { useAuth } from '@/composables/useAuth'
import { readStored, writeStored } from '@/utils/storage'

const KEY = 'eeg-export'

const read = () => readStored(KEY) || {}

export function useExportMemory () {
  const auth = useAuth()
  const place = (study) => `${auth.user.value?.id ?? ''}|${study || 'all'}`

  const rememberExport = (study, settings, sessions) => {
    const all = read()
    all[place(study)] = { at: new Date().toISOString(), sessions, settings }
    writeStored(KEY, all)
  }

  const recallExport = (study) => {
    const found = read()[place(study)]
    return found?.settings && found.at ? found : null
  }

  return { rememberExport, recallExport }
}
