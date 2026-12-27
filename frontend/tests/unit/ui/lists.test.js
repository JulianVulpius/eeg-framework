import { beforeEach, describe, expect, it, vi } from 'vitest'
import { nextTick, ref } from 'vue'
import { useList } from '@/composables/useList'
import { useSaveQueue } from '@/composables/useSaveQueue'
import { keepsInput, useDraft, wouldLoseData } from '@/composables/useUnsaved'

const user = ref({ id: 7 })
const route = { path: '/events', query: {} }
vi.mock('vue-router', () => ({ useRoute: () => route }))
vi.mock('@/composables/useAuth', () => ({ useAuth: () => ({ user }) }))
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
    expect([busy.value, wouldLoseData(), keepsInput()]).toEqual([true, true, false])
    expect(await Promise.all([slow, broken, last])).toEqual([true, false, true])
    expect([order, failed, busy.value, wouldLoseData()]).toEqual([['first', 'last'], ['no'], false, false])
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
