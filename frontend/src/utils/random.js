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
