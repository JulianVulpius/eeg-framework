import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { SRC, loadPlainModule, read, rel, report, sourceFiles, walk } from './support.js'

const components = walk(SRC, ['.vue'])
const views = walk(path.join(SRC, 'views'), ['.vue'])
const styles = walk(path.join(SRC, 'assets', 'styles'), ['.css'])
const templateOf = (file) => (read(file).match(/<template>([\s\S]*)<\/template>/) || [])[1] || ''
const styleOf = (file) => [...read(file).matchAll(/<style[^>]*>([\s\S]*?)<\/style>/g)].map(match => match[1]).join('\n')

const dates = loadPlainModule('frontend/src/utils/dates.js')
const modalities = loadPlainModule('frontend/src/utils/modalities.js')

describe('dates look the same everywhere', () => {
  it('a day and a time follow the language of the app, not the language of Windows', () => {
    const afternoon = new Date(2026, 9, 21, 13, 30, 5)
    expect(dates.formatDay(afternoon, 'de')).toBe('21.10.2026')
    expect(dates.formatDay(afternoon, 'en')).toBe('2026-10-21')
    expect(dates.formatDayTime(afternoon, 'de')).toBe('21.10.2026, 13:30')
    expect(dates.formatDayTime(afternoon, 'en')).toBe('2026-10-21, 13:30')
    expect(dates.formatDayClock(afternoon)).toBe('13:30:05')
    expect(dates.formatDayClock(afternoon, false)).toBe('13:30')
  })

  it('a day without a time stays that day in every time zone, and nothing stays empty', () => {
    expect(dates.formatDay('1998-03-14', 'de')).toBe('14.03.1998')
    expect(dates.formatDayTime('1998-03-14', 'de')).toBe('14.03.1998')
    expect(dates.formatDayClock('1998-03-14')).toBe('')
    for (const empty of [null, undefined, '', 'kein Datum']) {
      expect(dates.formatDay(empty, 'de')).toBe('')
      expect(dates.formatDayTime(empty, 'de')).toBe('')
    }
  })

  it('no page asks the browser for its own date format', () => {
    const problems = []
    for (const file of sourceFiles()) {
      const source = read(file)
      for (const match of source.matchAll(/\.toLocale(?:Date|Time)?String\(\s*(undefined\b)?\s*[),]/g)) {
        if (match[1] !== undefined || /\(\s*\)$/.test(match[0])) problems.push(`${rel(file)}: ${match[0]}`)
      }
    }
    expect(problems, report(problems, 'Datum im Format des Browsers statt der App-Sprache:', 'useFormatters() verwenden: formatDate, formatDay, formatTime.')).toEqual([])
  })
})

describe('standard signals in the language of the app', () => {
  it('an unchanged standard name is translated, a renamed one is shown as it is', () => {
    const t = (key) => ({ 'modalities.HR': 'Herzfrequenz', 'modalities.OTHER': 'Sonstiges' }[key] || key)
    expect(modalities.modalityName('Heart rate', t)).toBe('Herzfrequenz')
    expect(modalities.modalityName(' Other ', t)).toBe('Sonstiges')
    expect(modalities.modalityName('Puls am Handgelenk', t)).toBe('Puls am Handgelenk')
    expect(modalities.modalityName(undefined, t)).toBe('')
    expect(modalities.modalityKey('heart rate')).toBe('')
  })

  it('every standard signal has a name in both languages', () => {
    for (const language of ['de', 'en']) {
      const texts = JSON.parse(read(path.join(SRC, 'locales', `${language}.json`))).modalities
      expect(Object.keys(texts).sort()).toEqual(Object.keys(modalities.STANDARD_MODALITY_NAMES).sort())
    }
    const english = JSON.parse(read(path.join(SRC, 'locales', 'en.json'))).modalities
    expect(english).toEqual(modalities.STANDARD_MODALITY_NAMES)
  })
})

describe('every page starts the same way', () => {
  it('the text under a page title is a page lead', () => {
    const problems = []
    for (const file of views) {
      const lines = templateOf(file).split('\n')
      const head = lines.findIndex(line => /<h1\b|<CrudHeader\b/.test(line))
      if (head < 0) continue
      for (const line of lines.slice(head + 1, head + 12)) {
        if (/<(section|form|table|div class="(card|table-container|[a-z-]*grid|[a-z-]*layout)")/.test(line)) break
        if (/<p\b[^>]*class="(view-hint|hint|lead)[" ]/.test(line)) problems.push(`${rel(file)}: ${line.trim().slice(0, 80)}`)
      }
    }
    expect(problems, report(problems, 'Einleitung einer Seite ohne den gemeinsamen Stil:', 'class="page-lead" verwenden.')).toEqual([])
  })

  it('no page centres itself: the title starts at the same place on every page', () => {
    const allowed = new Set(['NotFoundView.vue', 'SessionRunnerView.vue', 'LoginView.vue', 'ChangePasswordView.vue', 'ForbiddenView.vue'])
    const problems = views.filter(file => !allowed.has(path.basename(file)) && /margin:\s*0 auto/.test(styleOf(file))).map(rel)
    expect(problems, report(problems, 'Seite mit zentriertem Inhalt:')).toEqual([])
  })

  it('a list page has one first-level heading like every other page', () => {
    expect(templateOf(path.join(SRC, 'components', 'ui', 'CrudHeader.vue'))).toMatch(/<h1 class="page-title">/)
  })
})

