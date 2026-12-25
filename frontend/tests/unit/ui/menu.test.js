import { describe, expect, it, vi } from 'vitest'
import { ref } from 'vue'
import { menuFor, placeInMenu, siblingPages } from '@/config/menuConfig'
import { menuRoutes } from '../menuPages'

describe('menu: after the session, in the order of the work', () => {
  it('sessions, evaluation, import, export', () => {
    const routes = menuRoutes
    const order = ['/sessions/list', '/sessions/analysis', '/sessions/import', '/sessions/export'].map(r => routes.indexOf(r))
    expect(order.every(i => i >= 0)).toBe(true)
    expect([...order].sort((a, b) => a - b)).toEqual(order)
    expect(order[0]).toBe(0)
    expect(order[3] - order[1]).toBe(3)
    expect(routes[order[1] + 1]).toBe('/sessions/analysis/builder')
  })
})

const user = ref({ id: 7 })
const route = { path: '/events', query: {} }
vi.mock('vue-router', () => ({ useRoute: () => route }))
vi.mock('@/composables/useAuth', () => ({ useAuth: () => ({ user }) }))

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
