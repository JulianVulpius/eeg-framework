export function readStored (key) {
  try { return JSON.parse(localStorage.getItem(key)) || null } catch { return null }
}

export function writeStored (key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)) } catch {}
}
