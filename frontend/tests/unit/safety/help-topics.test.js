import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { namedHeadings } from '@/utils/help/markdown'
import { ROOT, SRC, read, rel, report } from '../support.js'

const MANUAL = path.join(ROOT, 'docs', 'MANUAL.de.md')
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
    expect(list.length, 'helpTopics.js: no entries found (spelling changed?)').toBeGreaterThan(10)
    const problems = list.filter(([, anchor]) => !known.has(anchor))
      .map(([start, anchor]) => `${rel(TOPICS)}: pages under "${start}" point to "#${anchor}" - the manual has no such chapter`)
    expect(problems, report(problems, 'helpTopic - the help for a page (F1) leads nowhere:',
      'Adapt the anchor in config/helpTopics.js to the heading in docs/MANUAL.de.md (or name the heading as before).'))
      .toEqual([])
  })

  it('helpTopic: every step of the signpost points to a chapter that exists', () => {
    const known = chapters()
    const block = read(ROADMAP).match(/export const STEP_HELP = \{([\s\S]*?)\}/)
    expect(block, 'utils/studies/roadmap.js: STEP_HELP not found').toBeTruthy()
    const anchors = [...block[1].matchAll(/(\w+):\s*'([^']+)'/g)].map(found => [found[1], found[2]])
    expect(anchors.length).toBe(5)
    const start = read(ROADMAP).match(/export const START_HELP = '([^']+)'/)
    expect(start, 'utils/studies/roadmap.js: START_HELP not found').toBeTruthy()
    anchors.push(['without a study', start[1]])
    const problems = anchors.filter(([, anchor]) => !known.has(anchor))
      .map(([step, anchor]) => `${rel(ROADMAP)}: step "${step}" points to "#${anchor}" - the manual has no such chapter`)
    expect(problems, report(problems, 'helpTopic - looking it up in the manual from the signpost leads nowhere:',
      'Adapt the anchor in utils/studies/roadmap.js (STEP_HELP) to the heading in docs/MANUAL.de.md.')).toEqual([])
  })

  it('helpTopic: every link inside the manual points to a chapter that exists', () => {
    const known = chapters()
    const lines = read(MANUAL).split(/\r?\n/)
    const links = lines.flatMap((line, index) => [...line.matchAll(/\]\(#([^)\s]+)\)/g)].map(found => [index + 1, found[1]]))
    expect(links.length, 'docs/MANUAL.de.md: no links between chapters found (spelling changed?)').toBeGreaterThan(20)
    const problems = links.filter(([, anchor]) => !known.has(anchor))
      .map(([line, anchor]) => `docs/MANUAL.de.md:${line}: link to "#${anchor}" - there is no such chapter`)
    expect(problems, report(problems, 'helpTopic - links in the manual lead nowhere:',
      'Adapt the link to the heading of the chapter (lower case, umlauts without dots, hyphens).')).toEqual([])
  })

  it('helpTopic: the English manual has the chapters of the German one, under the same anchors', () => {
    const german = headings(MANUAL).map(anchorOf)
    const titles = headings(ENGLISH)
    const unnamed = titles.filter(title => !NAMED.test(title))
      .map(title => `docs/MANUAL.md: "## ${title}" names no anchor - add <a id="anchor-of-the-german-chapter"></a> in the line before it`)
    const english = titles.map(anchorOf)
    const problems = [...unnamed]
    german.filter(anchor => !english.includes(anchor)).forEach(anchor => problems.push(`docs/MANUAL.md: the chapter "#${anchor}" from docs/MANUAL.de.md is missing`))
    english.filter(anchor => !german.includes(anchor)).forEach(anchor => problems.push(`docs/MANUAL.md: the chapter "#${anchor}" does not exist in docs/MANUAL.de.md`))
    if (!problems.length && german.join(' ') !== english.join(' ')) problems.push('docs/MANUAL.md: the chapters are in another order than in docs/MANUAL.de.md')
    expect(problems, report(problems, 'helpTopic - the English manual does not match the German one:',
      'F1 and the signpost use the same anchors for both languages. That is why every heading "## ..." in docs/MANUAL.md carries the anchor of the German chapter before it: <a id="1-erste-schritte"></a>.'))
      .toEqual([])
  })

  it('helpTopic: both manuals say the same, chapter by chapter', () => {
    const german = shape(MANUAL)
    const english = shape(ENGLISH)
    const names = { rows: 'Tabellenzeilen', points: 'Listenpunkte', paragraphs: 'paragraphs' }
    const problems = []
    for (const [anchor, de] of german) {
      const en = english.get(anchor)
      if (!en) continue
      for (const key of Object.keys(names)) {
        if (de[key] !== en[key]) problems.push(`Kapitel "#${anchor}": ${names[key]} - docs/MANUAL.de.md ${de[key]}, docs/MANUAL.md ${en[key]}`)
      }
    }
    expect(problems, report(problems, 'helpTopic - the German and the English manual have drifted apart:',
      'What was added or removed in one manual has to follow in the other (docs/MANUAL.de.md and docs/MANUAL.md, chapter by chapter).'))
      .toEqual([])
  })

  it('both data protection texts have the same chapters with as many table rows, points and paragraphs', () => {
    const [german, english] = ['privacy.de.md', 'privacy.md'].map(name => [...shape(path.join(ROOT, 'docs', name)).values()])
    expect(german.length).toBeGreaterThan(5)
    expect(english, 'What was added or removed in docs/privacy.de.md has to follow in docs/privacy.md (and the other way round).').toEqual(german)
  })

  it('helpTopic: every link inside the English manual points to a chapter that exists', () => {
    const known = chapters(ENGLISH)
    const lines = read(ENGLISH).split(/\r?\n/)
    const links = lines.flatMap((line, index) => [...line.matchAll(/\]\(#([^)\s]+)\)/g)].map(found => [index + 1, found[1]]))
    expect(links.length, 'docs/MANUAL.md: no links between chapters found (spelling changed?)').toBeGreaterThan(20)
    const problems = links.filter(([, anchor]) => !known.has(anchor))
      .map(([line, anchor]) => `docs/MANUAL.md:${line}: link to "#${anchor}" - there is no such chapter`)
    expect(problems, report(problems, 'helpTopic - links in the English manual lead nowhere:',
      'Adapt the link to the anchor of the chapter - it is the anchor in the line before the heading.')).toEqual([])
  })

  it('helpTopic: every page of the menu has its own chapter', () => {
    const starts = topics().map(([start]) => start).filter(start => start !== '/')
    const routes = [...read(MENU).matchAll(/route:\s*'(\/[^']*)'/g)].map(found => found[1]).filter(route => route !== '/' && route !== '/help')
    expect(routes.length).toBeGreaterThan(30)
    const problems = routes.filter(route => !starts.some(start => route === start || route.startsWith(`${start}/`)))
      .map(route => `${route}: no line in config/helpTopics.js - F1 only opens the introduction there`)
    expect(problems, report(problems, 'helpTopic - pages of the menu without a chapter of their own in the manual:',
      'Add a line for the page (or its area) in config/helpTopics.js.')).toEqual([])
  })
})
