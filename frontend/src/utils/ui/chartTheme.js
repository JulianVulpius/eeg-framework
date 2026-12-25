const FALLBACK = { text: '#64748b', strong: '#0f172a', grid: '#e2e8f0', surface: '#ffffff' }

export function chartColours (element = null) {
  if (typeof document === 'undefined') return { ...FALLBACK }
  const style = getComputedStyle(element || document.documentElement)
  const token = (name, fallback) => style.getPropertyValue(name).trim() || fallback
  return { text: token('--text-muted', FALLBACK.text), strong: token('--text', FALLBACK.strong), grid: token('--border', FALLBACK.grid),
    surface: token('--surface', FALLBACK.surface) }
}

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
