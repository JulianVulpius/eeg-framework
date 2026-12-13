import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { toQuill2Html } from '@/utils/editorHtml'
import { plainText, renderInline, renderMarkdown } from '@/utils/markdown'
import { analysisParams, conditionParams, questionCellLabel } from '@/utils/studyAnalysis'
import { placePopover, unionBox } from '@/utils/tours'

const SRC = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'src')
const read = (file) => fs.readFileSync(path.join(SRC, ...file.split('/')), 'utf8')

describe('question summary split by a condition (iteration 17)', () => {
  it('turns the choice of the select into the query of the server', () => {
    expect(conditionParams('subject:12')).toEqual({ condition_question: '12', condition_from: 'subject' })
    expect(conditionParams('session:3')).toEqual({ condition_question: '3', condition_from: 'session' })
  })

  it('sends nothing for "group and phase" or a broken value', () => {
    for (const value of ['', null, undefined, 'planet:1', 'subject:', 'subject:abc', 'subject:12x', ' subject:1', 12]) {
      expect(conditionParams(value), String(value)).toEqual({})
    }
  })

  it('keeps the condition out of the filters (the biosignal tab has its own condition_question)', () => {
    const params = analysisParams({ event: 7, group: 2, pageGroup: 3, dateFrom: '2026-01-01', dateTo: '2026-02-01' })
    expect(Object.keys(params)).not.toContain('condition_question')
    expect(Object.keys(params)).not.toContain('condition_from')
  })

  it('labels the columns: answer and phase when split, group and phase otherwise', () => {
    const yesNo = { noAnswer: 'keine Antwort', option: (v) => (v === 'true' ? 'Ja' : v === 'false' ? 'Nein' : v) }
    expect(questionCellLabel({ condition: 'rechts', group: '', phase_order: 1, phase: 'Intro' }, yesNo))
      .toBe('rechts · 1. Intro')
    expect(questionCellLabel({ condition: '', group: '', phase_order: 2, phase: 'Test' }, yesNo))
      .toBe('keine Antwort · 2. Test')
    expect(questionCellLabel({ condition: 'true', group: '', phase_order: 1, phase: 'Intro' }, yesNo))
      .toBe('Ja · 1. Intro')
    expect(questionCellLabel({ condition: null, group: 'Placebo', phase_order: 1, phase: 'Intro' }, yesNo))
      .toBe('1. Intro (Placebo)')
    expect(questionCellLabel({ group: '', phase: 'Alle' }, yesNo)).toBe('Alle')
    expect(questionCellLabel({ condition: '', phase: 'Intro' })).toBe('– · Intro')
    expect(questionCellLabel(null)).toBe('')
  })

  it('the page sends the condition with the summary and the CSV of the questions', () => {
    const source = read('views/session/StudyAnalysisView.vue')
    expect(source).toContain('...conditionParams(questionSplit.value)')
    expect(source).toMatch(/what === 'questions' \? conditionParams\(questionSplit\.value\)/)
    expect(source).toMatch(/onEventChange = \(\) => \{[^}]*questionSplit\.value = ''/)
  })
})

