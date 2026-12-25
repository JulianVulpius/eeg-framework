import fs from 'node:fs'
import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { menuStructure } from '@/config/menuConfig'
import { BACKEND, SRC, flatten, parseLocale, read, rel, report, walk } from '../support.js'

const texts = (lang) => Object.entries(flatten(parseLocale(lang).data || {})).filter(([, value]) => typeof value === 'string')
const lines = (rows) => rows.map(([key, text]) => `${key}: ${text}`)
const translator = (lang) => {
  const data = parseLocale(lang).data || {}
  return (key) => key.split('.').reduce((node, part) => node?.[part], data) ?? key
}

describe('the words of the pages', () => {
  const GERMAN_OLD = /\b(Events?|Event-\w+|EventGruppen?|Seiten-?[Gg]ruppen?|Metadaten[\w-]*|Sessions?|Phasen?|Komponenten?[\w-]*|Subjekte?s?|Runner|Launcher|Scope|Backend|Hotkeys?|Settings|Default[\w-]*|Slots?|Audit[\w-]*|Blackscreen|Datens[aä]tze?s?)\b/
  const ENGLISH_OLD = /\b(Events?|Event Groups?|Page ?Groups?|Metadata|Launch Session|Launcher|Runner|Scope|Building blocks?|Blackscreen|Tier \d)\b|\b(event groups?|page groups?|metadata|phases?|runner|building blocks?|backend)\b/
  const ALLOWED = {
    de: [
      'views.export.format_bids_desc', 'views.export.bids_partial', 'data_import.help_session-forms',
      'tour.data.steps.export.body', 'views.metadata.uses', 'tour.forms.steps.forms.body'
    ],
    en: [
      'views.export.format_bids_desc', 'views.metadata.uses', 'tour.forms.steps.forms.body'
    ]
  }

  it('German pages use the plain words, not the names of the database', () => {
    const found = texts('de').filter(([key, text]) => GERMAN_OLD.test(text) && !ALLOWED.de.includes(key))
    expect(found, report(lines(found), 'Alte Begriffe in deutschen Texten (frontend/src/locales/de.json):',
      'Verwenden: Studie, Termin, Gruppe, Frage, Formular, Baustein, Sitzung, Proband, Eintrag, Protokoll, Server.')).toEqual([])
  })

  it('English pages use the plain words too', () => {
    const found = texts('en').filter(([key, text]) => {
      if (ALLOWED.en.includes(key)) return false
      return ENGLISH_OLD.test(text.replace(/\{\w+\}/g, '').replace(/\b[a-z]+_[a-z_]+\b/g, '').replace(/backend[\\/.][\w./\\-]*|backend folder/g, ''))
    })
    expect(found, report(lines(found), 'Old terms in English texts (frontend/src/locales/en.json):',
      'Use: study, appointment, group, question, form, component, session, subject, server.')).toEqual([])
  })

  it('German addresses everybody formally - no "du" anywhere, also not in the mails of the server', () => {
    const informal = /\b(du|dich|dir|dein\w*|euch|euer\w*)\b/i
    const found = texts('de').filter(([, text]) => informal.test(text))
    expect(found, report(lines(found), 'Anrede: überall „Sie“ (frontend/src/locales/de.json):')).toEqual([])
    const mails = path.join(BACKEND, 'eeg_api', 'templates', 'eeg_api', 'mail', 'de')
    const wrong = walk(mails, ['.txt']).filter(file => informal.test(read(file))).map(rel)
    expect(wrong, report(wrong, 'E-Mail-Vorlagen mit „du“ statt „Sie“:')).toEqual([])
  })

  it('names the main things the same way everywhere in the menu', () => {
    const de = translator('de'); const en = translator('en')
    expect([de('nav.events'), de('nav.page_groups'), de('nav.components'), de('nav.metadata_definitions'), de('nav.metadata_groups')])
      .toEqual(['Studien', 'Termine', 'Bausteine', 'Fragen', 'Formulare'])
    expect([en('nav.events'), en('nav.page_groups'), en('nav.components'), en('nav.metadata_definitions'), en('nav.metadata_groups')])
      .toEqual(['Studies', 'Appointments', 'Components', 'Questions', 'Forms'])
    expect([de('nav.unicorn_sync'), de('nav.sessions'), en('nav.sessions')]).toEqual(['Präsentation', 'Sitzungen', 'Sessions'])
    expect([de('nav.event_categories'), de('nav.page_group_categories'), de('nav.component_categories'), de('nav.metadata_categories'),
      de('nav.metadata_group_categories')]).toEqual(['Studie', 'Termin', 'Baustein', 'Frage', 'Formular'])
  })

  it('no section of the menu is called like one of its pages', () => {
    const problems = []
    for (const lang of ['de', 'en']) {
      const t = translator(lang)
      for (const section of menuStructure) {
        const title = t(section.titleKey)
        const labels = section.items.map(item => t(item.labelKey))
        if (title === section.titleKey) problems.push(`${lang}: der Text ${section.titleKey} fehlt`)
        if (labels.includes(title)) problems.push(`${lang}: der Bereich „${title}“ heißt wie eine seiner Seiten`)
        if (new Set(labels).size !== labels.length) problems.push(`${lang}: zwei Seiten im Bereich „${title}“ heißen gleich`)
      }
    }
    expect(problems, report(problems, 'Menü (config/menuConfig.js und die Texte nav.*):')).toEqual([])
  })

  it('search fields speak the language of the account, not a built-in "Search..."', () => {
    const found = walk(SRC, ['.vue']).flatMap(file => read(file).split('\n')
      .map((line, index) => [line, index + 1]).filter(([line]) => /['"]Search\.\.\.['"]/.test(line))
      .map(([, number]) => `${rel(file)}:${number}`))
    expect(found, report(found, 'Fest eingebautes „Search...“ (erscheint auch in deutschen Seiten):', "Stattdessen $t('common.search').")).toEqual([])
  })

  it('a sentence mark stands once, in the text or behind it', () => {
    const text = translator('de')
    const found = walk(SRC, ['.vue']).flatMap(file => [...read(file).matchAll(/\$t\('([\w.]+)'[^{}]*\) ?\}\}([….:?!])/g)]
      .filter(([, key, mark]) => String(text(key)).trimEnd().endsWith(mark)).map(([all]) => `${rel(file)}: ${all}`))
    expect(found).toEqual([])
  })

  it('column headers take their names from the texts, not written into the page', () => {
    const found = []
    for (const file of walk(SRC, ['.vue'])) {
      for (const match of read(file).matchAll(/<(?:SortHeader|CrudHeader|BaseModal)\b[^>]*>/g)) {
        if (/\s(?:title|label)="[^"]*"/.test(match[0])) {
          found.push(`${rel(file)}: ${match[0].replace(/\s+/g, ' ').slice(0, 120)}`)
        }
      }
    }
    expect(found, report(found, 'Spaltenköpfe mit fest eingebautem Namen:', ":title=\"$t('...')\" verwenden.")).toEqual([])
  })
})

