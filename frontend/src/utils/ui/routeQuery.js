export function queryId (value) {
  const raw = Array.isArray(value) ? value[0] : value
  const text = String(raw ?? '').trim()
  if (!/^[0-9]{1,15}$/.test(text)) return null
  const number = Number(text)
  return number > 0 ? number : null
}
