export function normalize (text) {
  return String(text ?? '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim()
}

export function wordScore (text, word) {
  if (!word) return 0
  if (text.startsWith(word)) return 3
  const at = text.indexOf(word)
  if (at === -1) return word.includes('-') ? wordScore(text, word.replace(/-/g, '')) : 0
  return /[\s\-_/.,(]/.test(text[at - 1]) ? 2 : 1
}

export function entryScore (entry, words) {
  const label = normalize(entry.label)
  const context = normalize(entry.context)
  const also = normalize(entry.also)
  let total = 0
  for (const word of words) {
    const inLabel = wordScore(label, word)
    const inContext = inLabel ? 0 : Math.min(wordScore(context, word) || wordScore(also, word), 1)
    if (!inLabel && !inContext) return 0
    total += inLabel * 10 + inContext
  }
  if (label.startsWith(words.join(' '))) total += 5
  return total
}

export function searchEntries (entries, query, limit = 12) {
  const words = normalize(query).split(/\s+/).filter(Boolean)
  if (!words.length) return []
  return entries
    .map((entry, index) => ({ entry, index, score: entryScore(entry, words) }))
    .filter(hit => hit.score > 0)
    .sort((a, b) => b.score - a.score || a.index - b.index)
    .slice(0, limit)
    .map(hit => hit.entry)
}

export function pageEntries ({ menu = [], extraPages = [], t, canOpen = () => true }) {
  const entries = []
  const seen = new Set()
  const add = (route, labelKey, context, also = '') => {
    if (seen.has(route) || !canOpen(route)) return
    seen.add(route)
    entries.push({ kind: 'page', label: t(labelKey), context, route, ...(also ? { also } : {}) })
  }
  const addItem = (item, context) => {
    if (!item.pages) return add(item.route, item.labelKey, context, item.also)
    const here = t(item.labelKey)
    if (item.match) add(item.route, item.labelKey, context, item.also)
    item.pages.forEach((page, i) => {
      const same = page.labelKey === item.labelKey
      const also = i || item.match ? page.also : [page.also, item.also].filter(Boolean).join(' ')
      addItem({ ...page, also }, same ? context : here)
    })
  }
  for (const section of menu) section.items.forEach(item => addItem(item, t(section.titleKey)))
  for (const page of extraPages) add(page.route, page.labelKey, '', page.also)
  return entries
}

export function recordEntries ({ studies = [], subjects = [], devices = [], studyContext = '', subjectContext = '', deviceContext = '' }) {
  return [
    ...studies.map(study => ({ kind: 'study', label: study.name, context: studyContext, route: `/events/${study.id}` })),
    ...subjects.map(subject => ({
      kind: 'subject', label: subject.identifier, context: subjectContext,
      route: { path: '/masterdata/subjects', query: { search: subject.identifier } }
    })),
    ...devices.filter(device => device.is_active !== false && device.name).map(device => ({
      kind: 'device', label: device.name, context: deviceContext,
      route: { path: '/masterdata/device-models', query: { search: device.name } }
    }))
  ]
}
