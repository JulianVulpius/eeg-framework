import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { EXPLICIT_ID, renderMarkdown, slugify } from '@/utils/markdown'
import { languageOfBrowser, languageOfInstallation, supportedLanguages } from '@/config/languageConfig'
import { helpTopics } from '@/config/helpTopics'
import { closeHelp, openHelp, toggleHelp, useHelpDrawer } from '@/composables/useHelpDrawer'

const SRC = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'src')
const ROOT = path.resolve(SRC, '..', '..')
const read = (file) => fs.readFileSync(path.join(SRC, ...file.split('/')), 'utf8')
const doc = (name) => fs.readFileSync(path.join(ROOT, 'docs', name), 'utf8')
const locale = (name) => JSON.parse(read(`locales/${name}.json`))

describe('a heading may name its anchor (iteration 25)', () => {
  it('uses the named anchor and shows the heading without it', () => {
    const [, chapter] = renderMarkdown('# Manual\n\n## 1. First steps {#1-erste-schritte}\nSome text.\n\n### A part {#teil}\nMore.')
    expect(chapter).toMatchObject({ id: '1-erste-schritte', title: '1. First steps' })
    expect(chapter.html).toContain('<h2 id="1-erste-schritte">1. First steps</h2>')
    expect(chapter.html).toContain('<h3 id="teil">A part</h3>')
    expect(chapter.html).not.toContain('{#')
    expect(chapter.text).not.toContain('{#')
    expect(chapter.text).toContain('first steps')
  })

  it('leaves headings without an anchor as they were, and text that only looks like one', () => {
    const [chapter, other] = renderMarkdown('## 9a. Nach Änderungen: die Tests\nText.\n\n## Menge {#Nicht Gültig}\nText.')
    expect(chapter.id).toBe('9a-nach-anderungen-die-tests')
    expect(other.title).toBe('Menge {#Nicht Gültig}')
    expect(EXPLICIT_ID.test('Title {#a-b-9}')).toBe(true)
    expect(EXPLICIT_ID.test('Title {#a-b-9} more')).toBe(false)
  })

  it('the English manual renders under the anchors of the German one, without Markdown left behind', () => {
    const german = renderMarkdown(doc('HANDBUCH.md')).filter(section => section.title)
    const english = renderMarkdown(doc('MANUAL.md')).filter(section => section.title)
    expect(english.map(section => section.id)).toEqual(german.map(section => section.id))
    expect(english.length).toBeGreaterThan(15)
    for (const section of english) {
      expect(section.html, section.id).not.toMatch(/\*\*|\]\(|^#|<script|\{#/m)
      expect(section.title, section.id).not.toContain('{#')
    }
    const byId = (list, id) => list.find(section => section.id === id)
    expect(byId(english, '5-eine-sitzung-durchfuhren-versuchsleitung').title).toBe('5. Running a session (experimenter)')
    expect(byId(german, '5-eine-sitzung-durchfuhren-versuchsleitung').title).toBe('5. Eine Sitzung durchführen (Versuchsleitung)')
    expect(slugify(byId(german, 'glossar').title)).toBe('glossar')
  })

  it('every chapter "Hilfe zu dieser Seite" can open exists in both manuals', () => {
    for (const name of ['HANDBUCH.md', 'MANUAL.md']) {
      const ids = new Set(renderMarkdown(doc(name)).map(section => section.id))
      for (const [start, anchor] of helpTopics) expect(ids.has(anchor), `${name}: ${start} -> #${anchor}`).toBe(true)
    }
  })

  it('the app reads the manual of its language in one place', () => {
    const source = read('composables/useHandbook.js')
    expect(source).toContain("export const manualSource = (locale) => (locale === 'de' ? german : english)")
    expect(source).toContain('DOMPurify.sanitize(section.html')
    for (const file of ['views/HandbookView.vue', 'components/help/HelpDrawer.vue']) {
      expect(read(file), file).toContain('useHandbook()')
      expect(read(file), file).not.toContain('.md?raw')
    }
    for (const name of ['de', 'en']) expect(locale(name).handbook.german_only, name).toBeUndefined()
    expect(locale('en').tour.handbook).toBe('Open the manual')
    expect(read('views/HandbookView.vue')).not.toContain('german_only')
  })
})

describe('help beside the page (iteration 25)', () => {
  it('opens at a chapter, F1 again closes, another page changes the chapter', () => {
    const { open, anchor } = useHelpDrawer()
    closeHelp()
    openHelp('3-eine-studie-aufbauen-studienleitung')
    expect([open.value, anchor.value]).toEqual([true, '3-eine-studie-aufbauen-studienleitung'])
    toggleHelp('3-eine-studie-aufbauen-studienleitung')
    expect(open.value).toBe(false)
    toggleHelp('7-auswertung')
    expect([open.value, anchor.value]).toEqual([true, '7-auswertung'])
    toggleHelp('glossar')
    expect([open.value, anchor.value]).toEqual([true, 'glossar'])
    openHelp()
    expect(anchor.value).toBe('glossar')
    closeHelp()
    expect(open.value).toBe(false)
    expect(useHelpDrawer().open).toBe(open)
  })

  it('F1 and the help menu open the drawer and never leave the page', () => {
    const menu = read('components/tour/TourMenu.vue')
    expect(menu).toMatch(/if \(!pageHelp\.value \|\| tour\.active\.value\) return\s+close\(\)[\s\S]{0,260}toggleHelp\(pageHelp\.value\)/)
    expect(menu).toMatch(/const showPageHelp = \(\) => \{\s+close\(\)\s+openHelp\(pageHelp\.value\)\s+\}/)
    expect(menu).not.toContain('router.push')
    expect(menu).not.toContain("path: '/help', hash")
    for (const name of ['de', 'en']) {
      const help = locale(name).help
      for (const key of ['drawer_title', 'drawer_close', 'drawer_chapter', 'drawer_full', 'drawer_hint']) expect(help[key], `${name}.${key}`).toBeTruthy()
    }
  })

  it('the layout shows the drawer next to the page and loads the manual only then', () => {
    const layout = read('layouts/MainLayout.vue')
    expect(layout).toContain('<HelpDrawer v-if="help.open.value" />')
    expect(layout).toContain("defineAsyncComponent(() => import('@/components/help/HelpDrawer.vue'))")
    expect(layout).not.toContain("import HelpDrawer from")
    expect(layout.indexOf('<HelpDrawer')).toBeGreaterThan(layout.indexOf('<main id="main-content"'))
    expect(layout.indexOf('<HelpDrawer')).toBeLessThan(layout.indexOf('<TourOverlay'))
    expect(layout).toContain('watch(() => tour.active.value, (running) => { if (running) help.closeHelp() })')
    expect(layout).toContain('if (!loggedIn || kiosk) help.closeHelp()')
    expect(layout).toContain("if (path === '/help') help.closeHelp()")
    expect(layout).toContain('onBeforeUnmount(() => help.closeHelp())')
  })

  it('the drawer lies above an open dialog, leaves it the focus and gets room from it', () => {
    const drawer = read('components/help/HelpDrawer.vue')
    const modals = read('assets/styles/components/modals.css')
    const layer = (css, selector) => Number((css.match(new RegExp(`${selector}\\s*\\{[^}]*?z-index:\\s*(\\d+)`)) || [])[1])
    expect(layer(modals, '\\.modal-overlay')).toBeGreaterThan(0)
    expect(layer(drawer, '\\.help-drawer')).toBeGreaterThan(layer(modals, '\\.modal-overlay'))
    expect(layer(drawer, '\\.help-drawer')).toBeLessThan(layer(read('components/tour/TourMenu.vue'), '\\.help-panel'))
    expect(drawer).toContain(`if (!document.querySelector('[role="dialog"][aria-modal="true"]')) heading.value?.focus()`)
    expect(drawer).toContain("document.documentElement.classList.add('help-open')")
    expect(drawer).toContain("document.documentElement.classList.remove('help-open')")
    expect(modals).toMatch(/@media \(min-width: 1101px\) \{\s*:root\.help-open \.modal-overlay \{ right: var\(--help-width\); \}/)
    expect(drawer).toContain('flex: 0 0 var(--help-width)')
    expect(drawer).toContain('@media (max-width: 1100px)')
    expect(read('assets/styles/base/variables.css')).toMatch(/--help-width:\s*min\(440px, 38vw\);/)
    expect(drawer).toMatch(/<a :href="fullHref" target="_blank" rel="noopener"/)
  })
})

describe('the language before the login (iteration 25)', () => {
  it('follows the installation only while nobody chose and nobody is logged in', () => {
    expect(languageOfInstallation({ default_language: 'de', user: null }, '')).toBe('de')
    expect(languageOfInstallation({ default_language: 'en', user: null }, '')).toBe('en')
    expect(languageOfInstallation({ default_language: 'de', user: null }, 'en')).toBe('')
    expect(languageOfInstallation({ default_language: 'de', user: { language: 'en' } }, '')).toBe('')
    expect(languageOfInstallation({ default_language: '', user: null }, '')).toBe('')
    expect(languageOfInstallation({ default_language: 'fr', user: null }, '')).toBe('')
    expect(languageOfInstallation(null, '')).toBe('')
  })

  it('falls back to the language of the browser, then to the built-in default', () => {
    expect(supportedLanguages.map(language => language.code).sort()).toEqual(['de', 'en'])
    expect(languageOfBrowser(['de-AT', 'en'])).toBe('de')
    expect(languageOfBrowser(['fr-FR', 'en-US', 'de'])).toBe('en')
    expect(languageOfBrowser(['fr', 'es'])).toBe('')
    expect(languageOfBrowser(undefined)).toBe('')
    const main = read('main.js')
    expect(main).toContain('const initialLocale = chosen || languageOfBrowser(navigator.languages?.length ? navigator.languages : [navigator.language]) || defaultLanguage;')
    expect(main).toContain('loadLocaleMessages(initialLocale, !!chosen)')
    const i18n = read('i18n.js')
    expect(i18n).toContain('export async function loadLocaleMessages(locale, remember = true)')
    expect(i18n).toMatch(/if \(remember\) \{\s+try \{ localStorage\.setItem\(STORED, locale\); \}/)
  })

  it('the login state passes the language of the installation on, and the first account keeps the one it saw', () => {
    const auth = read('composables/useAuth.js')
    expect(auth).toMatch(/const installed = languageOfInstallation\(response\.data, chosenLanguage\(\)\)\s+if \(installed\) await loadLocaleMessages\(installed, false\)\s+await setUser\(response\.data\.user\)/)
    expect(read('views/auth/LoginView.vue')).toContain('{ ...setupForm, language: locale.value }')
  })
})