describe('the colours keep every text readable', () => {
  const css = read(path.join(SRC, 'assets', 'styles', 'base', 'variables.css'))
  const darkAt = css.indexOf(':root[data-theme="dark"]')
  const tokens = (block) => Object.fromEntries([...block.matchAll(/--([\w-]+):\s*(#[0-9a-fA-F]{6})\s*;/g)].map(match => [match[1], match[2]]))
  const themes = { light: tokens(css.slice(0, darkAt)), dark: { ...tokens(css.slice(0, darkAt)), ...tokens(css.slice(darkAt)) } }
  const luminance = (hex) => {
    const [r, g, b] = [1, 3, 5].map(at => parseInt(hex.slice(at, at + 2), 16) / 255)
      .map(value => (value <= 0.03928 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b
  }
  const contrast = (one, two) => {
    const [light, dark] = [luminance(one), luminance(two)].sort((a, b) => b - a)
    return (light + 0.05) / (dark + 0.05)
  }
  const weak = (theme, pairs) => pairs.map(([text, back]) => [text, back, contrast(themes[theme][text] || '#000000', themes[theme][back] || '#000000')])
    .filter(([, , value]) => value < 4.5).map(([text, back, value]) => `${theme === 'light' ? 'hell' : 'dunkel'}: --${text} auf --${back} = ${value.toFixed(2)} : 1`)
  const HELP = 'In frontend/src/assets/styles/base/variables.css: mindestens 4,5 : 1 (WCAG AA).'

  it('measures as WCAG does', () => {
    expect(darkAt).toBeGreaterThan(0)
    expect(Math.round(contrast('#000000', '#ffffff') * 100)).toBe(2100)
    expect(contrast('#767676', '#ffffff')).toBeGreaterThan(4.5)
    expect(contrast('#777777', '#ffffff')).toBeLessThan(4.5)
    expect(Object.keys(themes.dark).length).toBeGreaterThan(40)
    expect(themes.dark.surface).not.toBe(themes.light.surface)
  })

  it('every text colour reaches 4.5 : 1 on the surfaces texts stand on - light and dark', () => {
    const colours = ['text', 'text-2', 'text-muted', 'text-faint', 'accent-text', 'success-text', 'warning-text', 'danger-text', 'violet-text']
    const pairs = colours.flatMap(text => ['surface', 'surface-2', 'bg'].map(back => [text, back]))
    const banners = ['accent', 'success', 'warning', 'danger'].flatMap(name => [[`${name}-text`, `${name}-subtle`], ['text-muted', `${name}-subtle`]])
    const found = [...weak('light', pairs), ...weak('dark', pairs), ...weak('light', banners)]
    expect(found, report(found, 'Textfarben mit zu wenig Kontrast:', HELP)).toEqual([])
  })

  it('white text on a filled button stays readable, hovered too', () => {
    const fills = ['accent', 'success', 'warning', 'danger', 'violet'].flatMap(name => [['on-accent', name], ['on-accent', `${name}-hover`]])
    const found = [...weak('light', fills), ...weak('dark', fills)]
    expect(found, report(found, 'Füllfarben, auf denen der weiße Text zu schwach ist:', HELP)).toEqual([])
  })

  it('the log boxes, dark in both themes, are readable as well', () => {
    const pairs = [['terminal-text', 'terminal-bg'], ['terminal-muted', 'terminal-bg']]
    const found = [...weak('light', pairs), ...weak('dark', pairs)]
    expect(found, report(found, 'Protokollkästen:', HELP)).toEqual([])
  })

  it('status texts use the colours made for text', () => {
    const found = []
    for (const file of walk(SRC, ['.vue', '.css'])) {
      read(file).split('\n').forEach((line, index) => {
        if (/(^|[\s;{])color:\s*var\(--(success|warning|danger|violet)\s*[,)]/.test(line)) found.push(`${rel(file)}:${index + 1}`)
      })
    }
    expect(found, report(found, 'color: var(--success | --warning | --danger | --violet) als Textfarbe:', 'Für Text --success-text usw. verwenden.')).toEqual([])
    expect(fs.existsSync(path.join(SRC, 'views', 'analysis', 'StudyAnalysisView.vue'))).toBe(true)
  })
})
