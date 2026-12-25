import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { ADDON_TASKS } from '@/addons/tasks'
import { menuStructure } from '@/config/menuConfig'
import { MODULES } from '@/utils/accounts/modules'
import { BLOCK_ICONS } from '@/utils/analysis'
import { renderMarkdown } from '@/utils/help/markdown'
import { PREFLIGHT_ICONS } from '@/utils/sessions/preflight'
import { EXPERIMENT_ICONS, PACK_ICONS } from '@/utils/studies/templates'
import { TEXT_ARROWS } from '@/utils/ui/iconText'
import { ICONS } from '@/utils/ui/icons'
import { menuPages } from '../menuPages'
import { read, rel, report, ROOT, sourceFiles, SRC, walk } from '../support.js'

const CHARACTER_SYMBOL = /[\u{1F000}-\u{1FAFF}\u2600-\u27BF\u2B00-\u2BFF\u2300-\u23FF\u25A0-\u25FF\u21A6\u21AA\u21C5\u21E5\u21E9\u221E\u203A\u29C9\u27F3\uFF0B\uFF0D\uFE0F]/u
const SYMBOL_IN_CODE = /[←→↑↓↔∞›⧉⟳☐☑─-╿]|&(larr|rarr|uarr|darr|harr|times);|\\2(1[9a-f]|2[0-9a-f]|5[0-9a-f]|6[0-9a-f]|7[0-9a-f])[0-9a-f]/i
const HOLDERS = ['frontend/src/utils/ui/iconText.js', 'frontend/src/utils/help/shortcuts.js']
const COMMENT = /^\s*(\/\/|\*|<!--|")/

const linesWith = (files, pattern, skip = /^$/) => files.flatMap(file => read(file).split('\n').flatMap((line, index) => {
  const hit = skip.test(line) ? null : line.match(pattern)
  return hit ? [`${rel(file)}:${index + 1} ${hit[0]}`] : []
}))
const under = (folder, ...endings) => walk(path.join(ROOT, folder), endings)

describe('the symbols of the app', () => {
  it('every symbol is drawn from plain paths on the grid of the logo', () => {
    for (const [name, paths] of Object.entries(ICONS)) {
      expect(paths.length, name).toBeGreaterThan(0)
      for (const d of paths) expect(d, name).toMatch(/^M[MmLlHhVvCcSsQqTtAaZz0-9 .,-]+$/)
      for (const [, x, y] of paths.join(' ').matchAll(/M(-?[\d.]+)[ ,](-?[\d.]+)/g)) {
        expect(x >= 0 && x <= 24 && y >= 0 && y <= 24, `${name} M${x} ${y}`).toBe(true)
      }
    }
  })

  it('every symbol the pages ask for exists', () => {
    const asked = new Set([
      ...menuStructure.flatMap(section => section.items.map(entry => entry.icon)), ...menuPages.map(page => page.icon).filter(Boolean),
      ...[...MODULES, ...ADDON_TASKS].map(entry => entry.icon), ...Object.values(PREFLIGHT_ICONS).map(entry => entry.name),
      ...[PACK_ICONS, EXPERIMENT_ICONS, BLOCK_ICONS, TEXT_ARROWS].flatMap(icons => Object.values(icons))])
    for (const file of sourceFiles()) {
      const text = read(file)
      for (const match of text.matchAll(/<AppIcon[^>]*?\sname="([a-zA-Z]+)"/g)) asked.add(match[1])
      for (const match of text.matchAll(/<AppIcon[^>]*?:name="([^"]+)"/g)) {
        for (const word of match[1].matchAll(/(?:^|[?:|]\s*)'([a-zA-Z]+)'/g)) asked.add(word[1])
      }
    }
    expect(asked.size).toBeGreaterThan(50)
    expect([...asked].filter(name => !ICONS[name])).toEqual([])
  })

  it('a check that passed is green, one that failed is red', () => {
    expect([PREFLIGHT_ICONS.ok.tone, PREFLIGHT_ICONS.err.tone]).toEqual(['ok', 'error'])
  })
})

describe('symbols are drawn, not typed', () => {
  it('pages, components and code use symbols of the app, not characters', () => {
    const files = walk(SRC, ['.vue', '.js', '.css']).filter(file => !HOLDERS.includes(rel(file)))
    const found = linesWith(files, SYMBOL_IN_CODE, COMMENT)
    expect(found, report(found, 'Zeichen statt Symbol:', '<AppIcon name="…" /> verwenden, in Texten <IconText />.')).toEqual([])
  })

  it('no text, task, tool window or document uses a character as a symbol', () => {
    const tools = under('tools', '.html').filter(file => !rel(file).startsWith('tools/installer/'))
    const documents = under('docs', '.md').filter(file => !rel(file).startsWith('docs/ai/modules'))
    const files = [...walk(SRC, ['.vue', '.js', '.json', '.html', '.css']), ...under('backend/eeg_api/resources', '.html'), ...tools, ...documents,
      ...['README.md', 'README.de.md'].map(name => path.join(ROOT, name))]
    const found = linesWith(files, CHARACTER_SYMBOL)
    expect(found, report(found, 'Zeichen statt Symbol:')).toEqual([])
  })

  it('the manual and the guides draw their arrows as symbols, code stays as written', () => {
    const [section] = renderMarkdown('# Titel\n\nUnter *Verwaltung → Einstellungen* und `a → b`.')
    expect(section.html).toContain('<svg class="md-icon"')
    expect(section.html).toContain('role="img" aria-label="→"')
    expect(section.html).toContain('<code>a → b</code>')
    expect(section.html.replace(/aria-label="→"/g, '').replace(/<code>[^<]*<\/code>/g, '')).not.toMatch(/[←→↑↓↔]/)
  })

  it('list fields and folding sections show the chevron of the app, not a drawn triangle', () => {
    const forms = read('frontend/src/assets/styles/components/forms.css')
    expect(forms).toContain('background-image: var(--select-chevron);')
    expect(forms).toMatch(/summary::-webkit-details-marker \{ display: none; \}/)
    expect(read('frontend/src/assets/styles/base/variables.css').match(/--select-chevron: url\("data:image\/svg\+xml,/g)).toHaveLength(2)
  })
})
