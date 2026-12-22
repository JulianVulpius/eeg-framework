export function freeCodes (definitions, count = 1) {
  const used = new Set((definitions || []).map(entry => String(entry.trigger_character).trim()))
  const free = []
  for (let code = 1; code <= 255 && free.length < count; code++) {
    if (!used.has(String(code))) free.push(String(code))
  }
  return free
}
