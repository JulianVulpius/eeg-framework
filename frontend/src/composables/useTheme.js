import { ref, watch } from 'vue'

const STORAGE_KEY = 'ui-theme'
const CHOICES = ['light', 'system', 'dark']

const readPreference = () => {
  try {
    const value = localStorage.getItem(STORAGE_KEY)
    return CHOICES.includes(value) ? value : 'system'
  } catch {
    return 'system'
  }
}

const preference = ref(readPreference())
export const theme = ref('light')
const media = typeof window !== 'undefined' && window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null

const applyTheme = () => {
  const dark = preference.value === 'dark' || (preference.value === 'system' && !!media?.matches)
  document.documentElement.dataset.theme = dark ? 'dark' : 'light'
  theme.value = dark ? 'dark' : 'light'
}

media?.addEventListener?.('change', applyTheme)

watch(preference, (value) => {
  try { localStorage.setItem(STORAGE_KEY, value) } catch {}
  applyTheme()
})

export const initTheme = applyTheme

export function useTheme() {
  const setTheme = (value) => { if (CHOICES.includes(value)) preference.value = value }
  return { preference, choices: CHOICES, setTheme }
}
