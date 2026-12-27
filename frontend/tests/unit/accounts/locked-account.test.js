import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import AccountView from '@/views/accounts/AccountView.vue'
import { fakeBrowser, fakeServer, mountPage, pass, refused, restore } from '../mountPage.js'

const LOCKED = 'Zu viele Fehlversuche. Bitte versuchen Sie es in 300 s noch einmal.'

let page
beforeEach(async () => {
  vi.useFakeTimers()
  fakeBrowser()
  useAuth().user.value = { id: 1, username: 'lena', first_name: 'Lena', last_name: 'Berg', language: 'de' }
  fakeServer(api, () => { throw refused(403, { error_code: 'ACCOUNT_LOCKED', detail: LOCKED }) })
  page = await mountPage(AccountView)
})
afterEach(async () => {
  await page.leave()
  restore()
})

it.each([['AccountView', 'pinPassword', 'savePin'], ['PasswordChangeForm', 'oldPassword', 'submit']])(
  'too many wrong passwords in %s: the message says so and how long to wait', async (part, field, send) => {
    const form = page.parts(part)[0].setupState
    form[field] = 'falsch'
    await form[send]()
    await pass()
    expect(page.text).toContain(LOCKED)
  })
