import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { useAuth } from '@/composables/useAuth'

vi.mock('vue-router', async (original) => {
  const real = await original()
  return { ...real, createWebHistory: () => real.createMemoryHistory() }
})
vi.mock('@/composables/useAuth', async () => {
  const { ref } = await import('vue')
  const auth = {
    ensureLoaded: async () => {}, isLoggedIn: ref(true), switchingKiosk: ref(false), user: ref({ kiosk_session: 4, kiosk_scope: 'SUBJECT' }), canOpen: () => true
  }
  return { useAuth: () => auth }
})

const RUNNER = '/sessions/runner?sessionId=4'
let router
beforeAll(async () => {
  router = (await import('@/router')).default
  for (const { components } of router.getRoutes()) for (const name in components) components[name] = { render: () => null }
})

beforeEach(() => { useAuth().user.value.kiosk_scope = 'SUBJECT' })

const shown = async (address) => {
  await router.push(address)
  const { path, query } = router.currentRoute.value
  return `${path} ${query.sessionId} ${query.scope}`
}

describe('subject mode', () => {
  it.each(['/', '/sessions/list', '/sessions/runner?sessionId=5&scope=SUBJECT', RUNNER, `${RUNNER}&scope=ALL`, `${RUNNER}&scope=ADMIN`])(
    'the address %s leads to the pages of the subject', async (address) => {
      expect(await shown(address)).toBe('/sessions/runner 4 SUBJECT')
    })

  it('keeps the pages the study team chose at the start, in every tab', async () => {
    useAuth().user.value.kiosk_scope = 'ALL'
    expect(await shown('/')).toBe('/sessions/runner 4 ALL')
    expect(await shown(`${RUNNER}&scope=ADMIN`)).toBe('/sessions/runner 4 ALL')
  })
})
