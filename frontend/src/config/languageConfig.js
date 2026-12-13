export const supportedLanguages = [
  { code: 'en', name: 'English' },
  { code: 'de', name: 'Deutsch' },
];

export const defaultLanguage = 'en';

export function languageOfBrowser (wanted) {
  for (const entry of wanted || []) {
    const code = String(entry || '').toLowerCase().split('-')[0]
    if (supportedLanguages.some(language => language.code === code)) return code
  }
  return ''
}

export function languageOfInstallation (state, chosen) {
  const wanted = String(state?.default_language || '')
  if (!wanted || chosen || state?.user) return ''
  return supportedLanguages.some(language => language.code === wanted) ? wanted : ''
}
