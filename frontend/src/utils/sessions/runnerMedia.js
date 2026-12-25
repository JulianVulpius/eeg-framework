const INLINE_DOCUMENT = /\.(pdf|txt)$/i

export function isInlineDocument(media) {
  const name = String(media?.name || media?.url || '')
  return INLINE_DOCUMENT.test(name.split('?')[0])
}

export function createSlideshow(count, { wrap = false } = {}) {
  const seen = new Set(count > 0 ? [0] : [])
  let index = 0
  const go = (target) => {
    if (count <= 0) return index
    if (wrap) target = ((target % count) + count) % count
    index = Math.min(Math.max(target, 0), count - 1)
    seen.add(index)
    return index
  }
  return {
    get index() { return index },
    get seen() { return seen.size },
    get allSeen() { return count === 0 || seen.size >= count },
    get atEnd() { return index >= count - 1 },
    get atStart() { return index <= 0 },
    next: () => go(index + 1),
    prev: () => go(index - 1),
    go
  }
}
