import fs from 'node:fs'
import path from 'node:path'
import { describe, expect, it } from 'vitest'
import {
  buildGuideHtml, checkLabGuide, guideFile, guideFileName, guideLanguage, GUIDES, guideTitle, isLabGuide, LAB_GUIDE_MAX,
  LAB_GUIDE_NEW, LAB_GUIDE_START, labGuideEntry, labGuideId, labGuideNumber, labGuideSource, readingMinutes,
  searchGuides
} from '@/utils/help/guides'
import { renderMarkdown } from '@/utils/help/markdown'
import { read, ROOT } from '../support.js'

const guide = (id, language) => read(`docs/anleitungen/${guideFile(id, language)}`)

describe('short guides inside the app', () => {
  it('every guide exists in German and English with a title, and no file is left over', () => {
    const files = fs.readdirSync(path.join(ROOT, 'docs', 'anleitungen')).sort()
    expect(files).toEqual(GUIDES.flatMap(g => [guideFile(g.id, 'de'), guideFile(g.id, 'en')]).sort())
    for (const g of GUIDES) {
      for (const language of ['de', 'en']) {
        const source = guide(g.id, language)
        expect(guideTitle(source), `${g.id} ${language}`).not.toBe('')
        expect(renderMarkdown(source).length, `${g.id} ${language}: sections`).toBeGreaterThan(2)
        expect(source, `${g.id} ${language}: a byline of the document it came from`).not.toMatch(/^\w{3} \d+, \d{4} · @/m)
      }
      const outline = (language) => guide(g.id, language).split('\n').filter(line => /^#{1,3} /.test(line)).map(line => line.match(/^#+/)[0])
      expect(outline('de'), g.id).toEqual(outline('en'))
    }
  })

  it('a guide becomes one self-contained file: nothing is loaded, no script, text of the guide escaped', () => {
    const source = guide('erste-installation', 'de')
    const html = buildGuideHtml({ title: guideTitle(source), sections: renderMarkdown(source), language: 'de-DE', footer: 'Version 0.41.0 <b>' })
    expect(html.startsWith('<!DOCTYPE html>')).toBe(true)
    expect(html).toContain('<html lang="de">')
    expect(html).toContain('<title>Erste Installation</title>')
    expect(html).toContain('<table')
    expect(html).toContain('Version 0.41.0 &lt;b&gt;')
    expect(html).not.toMatch(/<script|<link|<img|<iframe|src=|@import|url\(/i)
    expect(html).toContain('@media print')
    expect(buildGuideHtml({ title: '<img onerror=x>', sections: [] })).toContain('<title>&lt;img onerror=x&gt;</title>')
  })

  it('file names, languages and the search', () => {
    expect(guideFileName('Add-ons mit KI erstellen')).toBe('Add-ons mit KI erstellen.html')
    expect(guideFileName('a/b:c*?"<>|')).toBe('a b c.html')
    expect(guideFileName('')).toBe('Anleitung.html')
    expect([guideLanguage('de'), guideLanguage('de-AT'), guideLanguage('en'), guideLanguage('fr'), guideLanguage(undefined)]).toEqual(['de', 'de', 'en', 'en', 'en'])
    const entries = [{ title: 'Erste Installation', text: 'Programm installieren', plain: 'Setup' }, { title: 'Add-ons', text: 'KI', plain: 'Baustein' }]
    expect(searchGuides(entries, 'setup install').map(e => e.title)).toEqual(['Erste Installation'])
    expect(searchGuides(entries, '')).toHaveLength(2)
    expect(searchGuides(entries, 'gibtsnicht')).toEqual([])
  })
})

describe('guides the lab writes itself', () => {
  it('a guide of the lab has an address of its own that no guide of the program can have', () => {
    expect(labGuideId(12)).toBe('labor-12')
    expect(isLabGuide('labor-12')).toBe(true)
    expect(labGuideNumber('labor-12')).toBe(12)
    for (const id of ['labor-', 'labor-x', 'erste-studie', LAB_GUIDE_NEW, '', null]) expect(isLabGuide(id), String(id)).toBe(false)
    expect(labGuideNumber('erste-studie')).toBe(null)
    for (const guide of GUIDES) expect(isLabGuide(guide.id) || guide.id === LAB_GUIDE_NEW, guide.id).toBe(false)
  })

  it('the title stands on top unless the text has one; the entry of the list says how long reading takes', () => {
    expect(labGuideSource({ title: ' Hauben ', text: '## Wo?\n\nSchrank B 2' })).toBe('# Hauben\n\n## Wo?\n\nSchrank B 2')
    expect(labGuideSource({ title: 'Hauben', text: '# Eigener Titel\n\nText' })).toBe('# Eigener Titel\n\nText')
    expect(readingMinutes('')).toBe(1)
    expect(readingMinutes(Array(181).fill('Wort').join(' '))).toBe(2)
    const entry = labGuideEntry({ id: 3, title: 'Hauben', summary: 'Schrank B 2', text: 'Im Schrank.', published: false, changed_by_name: 'chef', changed_at: '2026-11-24T10:00:00Z' })
    expect(entry.id).toBe('labor-3')
    expect(entry.lab).toBe(true)
    expect(entry.draft).toBe(true)
    expect(entry.minutes).toBe(1)
    expect(entry.text).toBe('Schrank B 2')
    expect(searchGuides([entry], 'schrank').length).toBe(1)
    expect(searchGuides([entry], 'keller').length).toBe(0)
  })

  it('what is missing is named before the server is asked', () => {
    expect(checkLabGuide({ title: '', text: '' })).toEqual(['title_missing', 'text_missing'])
    expect(checkLabGuide({ title: 'T', text: 'x'.repeat(LAB_GUIDE_MAX) })).toEqual([])
    expect(checkLabGuide({ title: 'T', text: 'x'.repeat(LAB_GUIDE_MAX + 1) })).toEqual(['too_long'])
  })

  it('the start for a new guide exists in both languages with the same outline and renders', () => {
    const outline = (text) => text.split('\n').filter(line => /^#{1,3} /.test(line)).map(line => line.match(/^#+/)[0])
    expect(outline(LAB_GUIDE_START.de)).toEqual(outline(LAB_GUIDE_START.en))
    for (const language of ['de', 'en']) {
      const html = renderMarkdown(labGuideSource({ title: 'T', text: LAB_GUIDE_START[language] })).map(section => section.html).join('')
      expect(html, language).toContain('<table')
      expect(html, language).toContain('<blockquote')
      expect(html, language).toContain('<ol')
    }
  })

  it('a text of the lab is never run: what looks like HTML is shown as text, in the page and in the file', () => {
    const sections = renderMarkdown(labGuideSource({ title: 'T <img src=x onerror=alert(1)>', text: '<script>alert(1)</script>\n\n[klick](javascript:alert(1))' }))
    const html = sections.map(section => section.html).join('')
    expect(html).not.toMatch(/<script|<img|href="javascript/i)
    expect(html).toContain('&lt;script&gt;')
    const file = buildGuideHtml({ title: 'T', sections, language: 'de', footer: 'Anleitung des Labors' })
    expect(file).not.toMatch(/<script|<img|javascript:alert\(1\)"/i)
  })
})
