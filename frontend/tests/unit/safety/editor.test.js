import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { SRC, read, rel, report, walk } from '../support.js'

const CLEANER = path.join(SRC, 'utils', 'ui', 'safeHtml.js')
const RUNNER_BLOCK = path.join(SRC, 'components', 'domain', 'runner', 'StandardTextBlock.vue')
const converts = (source) => /\btoQuill2Html\(/.test(source)

describe('text blocks keep their lists (editor Quill 2)', () => {
  it('every editor and the runner text block convert saved text first', () => {
    const editors = walk(SRC, ['.vue']).filter(file => read(file).includes('<QuillEditor'))
    expect(editors.length, 'no editor (<QuillEditor>) found - check the rule').toBeGreaterThan(0)
    const problems = [...editors, RUNNER_BLOCK].filter(file => !converts(read(file)))
      .map(file => `${rel(file)}: saved text without toQuill2Html(...)`)
    expect(problems, report(problems, 'Here the lists of old text blocks get lost:',
      'Convert text from the database with toQuill2Html() before the editor or the display (utils/ui/editorHtml.js).'))
      .toEqual([])
  })

  it('one place cleans HTML and lets a link open beside the page, so a link in a text never closes the session', () => {
    const cleaners = walk(SRC, ['.vue', '.js']).filter(file => read(file).includes("'dompurify'")).map(rel)
    expect(cleaners).toEqual([rel(CLEANER)])
    expect(read(CLEANER)).toContain("ADD_ATTR: ['target']")
    expect(read(RUNNER_BLOCK)).toMatch(/\bsafeHtml\(toQuill2Html\(/)
  })
})
