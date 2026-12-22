import { beforeEach, describe, expect, it, vi } from 'vitest'
import { nextTick, ref } from 'vue'

const user = ref({ id: 7 })
const route = { path: '/events', query: {} }
vi.mock('vue-router', () => ({ useRoute: () => route }))
vi.mock('@/composables/useAuth', () => ({ useAuth: () => ({ user }) }))

const { menuFor, placeInMenu, siblingPages } = await import('@/config/menuConfig')
const { useList } = await import('@/composables/useList')
const { useSaveQueue } = await import('@/composables/useSaveQueue')
const { useStudyMemory } = await import('@/composables/useStudyMemory')
const { useDraft } = await import('@/composables/useUnsaved')
const { freeCodes } = await import('@/utils/markerCodes')
const { plainName } = await import('@/utils/names')
const { identifierSeries, nextIdentifier } = await import('@/utils/subjectSeries')
const { ADMIN_PATH, LEARNING_PATH, wayWords } = await import('@/utils/tours')

const people = [
  { id: 1, name: 'P-10', group: 'B' }, { id: 2, name: 'P-9', group: 'A' }, { id: 3, name: 'P-100', group: '' }, { id: 4, name: 'P-1', group: 'A' }
]
const columns = { name: row => row.name, group: row => row.group }

describe('lists: search, order, filter and memory', () => {
  beforeEach(() => { route.query = {} })

  it('sorts numbers inside names as numbers, a second click turns the order round, empty values stay last', () => {
    const list = useList(ref(people), { columns, key: 'order' })
    expect(list.rows.value.map(row => row.name)).toEqual(['P-1', 'P-9', 'P-10', 'P-100'])
    list.sortBy('group')
    expect(list.rows.value.map(row => row.group)).toEqual(['A', 'A', 'B', ''])
    list.sortBy('group')
    expect(list.rows.value.map(row => row.group)).toEqual(['B', 'A', 'A', ''])
  })

  it('finds every word in any column, filters by a column and shows long lists in steps', async () => {
    const many = ref(Array.from({ length: 120 }, (_, i) => ({ id: i, name: `P-${i}`, group: i % 2 ? 'odd' : 'even' })))
    const list = useList(many, { columns, facets: { group: 'group' }, key: 'steps' })
    expect([list.rows.value.length, list.left.value]).toEqual([50, 70])
    list.more()
    expect(list.rows.value.length).toBe(100)
    list.text.value = 'odd p-11'
    await nextTick()
    expect(list.rows.value.map(row => row.name)).toEqual(['P-11', 'P-111', 'P-113', 'P-115', 'P-117', 'P-119'])
    list.clear()
    list.chosen.value.group = 'even'
    await nextTick()
    expect(list.found.value).toBe(60)
    expect(list.choices.value[0].values).toEqual(['even', 'odd'])
  })

  it('remembers search and order of a page for the account, a link with a search word goes first', async () => {
    const first = useList(ref(people), { columns, key: 'kept' })
    first.text.value = 'P-9'
    first.sortBy('group')
    await nextTick()
    const again = useList(ref(people), { columns, key: 'kept' })
    expect([again.text.value, again.order.value.column]).toEqual(['P-9', 'group'])
    route.query = { q: 'P-10' }
    expect(useList(ref(people), { columns, key: 'kept' }).text.value).toBe('P-10')
    route.query = {}
    user.value = { id: 8 }
    expect(useList(ref(people), { columns, key: 'kept' }).text.value).toBe('')
    user.value = { id: 7 }
  })
})

describe('saving at once', () => {
  it('one change waits for the other, a failure is told and the next change still runs', async () => {
    const order = []
    const failed = []
    const { enqueue, busy } = useSaveQueue(async (error) => { failed.push(error.message) })
    const slow = enqueue(async () => { await new Promise(resolve => setTimeout(resolve, 20)); order.push('first') })
    const broken = enqueue(async () => { throw new Error('no') })
    const last = enqueue(async () => { order.push('last') })
    expect(busy.value).toBe(true)
    expect(await Promise.all([slow, broken, last])).toEqual([true, false, true])
    expect([order, failed, busy.value]).toEqual([['first', 'last'], ['no'], false])
  })

  it('a form knows whether it differs from what is stored and can go back', () => {
    vi.spyOn(console, 'warn').mockImplementation(() => {})
    const form = ref({ name: 'A', tags: [1] })
    const { dirty, keep, reset } = useDraft(() => form.value, { apply: value => { form.value = value } })
    expect(dirty.value).toBe(false)
    keep()
    form.value.tags.push(2)
    expect(dirty.value).toBe(true)
    reset()
    expect([form.value, dirty.value]).toEqual([{ name: 'A', tags: [1] }, false])
    vi.restoreAllMocks()
  })
})