describe('engine status on tablets of the lab network (iteration 17)', () => {
  it('the page asks the engine whether this device may control it', () => {
    const view = read('views/session/BiosignalLslView.vue')
    expect(view).toContain('status.value?.control !== false')
    expect(view).toContain(':controls="engineControl"')
    expect(view).toContain("$t('lsl.status.view_only')")
    expect(view).not.toContain(':disabled="!canEdit"')
  })

  it('a source card without control shows the state but no buttons', () => {
    const card = read('components/domain/lsl/LslSourceCard.vue')
    expect(card).toMatch(/controls: \{ type: Boolean, default: true \}/)
    expect(card).toContain('v-if="!source.running && controls"')
    expect(card).toMatch(/v-if="controls" type="button" class="btn btn-danger/)
    expect(card).toMatch(/if \(props\.controls && /)
  })
})

describe('the manual inside the app (iteration 17)', () => {
  const ROOT = path.resolve(SRC, '..', '..')
  const handbook = fs.readFileSync(path.join(ROOT, 'docs', 'HANDBUCH.md'), 'utf8')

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

  it('gives every chapter of docs/HANDBUCH.md its own anchor and leaves no Markdown behind', () => {
    const sections = renderMarkdown(handbook)
    const chapters = handbook.split('\n').filter(line => line.startsWith('## ')).map(line => line.slice(3).trim())
    expect(sections.filter(s => s.title).map(s => s.title)).toEqual(chapters.map(plainText))
    const ids = sections.map(s => s.id)
    expect(new Set(ids).size).toBe(ids.length)
    for (const section of sections) {
      expect(section.html, section.id).not.toMatch(/\*\*|\]\(|^#|<script/m)
    }
    expect(sections.some(s => s.text.includes('übungsstudie'))).toBe(true)
  })

  it('the help menu opens the manual, and both servers can read it', () => {
    expect(read('router/index.js')).toContain("path: 'help'")
    expect(read('components/tour/TourMenu.vue')).toContain('to="/help"')
    expect(read('views/HandbookView.vue')).toMatch(/import \{ useHandbook \} from .@\/composables\/useHandbook./)
    const source = read('composables/useHandbook.js')
    expect(source).toContain("import german from '../../../docs/HANDBUCH.md?raw'")
    expect(source).toContain("import english from '../../../docs/MANUAL.md?raw'")
    const config = fs.readFileSync(path.join(SRC, '..', 'vite.config.js'), 'utf8')
    const build = fs.readFileSync(path.join(SRC, '..', 'scripts', 'build-if-needed.mjs'), 'utf8')
    for (const file of ['HANDBUCH.md', 'MANUAL.md']) {
      expect(config, file).toContain(`new URL('../docs/${file}', import.meta.url)`)
      expect(build, file).toContain(`'../docs/${file}'`)
    }
  })
})

describe('what the first full click test run found (iteration 17)', () => {
  it('the tour card keeps clear of an open list in its target', () => {
    const field = { top: 120, left: 260, bottom: 260, right: 1380, width: 1120, height: 140 }
    const list = { top: 235, left: 290, bottom: 310, right: 1350, width: 1060, height: 75 }
    const both = unionBox(field, list)
    expect(both).toEqual({ top: 120, left: 260, bottom: 310, right: 1380, width: 1120, height: 190 })
    const card = placePopover(both, { width: 380, height: 220 }, { width: 1400, height: 900 })
    expect(card.top).toBeGreaterThanOrEqual(list.bottom)
    expect(unionBox(field, null)).toBe(field)
    expect(read('components/tour/TourOverlay.vue')).toContain('placePopover(avoidBox(target, box.value)')
  })

  it('the practice study is only deleted after a question', () => {
    expect(read('components/tour/TourList.vue')).toMatch(/const removePractice = \(\) => \{\s*requireConfirmation\(/)
  })

  it('every column filter button is named after its column', () => {
    for (const name of ['ColumnHeaderFilter', 'ColumnHeaderSearchSelectFilter', 'ColumnHeaderRangeFilter',
      'ColumnHeaderDateFilter', 'ColumnHeaderSelectFilter', 'ColumnHeaderMultiFilter']) {
      const source = read(`components/table/${name}.vue`)
      expect(source, name).toContain(`:aria-label="$t('common.filter_by', { column: title })"`)
    }
  })
})

describe('text from the editor after the update to Quill 2 (npm audit fix, iteration 17)', () => {
  it('turns bullet and numbered lists of Quill 1 into the form of Quill 2', () => {
    expect(toQuill2Html('<p>Bitte:</p><ul><li>eins</li><li class="ql-indent-1">zwei</li></ul><ol><li>drei</li></ol>'))
      .toBe('<p>Bitte:</p><ol><li data-list="bullet">eins</li><li data-list="bullet" class="ql-indent-1">zwei</li></ol>' +
        '<ol><li data-list="ordered">drei</li></ol>')
    expect(toQuill2Html('<UL><LI>gross</LI></UL>')).toBe('<ol><li data-list="bullet">gross</LI></ol>')
  })

  it('keeps the ticks of check lists', () => {
    expect(toQuill2Html('<ul data-checked="true"><li>fertig</li></ul><ul data-checked="false"><li>offen</li></ul>'))
      .toBe('<ol><li data-list="checked">fertig</li></ol><ol><li data-list="unchecked">offen</li></ol>')
  })

  it('gives numbered items saved since the update their kind back', () => {
    const saved = '<ol><li><span class="ql-ui" contenteditable="false"></span>Schritt 1</li></ol>'
    expect(toQuill2Html(saved)).toBe('<ol><li data-list="ordered"><span class="ql-ui" contenteditable="false"></span>Schritt 1</li></ol>')
  })

  it('leaves text of Quill 2, text without lists and other values as they are', () => {
    const quill2 = '<ol><li data-list="bullet"><span class="ql-ui" contenteditable="false"></span>a</li>' +
      '<li data-list="ordered" class="ql-indent-1">b</li></ol>'
    expect(toQuill2Html(quill2)).toBe(quill2)
    const once = toQuill2Html('<ul><li>x</li></ul>')
    expect(toQuill2Html(once)).toBe(once)
    const plain = '<h2>Willkommen</h2><p><strong>Hallo</strong> <a href="https://example.org">Link</a></p>'
    expect(toQuill2Html(plain)).toBe(plain)
    expect(toQuill2Html('<p>link: <link> listing</p>')).toBe('<p>link: <link> listing</p>')
    for (const value of ['', null, undefined, 42]) expect(toQuill2Html(value)).toBe(value)
  })

  it('the editor gets old text converted, the runner shows old and new text like the editor', () => {
    const view = read('views/events/ComponentManagerView.vue')
    expect(view).toMatch(/import \{ toQuill2Html \} from '@\/utils\/editorHtml'/)
    expect(view).toContain('textContent.value = toQuill2Html(parsed.text)')
    const block = read('components/domain/runner/StandardTextBlock.vue')
    expect(block).toContain('DOMPurify.sanitize(toQuill2Html(rawText))')
    expect(block).toContain(":deep(li[data-list=\"bullet\"])::before { content: '\\2022'; }")
    expect(block).toContain(":deep(li[data-list=\"ordered\"])::before { content: counter(list-0, decimal) '.'; }")
    expect(block).toContain(':deep(li[data-list]) { list-style-type: none; counter-set: list-1 list-2 list-3; }')
    expect(block).toContain(':deep(.ql-ui) { display: none; }')
  })
})

describe('what the run after the package updates found (iteration 17)', () => {
  it('the list of tours shows the practice study buttons only after the server answered', () => {
    const menu = read('components/tour/TourList.vue')
    expect(menu).toContain('<p v-if="!tour.practiceLoaded.value" class="hint-text" role="status">')
    expect(menu).toContain('<template v-else-if="tour.practice.value">')
    const composable = read('composables/useTour.js')
    expect(composable).toMatch(/finally \{\s*state\.practiceLoaded = true/)
    expect(composable).toContain('practiceLoaded: computed(() => state.practiceLoaded)')
  })
})
