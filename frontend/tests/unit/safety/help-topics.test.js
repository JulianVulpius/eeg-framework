import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { namedHeadings } from '@/utils/help/markdown'
import { ROOT, SRC, read, rel, report } from '../support.js'

const MANUAL = path.join(ROOT, 'docs', 'HANDBUCH.md')
const ENGLISH = path.join(ROOT, 'docs', 'MANUAL.md')
const TOPICS = path.join(SRC, 'config', 'helpTopics.js')
const ROADMAP = path.join(SRC, 'utils', 'studies', 'roadmap.js')
const MENU = path.join(SRC, 'config', 'menuConfig.js')

const slugify = (text) => String(text).toLowerCase().replace(/ß/g, 'ss').normalize('NFKD').replace(/[̀-ͯ]/g, '')
  .replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '')
const NAMED = /[ \t]*\{#([a-z0-9-]+)\}[ \t]*$/
const anchorOf = (heading) => (NAMED.exec(heading) || [])[1] || slugify(heading)
const headings = (file) => namedHeadings(read(file)).split('\n').filter(line => /^##[ \t]/.test(line)).map(line => line.replace(/^##[ \t]+/, ''))
const chapters = (file = MANUAL) => new Set(headings(file).map(anchorOf))
const shape = (file) => {
  const parts = new Map()
  let current = null
  let blank = true
  for (const line of namedHeadings(read(file)).split('\n')) {
    if (/^##[ \t]/.test(line)) {
      current = { rows: 0, points: 0, paragraphs: 0 }
      parts.set(anchorOf(line.replace(/^##[ \t]+/, '')), current)
      blank = true
      continue
    }
    if (!current) continue
    if (!line.trim()) { blank = true; continue }
    if (/^\|/.test(line)) current.rows++
    else if (/^ *([*+-]|\d+[.)])[ \t]/.test(line)) current.points++
    else if (blank) current.paragraphs++
    blank = false
  }
  return parts
}
const topics = () => [...read(TOPICS).matchAll(/\[\s*'(\/[^']*)'\s*,\s*'([^']+)'\s*\]/g)].map(found => [found[1], found[2]])

describe('help for a page leads to a chapter of the manual', () => {
  it('helpTopic: every page help points to a chapter that exists', () => {
    const known = chapters()
    const list = topics()
    expect(list.length, 'helpTopics.js: keine Einträge gefunden (Schreibweise geändert?)').toBeGreaterThan(10)
    const problems = list.filter(([, anchor]) => !known.has(anchor))
      .map(([start, anchor]) => `${rel(TOPICS)}: Seiten unter "${start}" verweisen auf "#${anchor}" - dieses Kapitel gibt es im Handbuch nicht`)
    expect(problems, report(problems, 'helpTopic - "Hilfe zu dieser Seite" (F1) führt ins Leere:',
      'Den Anker in config/helpTopics.js an die Überschrift in docs/HANDBUCH.md anpassen (oder die Überschrift zurückbenennen).'))
      .toEqual([])
  })

  it('helpTopic: every step of the signpost points to a chapter that exists', () => {
    const known = chapters()
    const block = read(ROADMAP).match(/export const STEP_HELP = \{([\s\S]*?)\}/)
    expect(block, 'utils/studies/roadmap.js: STEP_HELP nicht gefunden').toBeTruthy()
    const anchors = [...block[1].matchAll(/(\w+):\s*'([^']+)'/g)].map(found => [found[1], found[2]])
    expect(anchors.length).toBe(5)
    const start = read(ROADMAP).match(/export const START_HELP = '([^']+)'/)
    expect(start, 'utils/studies/roadmap.js: START_HELP nicht gefunden').toBeTruthy()
    anchors.push(['ohne Studie', start[1]])
    const problems = anchors.filter(([, anchor]) => !known.has(anchor))
      .map(([step, anchor]) => `${rel(ROADMAP)}: Schritt "${step}" verweist auf "#${anchor}" - dieses Kapitel gibt es im Handbuch nicht`)
    expect(problems, report(problems, 'helpTopic - "Im Handbuch nachlesen" im Wegweiser führt ins Leere:',
      'Den Anker in utils/studies/roadmap.js (STEP_HELP) an die Überschrift in docs/HANDBUCH.md anpassen.')).toEqual([])
  })

  it('helpTopic: every link inside the manual points to a chapter that exists', () => {
    const known = chapters()
    const lines = read(MANUAL).split(/\r?\n/)
    const links = lines.flatMap((line, index) => [...line.matchAll(/\]\(#([^)\s]+)\)/g)].map(found => [index + 1, found[1]]))
    expect(links.length, 'docs/HANDBUCH.md: keine Verweise zwischen Kapiteln gefunden (Schreibweise geändert?)').toBeGreaterThan(20)
    const problems = links.filter(([, anchor]) => !known.has(anchor))
      .map(([line, anchor]) => `docs/HANDBUCH.md:${line}: Verweis auf "#${anchor}" - dieses Kapitel gibt es nicht`)
    expect(problems, report(problems, 'helpTopic - Verweise im Handbuch führen ins Leere:',
      'Den Verweis an die Überschrift des Kapitels anpassen (Kleinbuchstaben, Umlaute ohne Punkte, Bindestriche).')).toEqual([])
  })

  it('helpTopic: the English manual has the chapters of the German one, under the same anchors', () => {
    const german = headings(MANUAL).map(anchorOf)
    const titles = headings(ENGLISH)
    const unnamed = titles.filter(title => !NAMED.test(title))
      .map(title => `docs/MANUAL.md: "## ${title}" nennt keinen Anker - in der Zeile davor <a id="anker-des-deutschen-kapitels"></a> ergänzen`)
    const english = titles.map(anchorOf)
    const problems = [...unnamed]
    german.filter(anchor => !english.includes(anchor)).forEach(anchor => problems.push(`docs/MANUAL.md: das Kapitel "#${anchor}" aus docs/HANDBUCH.md fehlt`))
    english.filter(anchor => !german.includes(anchor)).forEach(anchor => problems.push(`docs/MANUAL.md: das Kapitel "#${anchor}" gibt es in docs/HANDBUCH.md nicht`))
    if (!problems.length && german.join(' ') !== english.join(' ')) problems.push('docs/MANUAL.md: die Kapitel stehen in anderer Reihenfolge als in docs/HANDBUCH.md')
    expect(problems, report(problems, 'helpTopic - das englische Handbuch passt nicht zum deutschen:',
      'F1 und der Wegweiser benutzen für beide Sprachen dieselben Anker. Jede Überschrift "## ..." in docs/MANUAL.md trägt deshalb davor den Anker des deutschen Kapitels: <a id="1-erste-schritte"></a>.'))
      .toEqual([])
  })

  it('helpTopic: both manuals say the same, chapter by chapter', () => {
    const german = shape(MANUAL)
    const english = shape(ENGLISH)
    const names = { rows: 'Tabellenzeilen', points: 'Listenpunkte', paragraphs: 'Absätze' }
    const problems = []
    for (const [anchor, de] of german) {
      const en = english.get(anchor)
      if (!en) continue
      for (const key of Object.keys(names)) {
        if (de[key] !== en[key]) problems.push(`Kapitel "#${anchor}": ${names[key]} - docs/HANDBUCH.md ${de[key]}, docs/MANUAL.md ${en[key]}`)
      }
    }
    expect(problems, report(problems, 'helpTopic - deutsches und englisches Handbuch sind auseinandergelaufen:',
      'Was im einen Handbuch ergänzt oder gestrichen wurde, im anderen nachziehen (docs/HANDBUCH.md und docs/MANUAL.md, Kapitel für Kapitel).'))
      .toEqual([])
  })

  it('both data protection texts have the same chapters with as many table rows, points and paragraphs', () => {
    const [german, english] = ['datenschutz.md', 'datenschutz.en.md'].map(name => [...shape(path.join(ROOT, 'docs', name)).values()])
    expect(german.length).toBeGreaterThan(5)
    expect(english, 'Was in docs/datenschutz.md ergänzt oder gestrichen wurde, in docs/datenschutz.en.md nachziehen (und umgekehrt).').toEqual(german)
  })

  it('helpTopic: every link inside the English manual points to a chapter that exists', () => {
    const known = chapters(ENGLISH)
    const lines = read(ENGLISH).split(/\r?\n/)
    const links = lines.flatMap((line, index) => [...line.matchAll(/\]\(#([^)\s]+)\)/g)].map(found => [index + 1, found[1]]))
    expect(links.length, 'docs/MANUAL.md: keine Verweise zwischen Kapiteln gefunden (Schreibweise geändert?)').toBeGreaterThan(20)
    const problems = links.filter(([, anchor]) => !known.has(anchor))
      .map(([line, anchor]) => `docs/MANUAL.md:${line}: Verweis auf "#${anchor}" - dieses Kapitel gibt es nicht`)
    expect(problems, report(problems, 'helpTopic - Verweise im englischen Handbuch führen ins Leere:',
      'Den Verweis an den Anker des Kapitels anpassen - es ist der Anker in den geschweiften Klammern der Überschrift.')).toEqual([])
  })

  it('helpTopic: every page of the menu has its own chapter', () => {
    const starts = topics().map(([start]) => start).filter(start => start !== '/')
    const routes = [...read(MENU).matchAll(/route:\s*'(\/[^']*)'/g)].map(found => found[1]).filter(route => route !== '/' && route !== '/help')
    expect(routes.length).toBeGreaterThan(30)
    const problems = routes.filter(route => !starts.some(start => route === start || route.startsWith(`${start}/`)))
      .map(route => `${route}: keine Zeile in config/helpTopics.js - F1 öffnet dort nur den Einstieg`)
    expect(problems, report(problems, 'helpTopic - Seiten des Menüs ohne eigenes Kapitel im Handbuch:',
      'In config/helpTopics.js eine Zeile für die Seite (oder ihren Bereich) ergänzen.')).toEqual([])
  })
})
