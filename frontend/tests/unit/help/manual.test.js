import { describe, expect, it } from 'vitest'
import { helpTopics } from '@/config/helpTopics'
import { EXPLICIT_ID, plainText, renderInline, renderMarkdown, slugify } from '@/utils/help/markdown'
import { read } from '../support.js'

describe('the manual inside the app', () => {
  const handbook = read('docs/MANUAL.de.md')

  it('escapes every piece of HTML in the text', () => {
    const html = renderInline('<script>alert(1)</script> <img src=x onerror=alert(1)> & "quotes"')
    expect(html).not.toContain('<script')
    expect(html).not.toContain('<img')
    expect(html).toContain('&lt;script&gt;')
    expect(html).toContain('&amp; &quot;quotes&quot;')
  })

  it('leaves code alone and turns emphasis into tags', () => {
    expect(renderInline('`**nicht fett** <b>`')).toBe('<code>**nicht fett** &lt;b&gt;</code>')
    expect(renderInline('**fett** und *kursiv*')).toBe('<strong>fett</strong> und <em>kursiv</em>')
    expect(renderInline('2 * 3 * 4')).toBe('2 * 3 * 4')
  })

  it('opens web links safely and only names the files of the project', () => {
    expect(renderInline('[Seite](https://example.org/?a=1&b=2)'))
      .toBe('<a href="https://example.org/?a=1&amp;b=2" target="_blank" rel="noopener noreferrer">Seite</a>')
    expect(renderInline('[`DEVELOPER.md`](DEVELOPER.md)', { fileTitle: (file) => `Datei: ${file}` }))
      .toBe('<span class="md-file" title="Datei: docs/DEVELOPER.md"><code>DEVELOPER.md</code></span>')
    for (const evil of ['[x](javascript:alert(1))', '[x](data:text/html,<script>)', '[x](https://a.de/"onmouseover=alert(1))']) {
      const html = renderInline(evil)
      expect(html, evil).not.toContain('href="javascript')
      expect(html, evil).not.toContain('href="data')
      expect(html, evil).not.toContain('" onmouseover')
      expect(html, evil).not.toContain('<script')
    }
  })

  it('knows the blocks of the manual', () => {
    const [start, chapter] = renderMarkdown([
      '# Titel', '', '> **Tipp:** ein Hinweis', '> auf zwei Zeilen', '', '---', '',
      '## 1. Erste Schritte', 'Ein Absatz', 'über zwei Zeilen.', '',
      '| Rolle | Rechte |', '|---|--:|', '| **Admin** | alles |', '',
      '1. eins', '   weiter', '2. zwei', '   * innen', '', '## 1. Erste Schritte'
    ].join('\n'))
    expect(start.id).toBe('start')
    expect(start.html).toContain('<h1 id="titel">Titel</h1>')
    expect(start.html).toContain('<blockquote><p><strong>Tipp:</strong> ein Hinweis auf zwei Zeilen</p></blockquote>')
    expect(start.html).toContain('<hr>')
    expect(chapter).toMatchObject({ id: '1-erste-schritte', title: '1. Erste Schritte' })
    expect(chapter.html).toContain('<p>Ein Absatz über zwei Zeilen.</p>')
    expect(chapter.html).toContain('<th style="text-align: right">Rechte</th>')
    expect(chapter.html).toContain('<td><strong>Admin</strong></td>')
    expect(chapter.html).toContain('<li>eins weiter</li>')
    expect(chapter.html).toMatch(/<li><p>zwei<\/p>\s*<ul><li>innen<\/li><\/ul><\/li>/)
  })

  it('gives every chapter of docs/MANUAL.de.md its own anchor and leaves no Markdown behind', () => {
    const sections = renderMarkdown(handbook)
    const chapters = handbook.split('\n').filter(line => line.startsWith('## ')).map(line => line.slice(3).trim())
    expect(sections.filter(s => s.title).map(s => s.title)).toEqual(chapters.map(plainText))
    const ids = sections.map(s => s.id)
    expect(new Set(ids).size).toBe(ids.length)
    for (const section of sections) {
      expect(section.html, section.id).not.toMatch(/\*\*| \* |\]\(|^#|<script/m)
    }
    expect(sections.some(s => s.text.includes('übungsstudie'))).toBe(true)
  })
})

const doc = (name) => read(`docs/${name}`)

describe('a heading may name its anchor', () => {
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
    const german = renderMarkdown(doc('MANUAL.de.md')).filter(section => section.title)
    const english = renderMarkdown(doc('MANUAL.md')).filter(section => section.title)
    expect(english.map(section => section.id)).toEqual(german.map(section => section.id))
    expect(english.length).toBeGreaterThan(15)
    for (const section of english) {
      expect(section.html, section.id).not.toMatch(/\*\*| \* |\]\(|^#|<script|\{#/m)
      expect(section.title, section.id).not.toContain('{#')
    }
    const byId = (list, id) => list.find(section => section.id === id)
    expect(byId(english, '5-eine-sitzung-durchfuhren-versuchsleitung').title).toBe('5. Running a session (experimenter)')
    expect(byId(german, '5-eine-sitzung-durchfuhren-versuchsleitung').title).toBe('5. Eine Sitzung durchführen (Versuchsleitung)')
    expect(slugify(byId(german, 'glossar').title)).toBe('glossar')
  })

  it('every chapter that the help for a page can open exists in both manuals', () => {
    for (const name of ['MANUAL.de.md', 'MANUAL.md']) {
      const ids = new Set(renderMarkdown(doc(name)).map(section => section.id))
      for (const [start, anchor] of helpTopics) expect(ids.has(anchor), `${name}: ${start} -> #${anchor}`).toBe(true)
    }
  })
})
