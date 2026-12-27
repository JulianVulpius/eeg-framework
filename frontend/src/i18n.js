import { createI18n } from 'vue-i18n'
import { defaultLanguage } from './config/languageConfig'

const i18n = createI18n({
  legacy: false,
  locale: defaultLanguage,
  fallbackLocale: 'en',
  messages: {}
})

const STORED = 'user-locale'

export function chosenLanguage() {
  try { return localStorage.getItem(STORED) || '' } catch { return '' }
}

export async function loadLocaleMessages(locale, remember = true) {
  try {
    const messages = await import(`./locales/${locale}.json`)

    i18n.global.setLocaleMessage(locale, messages.default)
    i18n.global.locale.value = locale

    document.querySelector('html').setAttribute('lang', locale)
    if (remember) {
      try { localStorage.setItem(STORED, locale) } catch {}
    }
  } catch (error) {
    console.error(`${locale} load error.`, error)
  }
}

export function askInLanguage(config) {
  const { locale } = i18n.global
  if (locale.value && config.headers) config.headers['Accept-Language'] = locale.value
  return config
}

export default i18n
