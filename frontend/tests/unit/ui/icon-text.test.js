import { describe, expect, it } from 'vitest'
import { buildGuideHtml } from '@/utils/help/guides'
import { renderMarkdown } from '@/utils/help/markdown'
import { arrowsAsIcons, iconParts, iconSvg } from '@/utils/ui/iconText'
import { locale } from '../support.js'

const flat = (object, prefix = '') => Object.entries(object).flatMap(([key, value]) => (value && typeof value === 'object'
  ? flat(value, prefix ? `${prefix}.${key}` : key) : [[prefix ? `${prefix}.${key}` : key, value]]))

describe('arrows in a text become symbols', () => {
  it('IconText cuts a text into words and symbols and keeps the arrow as the label', () => {
    expect(iconParts('Verwaltung → Einstellungen')).toEqual([
      { text: 'Verwaltung ' }, { icon: 'arrowRight', char: '→' }, { text: ' Einstellungen' }])
    expect(iconParts('↑ ↓ wählen').filter(part => part.icon).map(part => part.icon)).toEqual(['arrowUp', 'arrowDown'])
    expect(iconParts('')).toEqual([])
    expect(iconParts('ohne Pfeil')).toEqual([{ text: 'ohne Pfeil' }])
  })

  it('the manual and the guides draw their arrows as symbols, code stays as written', () => {
    const [section] = renderMarkdown('# Titel\n\nUnter *Verwaltung → Einstellungen* und `a → b`.')
    expect(section.html).toContain('<svg class="md-icon"')
    expect(section.html).toContain('role="img" aria-label="→"')
    expect(section.html).toContain('<code>a → b</code>')
    expect(section.html.replace(/aria-label="→"/g, '').replace(/<code>[^<]*<\/code>/g, '')).not.toMatch(/[←→↑↓↔]/)
    const file = buildGuideHtml({ title: 'T', sections: [section], footer: 'Hilfemenü → Kurze Anleitungen' })
    expect(file).toContain('.md-icon')
    expect(file.split('<footer>')[1]).toContain('<svg')
    expect(arrowsAsIcons('ohne')).toBe('ohne')
    expect(iconSvg('arrowRight')).toContain('aria-hidden="true"')
  })

  it('texts that cannot show a symbol (choices of a list, titles of blocks, a tooltip, links with a symbol) have no arrow', () => {
    for (const language of ['de', 'en']) {
      const texts = Object.fromEntries(flat(locale(language)))
      for (const key of ['builder.sort.asc', 'builder.sort.desc', 'builder.blocks.reshape.title', 'views.biosignal.to_report',
        'auth.back_to_account', 'metadata_tool.export_hint']) {
        expect(texts[key], `${language} ${key}`).not.toMatch(/[←→↑↓↔]/)
      }
      for (const [key, value] of Object.entries(texts)) {
        if (/^builder\.blocks\.[a-z_]+\.title$/.test(key)) expect(value, key).not.toMatch(/[←→↑↓↔]/)
      }
      expect(texts['builder.test.cross']).toContain('{rows}')
      expect(texts['builder.columns.renamed']).toContain('{to}')
    }
  })
})
