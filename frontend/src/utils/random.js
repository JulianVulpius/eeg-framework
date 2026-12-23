export function randomInt(maxExclusive) {
  if (globalThis.crypto?.getRandomValues) {
    const limit = Math.floor(0x100000000 / maxExclusive) * maxExclusive
    const buf = new Uint32Array(1)
    do { globalThis.crypto.getRandomValues(buf) } while (buf[0] >= limit)
    return buf[0] % maxExclusive
  }
  return Math.floor(Math.random() * maxExclusive)
}

export function shuffle(items, randomIntFn = randomInt) {
  const result = [...items]
  for (let i = result.length - 1; i > 0; i--) {
    const j = randomIntFn(i + 1)
    ;[result[i], result[j]] = [result[j], result[i]]
  }
  return result
}

export function allocateToGroups(subjectIds, groupIds, randomIntFn = randomInt) {
  if (!groupIds.length) return []
  const subjects = shuffle(subjectIds, randomIntFn)
  const groups = shuffle(groupIds, randomIntFn)
  return subjects.map((subject, i) => ({ subject, group: groups[i % groups.length] }))
}

export function seededRandomInt(seed) {
  let state = 2166136261
  for (const char of String(seed)) state = Math.imul(state ^ char.codePointAt(0), 16777619) >>> 0
  const next = () => {
    state = (state + 0x6D2B79F5) >>> 0
    let mixed = Math.imul(state ^ (state >>> 15), 1 | state)
    mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed
    return (mixed ^ (mixed >>> 14)) >>> 0
  }
  return (maxExclusive) => Math.floor((next() / 0x100000000) * maxExclusive)
}
