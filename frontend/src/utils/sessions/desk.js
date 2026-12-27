import { readStored, writeStored } from '@/utils/storage'

const key = (name) => `eeg.desk.${name}`

export function loadPanels (name, defaults = []) {
  const saved = readStored(key(name))
  return Array.isArray(saved) ? saved.filter(id => typeof id === 'string') : [...defaults]
}

export const savePanels = (name, open) => writeStored(key(name), open)

export const loadChoice = (name, id) => readStored(key(name))?.[id] ?? null

export function saveChoice (name, id, value) {
  const all = readStored(key(name)) || {}
  if (value == null) delete all[id]
  else all[id] = value
  writeStored(key(name), all)
}
