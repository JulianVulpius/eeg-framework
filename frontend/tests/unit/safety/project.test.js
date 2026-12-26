import fs from 'node:fs'
import path from 'node:path'
import { describe, expect, it } from 'vitest'
import * as sfc from 'vue/compiler-sfc'
import { locale, read, ROOT } from '../support.js'

describe('one framework, license and test window', () => {
  it('the project folder runs the same framework: no development label in title or header', () => {
    expect(read('frontend/src/App.vue')).not.toMatch(/development/)
    expect(read('frontend/src/layouts/MainLayout.vue')).not.toMatch(/development|dev-badge/)
    expect(read('frontend/src/composables/useAuth.js')).not.toMatch(/development/)
    for (const language of ['de', 'en']) {
      expect(locale(language).app, language).toBeUndefined()
      expect(JSON.stringify(locale(language))).not.toMatch(/Entwicklerkopie|Entwicklerfassung|development copy/)
    }
  })

  it('opening the test page may take longer than an ordinary request', () => {
    const page = read('frontend/src/views/admin/TestCentreView.vue')
    expect(page).toContain('timeout: OPEN_TIMEOUT_MS')
    expect(Number(page.match(/const OPEN_TIMEOUT_MS = (\d+)/)[1])).toBeGreaterThanOrEqual(30000)
  })

  it('the help menu names the license and links the source code', () => {
    const menu = read('frontend/src/components/help/TourMenu.vue')
    expect(menu).toContain('data-testid="app-license"')
    expect(read('frontend/src/config/project.js')).toContain("'https://github.com/JulianVulpius/eeg-framework'")
    for (const language of ['de', 'en']) expect(locale(language).help.license).toMatch(/AGPL/)
    expect(read('LICENSE')).toContain('GNU AFFERO GENERAL PUBLIC LICENSE')
    expect(read('LICENSE').split('\n').length).toBe(662)
  })

  it('on Windows the test page is a window of its own that stays when the app closes', () => {
    const page = read('frontend/src/views/admin/TestCentreView.vue')
    expect(page).toContain("state.value?.own_window ? null : window.open('', '_blank')")
    expect(page).toContain('data-testid="tests-opened"')
    for (const language of ['de', 'en']) expect(locale(language).test_centre.opened_window, language).toBeTruthy()
  })
})

describe('no comments in the code', () => {
  const filesIn = (dir, endings) => fs.readdirSync(path.join(ROOT, dir), { withFileTypes: true }).flatMap(entry => {
    const relative = path.join(dir, entry.name)
    if (entry.isDirectory()) return entry.name === 'node_modules' ? [] : filesIn(relative, endings)
    return endings.some(ending => entry.name.endsWith(ending)) ? [relative] : []
  })
  const KEEP = /^\s*(eslint|global\b|@vite-ignore|istanbul|c8\b|@ts-|#__PURE__)/
  const jsComments = (code) => sfc.babelParse(code, { sourceType: 'module', plugins: ['jsx'] }).comments
    .filter(comment => !KEEP.test(comment.value)).length
  const templateComments = (node) => (node.type === 3 ? 1 : 0) +
    [...(node.children || []), ...(node.branches || [])].reduce((sum, child) => sum + templateComments(child), 0)

  it('the web app carries no comments - the reasons are in docs/ENTWICKLUNG.md and docs/modules.md', () => {
    const found = []
    for (const file of filesIn('frontend/src', ['.vue', '.js', '.css'])) {
      const text = read(file)
      let count = 0
      if (file.endsWith('.js')) count = jsComments(text)
      else if (file.endsWith('.css')) count = (text.match(/\/\*/g) || []).length
      else {
        const { descriptor } = sfc.parse(text)
        for (const block of [descriptor.script, descriptor.scriptSetup].filter(Boolean)) count += jsComments(block.content)
        if (descriptor.template) count += templateComments(descriptor.template.ast)
        for (const style of descriptor.styles) count += (style.content.match(/\/\*/g) || []).length
      }
      if (count) found.push(`${file}: ${count}`)
    }
    expect(found).toEqual([])
    expect(read('docs/ENTWICKLUNG.md')).toContain('## 3. Rights')
  })
})
