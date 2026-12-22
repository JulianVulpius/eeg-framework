const key = (name) => `eeg.desk.${name}`

export function loadPanels (name, defaults = []) {
  try {
    const saved = JSON.parse(localStorage.getItem(key(name)))
    return Array.isArray(saved) ? saved.filter(id => typeof id === 'string') : [...defaults]
  } catch { return [...defaults] }
}

export function savePanels (name, open) {
  try { localStorage.setItem(key(name), JSON.stringify(open)) } catch {}
}

export function loadChoice (name, id) {
  try { return JSON.parse(localStorage.getItem(key(name)))?.[id] ?? null } catch { return null }
}

export function saveChoice (name, id, value) {
  try {
    const all = JSON.parse(localStorage.getItem(key(name))) || {}
    if (value == null) delete all[id]
    else all[id] = value
    localStorage.setItem(key(name), JSON.stringify(all))
  } catch {}
}
