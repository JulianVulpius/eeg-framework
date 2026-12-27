import { currentLanguage } from '@/i18n'

const FALLBACK = { text: '#64748b', strong: '#0f172a', grid: '#e2e8f0', surface: '#ffffff' }

const SERIES_COLOURS = ['#3b82f6', '#f59e0b', '#10b981', '#ef4444', '#8b5cf6', '#14b8a6', '#ec4899', '#84cc16']

export const seriesColour = (index) => SERIES_COLOURS[index % SERIES_COLOURS.length]

export function cssValue (name, fallback, element = null) {
  if (typeof document === 'undefined') return fallback
  return getComputedStyle(element || document.documentElement).getPropertyValue(name).trim() || fallback
}

export const chartColours = (element = null) => ({
  text: cssValue('--text-muted', FALLBACK.text, element), strong: cssValue('--text', FALLBACK.strong, element),
  grid: cssValue('--border', FALLBACK.grid, element), surface: cssValue('--surface', FALLBACK.surface, element)
})

export function themed (options, colours) {
  const scales = Object.fromEntries(Object.entries(options?.scales || {}).map(([name, scale]) => [name, {
    ...scale,
    ticks: { color: colours.text, ...(scale?.ticks || {}) },
    title: { color: colours.strong, ...(scale?.title || {}) },
    grid: { color: colours.grid, ...(scale?.grid || {}) },
    border: { color: colours.grid, ...(scale?.border || {}) }
  }]))
  const plugins = options?.plugins || {}
  return {
    ...options,
    locale: currentLanguage(),
    color: colours.text,
    borderColor: colours.grid,
    scales,
    plugins: {
      ...plugins,
      legend: { ...(plugins.legend || {}), labels: { color: colours.strong, ...(plugins.legend?.labels || {}) } },
      ...(plugins.title ? { title: { color: colours.strong, ...plugins.title } } : {})
    }
  }
}

export function withLightTheme (element, work) {
  if (!element) return work()
  const before = element.getAttribute('data-force-theme')
  element.setAttribute('data-force-theme', 'light')
  try {
    return work()
  } finally {
    if (before === null) element.removeAttribute('data-force-theme')
    else element.setAttribute('data-force-theme', before)
  }
}
