import { describe, expect, it, vi } from 'vitest'
import { ref } from 'vue'
import { useStudyMemory } from '@/composables/useStudyMemory'
import { categoryPages } from '@/config/menuConfig'
import { assignmentsWithSessions, sessionWarningLines } from '@/utils/studies/assignments'
import { CATEGORY_USES, categoryInfoKey, categoryUse } from '@/utils/studies/categoryInfo'
import { menuRoutes } from '../menuPages'

describe('assignment session warnings', () => {
  const rows = [
    { id: 1, subject: 10, group: 1, session_count: 2 },
    { id: 2, subject: 11, group: 1, session_count: 0 },
    { id: 3, subject: 12, group: null, session_count: 0 },
    { id: 4, subject: 13, group: 2 }
  ]

  it('keeps only rows of a group that already has sessions', () => {
    expect(assignmentsWithSessions(rows).map(r => r.id)).toEqual([1])
  })

  it('formats one line per affected row', () => {
    const lines = sessionWarningLines(rows, id => `S${id}`, id => `G${id}`)
    expect(lines).toEqual(['S10 · G1: 2'])
  })

  it('handles empty input', () => {
    expect(assignmentsWithSessions(undefined)).toEqual([])
  })
})

describe('the hint above a list of categories', () => {
  const kinds = categoryPages.map(item => item.route.replace('/categories/', ''))

  it('knows every list of the menu and points to pages of the menu', () => {
    expect(kinds.filter(kind => !categoryUse(kind))).toEqual([])
    const pages = new Set(menuRoutes)
    const nowhere = Object.entries(CATEGORY_USES).filter(([, use]) => use.route && !pages.has(use.route)).map(([kind]) => kind)
    expect(nowhere).toEqual([])
    expect(categoryInfoKey('metadata-group')).toBe('categories_info.metadata_group')
    expect(categoryUse('unbekannt')).toBeNull()
  })
})

const user = ref({ id: 7 })
const route = { path: '/events', query: {} }
vi.mock('vue-router', () => ({ useRoute: () => route }))
vi.mock('@/composables/useAuth', () => ({ useAuth: () => ({ user }) }))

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
