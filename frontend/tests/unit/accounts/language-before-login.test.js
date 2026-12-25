import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useAuth } from '@/composables/useAuth'
import { languageOfBrowser, languageOfInstallation, supportedLanguages } from '@/config/languageConfig'
import i18n, { chosenLanguage, loadLocaleMessages } from '@/i18n'
import api from '@/services/api'
import LoginView from '@/views/accounts/LoginView.vue'
import { fakeBrowser, fakeServer, mountPage, pass, restore } from '../mountPage.js'

let page
beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  document.querySelector = () => document.documentElement
  useAuth().user.value = null
})
afterEach(async () => {
  await page?.leave()
  page = null
  await loadLocaleMessages('de', false)
  restore()
})

describe('the language before the login', () => {
  it('follows the installation only while nobody chose and nobody is logged in', () => {
    expect(languageOfInstallation({ default_language: 'de', user: null }, '')).toBe('de')
    expect(languageOfInstallation({ default_language: 'en', user: null }, '')).toBe('en')
    expect(languageOfInstallation({ default_language: 'de', user: null }, 'en')).toBe('')
    expect(languageOfInstallation({ default_language: 'de', user: { language: 'en' } }, '')).toBe('')
    expect(languageOfInstallation({ default_language: '', user: null }, '')).toBe('')
    expect(languageOfInstallation({ default_language: 'fr', user: null }, '')).toBe('')
    expect(languageOfInstallation(null, '')).toBe('')
  })

  it('falls back to the language of the browser, then to the built-in default', () => {
    expect(supportedLanguages.map(language => language.code).sort()).toEqual(['de', 'en'])
    expect(languageOfBrowser(['de-AT', 'en'])).toBe('de')
    expect(languageOfBrowser(['fr-FR', 'en-US', 'de'])).toBe('en')
    expect(languageOfBrowser(['fr', 'es'])).toBe('')
    expect(languageOfBrowser(undefined)).toBe('')
  })

  it('a language the app chose itself is not remembered as a choice of the person', async () => {
    await loadLocaleMessages('en', false)
    expect([i18n.global.locale.value, chosenLanguage()]).toEqual(['en', ''])
    await loadLocaleMessages('de')
    expect([i18n.global.locale.value, chosenLanguage()]).toEqual(['de', 'de'])
  })

  it('the login page speaks the language of the installation until somebody chooses', async () => {
    const state = { default_language: 'en', needs_setup: false, user: null }
    fakeServer(api, () => state)
    await useAuth().refresh()
    expect([i18n.global.locale.value, chosenLanguage()]).toEqual(['en', ''])
    await loadLocaleMessages('de')
    await useAuth().refresh()
    expect(i18n.global.locale.value).toBe('de')
  })

  it('the first account keeps the language of the page it was created on', async () => {
    const server = fakeServer(api, ({ url }) => (url === 'auth/setup/' ? { id: 1, language: 'de' } : { needs_setup: true, user: null, default_language: 'en' }))
    page = await mountPage(LoginView, {}, { path: '/login' })
    await useAuth().refresh()
    await pass(20)
    const { setupForm, submitSetup } = page.parts('LoginView')[0].setupState
    Object.assign(setupForm, { username: 'ada', password: 'Lang-genug-42', password2: 'Lang-genug-42' })
    await submitSetup()
    expect(server.of('auth/setup/')[0].data).toMatchObject({ username: 'ada', language: 'de' })
  })
})