describe('adding subjects as a series', () => {
  it('continues the usual way of counting', () => {
    expect(nextIdentifier(['P-001', 'P-009', 'TEST-1'])).toBe('P-010')
    expect(nextIdentifier(['P-099', 'P-100'])).toBe('P-101')
    expect(nextIdentifier([])).toBe('P-001')
    expect(identifierSeries('P-098', 4)).toEqual(['P-098', 'P-099', 'P-100', 'P-101'])
    expect(identifierSeries('Anna', 3)).toEqual([])
    expect(identifierSeries('Anna', 1)).toEqual(['Anna'])
    expect(identifierSeries('P-1', '')).toEqual([])
  })
})

describe('names in front of subjects', () => {
  it('do not say that something came from a template', () => {
    expect(['Vorlage – Befinden jetzt (kurz)', 'Vorlage – Experiment: Reize vergleichen', 'Template – Experiment: comparing stimuli', 'Meine Vorlage – A', null].map(plainName))
      .toEqual(['Befinden jetzt (kurz)', 'Reize vergleichen', 'comparing stimuli', 'Meine Vorlage – A', ''])
  })
})

describe('markers', () => {
  it('proposes codes that nobody uses yet', () => {
    expect(freeCodes([{ trigger_character: '1' }, { trigger_character: ' 3 ' }], 2)).toEqual(['2', '4'])
    expect(freeCodes(Array.from({ length: 255 }, (_, i) => ({ trigger_character: String(i + 1) })), 2)).toEqual([])
  })
})

describe('menu', () => {
  const menu = menuFor(() => true)

  it('a page inside a study, an appointment or a form belongs to the entry of the menu it came from', () => {
    const at = (path) => placeInMenu(menu, path)?.item.labelKey
    expect(at('/events/3')).toBe(at('/events'))
    expect(at('/events/page-groups/3')).toBe(at('/events/page-groups'))
    expect(at('/events/page-groups')).not.toBe(at('/events'))
    expect(at('/metadata/groups/2')).toBe(at('/metadata/definitions'))
    expect(at('/gibt-es-nicht')).toBeUndefined()
  })

  it('pages that belong together appear as tabs, the open one is marked, inside a record there are none', () => {
    const item = placeInMenu(menu, '/events/pages').item
    const pages = siblingPages(item, '/events/pages')
    expect(pages.map(page => page.route)).toEqual(['/events/page-groups', '/events/pages', '/events/components'])
    expect(pages.filter(page => page.active).map(page => page.route)).toEqual(['/events/pages'])
    expect(siblingPages(item, '/events/pages/4')).toEqual([])
  })

  it('an entry disappears only when none of its pages may be opened', () => {
    const only = menuFor(path => path === '/metadata/definitions').flatMap(section => section.items)
    expect(only.map(item => (item.pages || [item]).map(page => page.route))).toEqual([['/metadata/definitions']])
  })
})

describe('the study of this browser', () => {
  it('stays chosen on every page and is forgotten when it is gone', () => {
    const store = {}
    vi.stubGlobal('localStorage', { getItem: key => store[key] ?? null, setItem: (key, value) => { store[key] = value } })
    const { rememberStudy, recallStudy } = useStudyMemory()
    const studies = [{ id: 1 }, { id: 2 }]
    expect(recallStudy(studies)).toBe(null)
    rememberStudy('2')
    expect([recallStudy(studies), recallStudy(studies, 1), recallStudy([{ id: 1 }, { id: 3 }])]).toEqual([2, 1, null])
    user.value = { id: 8 }
    expect(recallStudy(studies)).toBe(null)
    user.value = { id: 7 }
    vi.unstubAllGlobals()
  })
})

describe('learning path for a role with fewer rights', () => {
  it('names the time of what is left and does not promise the rest', () => {
    expect(wayWords('path', LEARNING_PATH.length)).toEqual({ text: 'tour.ways.path.text', n: 40 })
    expect(wayWords('path', 3)).toEqual({ text: 'tour.ways.path.text_part', n: 10 })
    expect(wayWords('admin', ADMIN_PATH.length)).toEqual({ text: 'tour.ways.admin.text', n: 10 })
  })
})

describe('templates', () => {
  const files = import.meta.glob('../../src/**/*.vue', { query: '?raw', import: 'default', eager: true })
  const EVERYWHERE = ['RouterLink', 'RouterView', 'Teleport', 'Transition', 'TransitionGroup', 'KeepAlive', 'Suspense']

  it('every component a template uses is imported there', () => {
    const missing = []
    for (const [file, source] of Object.entries(files)) {
      const script = source.slice(source.lastIndexOf('<script setup'))
      const template = source.slice(0, source.lastIndexOf('</template>'))
      for (const name of new Set([...template.matchAll(/<([A-Z][A-Za-z]+)[\s/>]/g)].map(match => match[1]))) {
        if (!EVERYWHERE.includes(name) && !new RegExp(`(import|const)\\s+(\\{[^}]*)?${name}\\b`).test(script)) missing.push(`${file.split('/').pop()}: ${name}`)
      }
    }
    expect(Object.keys(files).length).toBeGreaterThan(150)
    expect(missing).toEqual([])
  })
})