describe('lists and forms', () => {
  it('a wide list grows its frame and keeps the row buttons in reach', () => {
    const css = read(path.join(SRC, 'assets', 'styles', 'components', 'tables.css'))
    expect(css).toMatch(/\.table-container \{[^}]*min-width: 100%/)
    expect(css).toMatch(/\.actions-cell \{ position: sticky; right: calc\(-1 \* var\(--page-pad\)\); \}/)
  })

  it('a file field speaks the language of the app: the field of the browser is hidden', () => {
    const problems = []
    for (const file of components) {
      for (const match of templateOf(file).matchAll(/<input\b[^>]*\btype="file"[^>]*>/g)) {
        if (!/class="[^"]*\b(sr-only|hidden)\b/.test(match[0])) problems.push(`${rel(file)}: ${match[0].slice(0, 90)}`)
      }
    }
    expect(problems, report(problems, 'Sichtbares Datei-Feld des Browsers (zeigt die Sprache von Windows):', 'components/ui/FileField.vue verwenden.')).toEqual([])
  })

  it('spacing classes used in a page exist', () => {
    const defined = new Set()
    for (const file of [...styles, ...components]) {
      const css = file.endsWith('.css') ? read(file) : styleOf(file)
      for (const match of css.matchAll(/\.(-?[A-Za-z_][\w-]*)/g)) defined.add(match[1])
    }
    const utility = /^(?:[mp][tblrxy]?-\d+|text-(?:left|right|center)|d-(?:flex|block|none)|justify-content-[a-z-]+|align-items-[a-z-]+)$/
    const problems = []
    for (const file of components) {
      for (const match of templateOf(file).matchAll(/(?<![:\w-])class="([^"]*)"/g)) {
        for (const name of match[1].split(/\s+/)) {
          if (utility.test(name) && !defined.has(name)) problems.push(`${rel(file)}: ${name}`)
        }
      }
    }
    expect([...new Set(problems)], report([...new Set(problems)], 'Abstands-Klasse ohne Stil:', 'In assets/styles/utilities.css ergänzen oder eine vorhandene Klasse nehmen.')).toEqual([])
  })

  it('one filled colour for the main action: no violet button', () => {
    const problems = [...components, ...styles].filter(file => /btn-violet/.test(read(file))).map(rel)
    expect(problems).toEqual([])
  })
})

describe('symbols are drawn, not typed', () => {
  const SYMBOL_IN_CODE = /[←→↑↓↔∞›⧉⟳☐☑─-╿]|&(larr|rarr|uarr|darr|harr|times);|\\2(1[9a-f]|2[0-9a-f]|5[0-9a-f]|6[0-9a-f]|7[0-9a-f])[0-9a-f]/i
  const HOLDERS = ['frontend/src/utils/iconText.js', 'frontend/src/utils/shortcuts.js']

  it('pages, components and code use symbols of the app, not characters', () => {
    const found = []
    for (const file of walk(SRC, ['.vue', '.js', '.css'])) {
      if (HOLDERS.includes(rel(file))) continue
      read(file).split('\n').forEach((line, index) => {
        if (/^\s*(\/\/|\*|<!--|")/.test(line)) return
        const hit = line.match(SYMBOL_IN_CODE)
        if (hit) found.push(`${rel(file)}:${index + 1} ${hit[0]}`)
      })
    }
    expect(found).toEqual([])
  })

  it('the manual and the guides draw their arrows as symbols, code stays as written', () => {
    const plain = (file) => read(path.join(SRC, 'utils', file)).replace(/^import .*$/gm, '').replace(/^export /gm, '')
    const { renderMarkdown } = new Function(`${plain('icons.js')}\n${plain('iconText.js')}\n${plain('markdown.js')}\nreturn { renderMarkdown }`)()
    const [section] = renderMarkdown('# Titel\n\nUnter *Verwaltung → Einstellungen* und `a → b`.')
    expect(section.html).toContain('<svg class="md-icon"')
    expect(section.html).toContain('role="img" aria-label="→"')
    expect(section.html).toContain('<code>a → b</code>')
    expect(section.html.replace(/aria-label="→"/g, '').replace(/<code>[^<]*<\/code>/g, '')).not.toMatch(/[←→↑↓↔]/)
  })
})
