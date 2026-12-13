import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { ICONS } from '../../src/utils/icons.js'
import { TEXT_ARROWS, arrowsAsIcons, iconParts, iconSvg } from '../../src/utils/iconText.js'
import { renderMarkdown } from '../../src/utils/markdown.js'
import { buildGuideHtml } from '../../src/utils/guides.js'

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..')
const read = (file) => fs.readFileSync(path.join(ROOT, file), 'utf-8')
const filesIn = (dir, endings) => fs.readdirSync(path.join(ROOT, dir), { withFileTypes: true }).flatMap(entry => {
  const relative = path.join(dir, entry.name)
  if (entry.isDirectory()) return filesIn(relative, endings)
  return endings.some(ending => entry.name.endsWith(ending)) ? [relative] : []
})
const locale = (language) => JSON.parse(read(`frontend/src/locales/${language}.json`))
const flat = (object, prefix = '') => Object.entries(object).flatMap(([key, value]) => (value && typeof value === 'object'
  ? flat(value, prefix ? `${prefix}.${key}` : key) : [[prefix ? `${prefix}.${key}` : key, value]]))

const SYMBOL_IN_CODE = /[←→↑↓↔∞›⧉⟳☐☑─-╿]|&(larr|rarr|uarr|darr|harr|times);|\\2(1[9a-f]|2[0-9a-f]|5[0-9a-f]|6[0-9a-f]|7[0-9a-f])[0-9a-f]/i
const HOLDERS = ['frontend/src/utils/iconText.js', 'frontend/src/utils/shortcuts.js'].map(file => path.normalize(file))

describe('no character stands for a symbol', () => {
  it('pages, components and code use symbols of the app, not characters', () => {
    const files = filesIn('frontend/src', ['.vue', '.js', '.css']).filter(file => !HOLDERS.includes(path.normalize(file)))
    const found = []
    for (const file of files) {
      read(file).split('\n').forEach((line, index) => {
        if (/^\s*(\/\/|\*|<!--|")/.test(line)) return
        const hit = line.match(SYMBOL_IN_CODE)
        if (hit) found.push(`${file}:${index + 1} ${hit[0]}`)
      })
    }
    expect(found).toEqual([])
  })

  it('the questionnaire for at home, the tool windows and the manuals have no such character either', () => {
    const files = [...filesIn('backend/eeg_api/resources', ['.html']),
      ...filesIn('tools', ['.html']).filter(file => !file.includes(`${path.sep}installer${path.sep}`)),
      ...['HANDBUCH.md', 'MANUAL.md', 'DEVELOPER.md', 'FEATURES.md', 'FUNKTIONEN.md', 'addons.md', 'datamodel.md'].map(name => path.join('docs', name)), 'README.md', 'README.de.md']
    const found = []
    for (const file of files) {
      read(file).split('\n').forEach((line, index) => {
        const hit = line.match(/[∞›⧉⟳☐☑▼►◄◀▶✕🔍🔑⇩＋－⚠]/u)
        if (hit) found.push(`${file}:${index + 1} ${hit[0]}`)
      })
    }
    expect(found).toEqual([])
    expect(read('backend/eeg_api/resources/fragebogen.html')).not.toMatch(/Datei →|file →/)
  })

  it('list fields and folding sections show the chevron of the app, not a drawn triangle', () => {
    const forms = read('frontend/src/assets/styles/components/forms.css')
    expect(forms).toContain('background-image: var(--select-chevron);')
    expect(forms).not.toContain('linear-gradient(45deg')
    expect(forms).toMatch(/summary::-webkit-details-marker \{ display: none; \}/)
    expect(forms).toMatch(/details\[open\] > summary::before \{ transform: rotate\(90deg\); \}/)
    const variables = read('frontend/src/assets/styles/base/variables.css')
    expect((variables.match(/--select-chevron: url\("data:image\/svg\+xml,/g) || []).length).toBe(2)
  })

  it('the new symbols exist on the grid of the logo', () => {
    for (const name of ['arrowLeftRight', 'infinity', 'cornerDownRight', 'square', 'checkSquare', ...Object.values(TEXT_ARROWS)]) {
      expect(ICONS[name]?.length > 0, name).toBe(true)
      for (const d of ICONS[name]) expect(d).toMatch(/^[MmLlHhVvCcSsQqTtAaZz0-9 .,-]+$/)
    }
  })
})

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
    const file = buildGuideHtml({ title: 'T', sections: [section], footer: 'Hilfe-Menü → Kurze Anleitungen' })
    expect(file).toContain('.md-icon')
    expect(file.split('<footer>')[1]).toContain('<svg')
    expect(arrowsAsIcons('ohne')).toBe('ohne')
    expect(iconSvg('arrowRight')).toContain('aria-hidden="true"')
  })

  it('every page that shows a text with an arrow draws it with IconText', () => {
    const uses = {
      'views/GuidesView.vue': 'shortcut.keys', 'components/ui/QuickSearch.vue': "search.keys",
      'components/tour/TourOverlay.vue': 'keys.body', 'views/admin/TestCentreView.vue': 'checkText(item)',
      'components/ui/ToastContainer.vue': 'toast.message', 'views/admin/SystemSettingsView.vue': 'settings.backup_restore_hint',
      'views/session/DataImportView.vue': 'row.target',
      'views/categories/CategoryManagerView.vue': 'infoKey'
    }
    for (const [file, what] of Object.entries(uses)) {
      const source = read(`frontend/src/${file}`)
      const line = source.split('\n').find(text => text.includes(what) && text.includes('<IconText'))
      expect(line, `${file}: ${what}`).toBeTruthy()
    }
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
