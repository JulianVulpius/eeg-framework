import { beforeAll, describe, expect, it, vi } from 'vitest'
import { GUIDES } from '@/utils/help/guides'
import { queryId } from '@/utils/ui/routeQuery'
import { menuRoutes } from '../menuPages'

vi.mock('vue-router', async (original) => {
  const real = await original()
  return { ...real, createWebHistory: () => real.createMemoryHistory() }
})

let router
beforeAll(async () => { router = (await import('@/router')).default })

const follow = (address) => {
  let place = router.resolve(address)
  for (let step = 0; step < 5; step++) {
    const redirect = place.matched.at(-1)?.redirect
    if (!redirect) break
    place = router.resolve(typeof redirect === 'function' ? redirect(place) : redirect)
  }
  return place
}

describe('the addresses of the app', () => {
  it('every page of the menu and every page a guide leads to exists', () => {
    const wanted = [...menuRoutes, ...GUIDES.map(guide => guide.route).filter(Boolean), '/guides', '/guides/erste-studie', '/help']
    expect(wanted.filter(address => follow(address).name === 'not-found' || !follow(address).matched.length)).toEqual([])
  })

  it.each([
    ['/sessions/launcher?eventId=3', '/sessions/list?eventId=3'], ['/sessions/history?status=open', '/sessions/list?status=open'],
    ['/sessions/lsl', '/sessions/devices'], ['/sessions/heartrate', '/sessions/devices'], ['/events/templates', '/events/page-groups'], ['/events/assistant', '/events']
  ])('the old address %s still leads somewhere', (old, now) => {
    expect(follow(old).fullPath.startsWith(now)).toBe(true)
  })

  it('a running session and the window for the participant have no menu around them', () => {
    const calm = router.getRoutes().filter(route => route.meta.calm).map(route => route.path)
    expect(calm).toHaveLength(2)
    expect(calm).toContain('/sessions/runner')
  })
})

describe('record numbers from the address', () => {
  it('accepts record numbers', () => {
    expect(queryId('7')).toBe(7)
    expect(queryId(' 12 ')).toBe(12)
    expect(queryId(['8', '9'])).toBe(8)
    expect(queryId('123456789012345')).toBe(123456789012345)
  })

  it('refuses what a broken link puts there', () => {
    for (const value of [undefined, null, '', 'undefined', 'null', '0', '-1', '1.5', '1e3', 'abc', '12abc',
      '1234567890123456', [], [null]]) {
      expect(queryId(value), JSON.stringify(value)).toBeNull()
    }
  })
})
