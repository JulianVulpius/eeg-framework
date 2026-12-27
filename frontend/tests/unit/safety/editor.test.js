import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { SRC, exists, read, rel, report, walk } from '../support.js'

const CONVERTER = path.join(SRC, 'utils', 'ui', 'editorHtml.js')
const CLEANER = path.join(SRC, 'utils', 'ui', 'safeHtml.js')
const RUNNER_BLOCK = path.join(SRC, 'components', 'domain', 'runner', 'StandardTextBlock.vue')
const converts = (source) => /\btoQuill2Html\(/.test(source)

describe('text blocks keep their lists (editor Quill 2)', () => {
  it('the conversion of old lists exists', () => {
    expect(exists(CONVERTER), `${rel(CONVERTER)} fehlt`).toBe(true)
    expect(read(CONVERTER)).toMatch(/export function toQuill2Html\b/)
  })

  it('every editor and the runner text block convert saved text first', () => {
    const editors = walk(SRC, ['.vue']).filter(file => read(file).includes('<QuillEditor'))
    expect(editors.length, 'kein Editor (<QuillEditor>) gefunden - Regel prüfen').toBeGreaterThan(0)
    const problems = [...editors, RUNNER_BLOCK].filter(file => !converts(read(file)))
      .map(file => `${rel(file)}: gespeicherter Text ohne toQuill2Html(...)`)
    expect(problems, report(problems, 'Hier gehen die Listen alter Textbausteine verloren:',
      'Text aus der Datenbank vor dem Editor bzw. der Anzeige mit toQuill2Html() umwandeln (utils/ui/editorHtml.js).'))
      .toEqual([])
  })

  it('one place cleans HTML and lets a link open beside the page, so a link in a text never closes the session', () => {
    const cleaners = walk(SRC, ['.vue', '.js']).filter(file => read(file).includes("'dompurify'")).map(rel)
    expect(cleaners).toEqual([rel(CLEANER)])
    expect(read(CLEANER)).toContain("ADD_ATTR: ['target']")
    expect(read(RUNNER_BLOCK)).toMatch(/\bsafeHtml\(toQuill2Html\(/)
  })
})
