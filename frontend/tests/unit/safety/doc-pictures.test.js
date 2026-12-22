import { describe, it, expect } from 'vitest'
import fs from 'node:fs'
import path from 'node:path'
import { docImage, inlineImages } from '@/utils/docImages'
import { guideFiles } from '../../../scripts/guide-files.mjs'
import { ROOT as root, SRC, read } from './support.js'

const plain = (file) => read(path.join(SRC, 'utils', file)).replace(/^import .*$/gm, '').replace(/^export /gm, '')
const { renderInline, renderMarkdown } = new Function(`${plain('icons.js')}\n${plain('iconText.js')}\n${plain('markdown.js')}\nreturn { renderInline, renderMarkdown }`)()
const pictures = path.join(root, 'docs', 'bilder')
const names = language => fs.readdirSync(path.join(pictures, language)).filter(name => name.endsWith('.png')).sort()
const documents = () => {
  const guides = fs.readdirSync(path.join(root, 'docs', 'anleitungen')).map(name => `docs/anleitungen/${name}`)
  return ['README.md', 'README.de.md', ...fs.readdirSync(path.join(root, 'docs')).filter(name => name.endsWith('.md'))
    .map(name => `docs/${name}`), ...guides]
}
const used = () => documents().flatMap(file => [...fs.readFileSync(path.join(root, file), 'utf8')
  .matchAll(/!\[[^\]]*\]\(([^)\s]+)\)/g)].map(match => ({ file, target: match[1] })))

describe('pictures in the documents', () => {
  it('both languages have the same pictures, all of one size', () => {
    expect(names('de')).toEqual(names('en'))
    expect(names('de').length).toBeGreaterThanOrEqual(8)
    for (const language of ['de', 'en']) {
      for (const name of names(language)) {
        const head = fs.readFileSync(path.join(pictures, language, name)).subarray(0, 24)
        expect(head.subarray(1, 4).toString(), name).toBe('PNG')
        expect([head.readUInt32BE(16), head.readUInt32BE(20)], `${language}/${name}`).toEqual([1280, 800])
      }
    }
  })

  it('every picture of a document lies in docs/bilder, in the language of the document, and every picture is used', () => {
    const seen = new Set()
    for (const { file, target } of used()) {
      const german = /(\.de\.md|HANDBUCH\.md|FUNKTIONEN\.md|INSTALLATION\.md)$/.test(file)
      const match = /^(?:docs\/|\.\.\/)?bilder\/(de|en)\/([a-z0-9-]+\.png)$/.exec(target)
      expect(match, `${file}: ${target} - pictures come from docs/bilder only`).not.toBeNull()
      expect(match[1], `${file}: ${target} - picture of the other language`).toBe(german ? 'de' : 'en')
      expect(fs.existsSync(path.join(pictures, match[1], match[2])), `${file}: ${target} is missing`).toBe(true)
      seen.add(`${match[1]}/${match[2]}`)
    }
    const all = ['de', 'en'].flatMap(language => names(language).map(name => `${language}/${name}`))
    expect(all.filter(name => !seen.has(name)), 'pictures no document shows - remove them from docs/bilder and from ' +
      'frontend/scripts/bilder/bilder.spec.js').toEqual([])
  })

  it('the app shows a picture only from docs/bilder - everything else stays text', () => {
    const image = name => `/assets/${name}`
    expect(renderInline('![Die Startseite](bilder/de/startseite.png)', { image }))
      .toBe('<img class="md-image" src="/assets/de/startseite.png" alt="Die Startseite" width="1280" height="800" loading="lazy">')
    expect(renderInline('![Start](../bilder/en/startseite.png)', { image })).toContain('src="/assets/en/startseite.png"')
    for (const target of ['https://example.org/x.png', 'bilder/de/../../x.png', 'javascript:alert', 'bilder/fr/x.png',
      'data:image/png;base64,AAAA', '/etc/passwd']) {
      const html = renderInline(`![Bild](${target})`, { image })
      expect(html, target).toBe('<span class="md-image-missing">Bild</span>')
    }
    expect(renderInline('![A "quoted" <alt>](bilder/de/startseite.png)', { image })).toContain('alt="A &quot;quoted&quot; &lt;alt&gt;"')
    expect(renderInline('![Bild](bilder/de/startseite.png)')).toBe('<span class="md-image-missing">Bild</span>')
    expect(renderMarkdown('## Titel\n\n![Bild](bilder/de/startseite.png)\n', { image })[0].html).toContain('<p><img class="md-image"')
  })

  it('the app knows every picture the manuals and guides use', () => {
    expect(docImage('de/startseite.png')).toBeTruthy()
    expect(docImage('de/gibt-es-nicht.png')).toBe('')
    for (const { file, target } of used().filter(entry => /HANDBUCH|MANUAL|anleitungen/.test(entry.file))) {
      expect(docImage(target.replace(/^(?:\.\.\/)?bilder\//, '')), `${file}: ${target}`).toBeTruthy()
    }
  })

  it('a downloaded guide carries its pictures inside the file', async () => {
    const blob = new Blob([Uint8Array.from([137, 80, 78, 71])], { type: 'image/png' })
    const html = '<p><img class="md-image" src="/assets/a.png" alt="A"></p><img class="md-image" src="/assets/a.png" alt="B">'
    const result = await inlineImages(html, async () => blob)
    expect(result).not.toContain('/assets/a.png')
    expect(result.match(/src="data:image\/png;base64,iVBORw==/g)).toHaveLength(2)
    expect(await inlineImages(html, async () => { throw new Error('offline') })).toBe(html)
  })

  it('the guide file next to the setup carries its pictures inside the file', async () => {
    for (const { language, html } of await guideFiles('erste-studie')) {
      expect(html, language).toContain('<img class="md-image" src="data:image/png;base64,')
      expect(html, language).not.toMatch(/src="(?!data:)/)
    }
  })
})
