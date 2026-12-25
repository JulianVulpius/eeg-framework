import { describe, expect, it } from 'vitest'
import { imageFileName } from '@/utils/files/chartImage'
import { chartColours, themed, withLightTheme } from '@/utils/ui/chartTheme'

describe('charts in the light and in the dark theme', () => {
  const colours = { text: '#8a97a8', strong: '#e6edf5', grid: '#253040', surface: '#121821' }

  it('labels, titles, grid and legend take the colours of the theme; what a chart set itself stays', () => {
    const options = themed({
      responsive: true,
      scales: { x: { title: { display: true, text: 'Zeit' }, ticks: { maxTicksLimit: 12 } }, y: { grid: { color: 'rgba(148, 163, 184, 0.25)' } } },
      plugins: { legend: { display: true, position: 'bottom' }, tooltip: { enabled: true } }
    }, colours)
    expect(options.responsive).toBe(true)
    expect(options.color).toBe('#8a97a8')
    expect(options.scales.x.ticks.color).toBe('#8a97a8')
    expect(options.scales.x.ticks.maxTicksLimit).toBe(12)
    expect(options.scales.x.title.color).toBe('#e6edf5')
    expect(options.scales.x.title.text).toBe('Zeit')
    expect(options.scales.x.grid.color).toBe('#253040')
    expect(options.scales.y.grid.color).toBe('rgba(148, 163, 184, 0.25)')
    expect(options.plugins.legend.labels.color).toBe('#e6edf5')
    expect(options.plugins.legend.position).toBe('bottom')
    expect(options.plugins.tooltip.enabled).toBe(true)
    expect(Object.keys(themed({}, colours).scales)).toEqual([])
  })

  it('without a browser the colours are the light ones, and a missing element changes nothing', () => {
    expect(chartColours().surface).toBe('#ffffff')
    expect(withLightTheme(null, () => 7)).toBe(7)
  })

  it('an element is light only while the work runs - also when the work fails', () => {
    const attributes = new Map()
    const element = { getAttribute: (name) => (attributes.has(name) ? attributes.get(name) : null), setAttribute: (name, value) => attributes.set(name, value),
      removeAttribute: (name) => attributes.delete(name) }
    expect(withLightTheme(element, () => element.getAttribute('data-force-theme'))).toBe('light')
    expect(element.getAttribute('data-force-theme')).toBe(null)
    let failed = false
    try { withLightTheme(element, () => { throw new Error('x') }) } catch { failed = true }
    expect(failed).toBe(true)
    expect(element.getAttribute('data-force-theme')).toBe(null)
  })
})

describe('a chart as a picture file', () => {
  it('the file name is one Windows accepts', () => {
    expect(imageFileName('Boxplot: Müdigkeit / Gruppe')).toBe('Boxplot - Müdigkeit - Gruppe.png')
    expect(imageFileName('  a<b>|c?*  ')).toBe('a - b - c.png')
    expect(imageFileName('')).toBe('Diagramm.png')
    expect(imageFileName('Meine Analyse', 'html')).toBe('Meine Analyse.html')
    expect(imageFileName('x'.repeat(200)).length).toBe(84)
  })
})
