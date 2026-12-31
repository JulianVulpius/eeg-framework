import path from 'node:path'
import { describe, expect, it } from 'vitest'
import * as sfc from 'vue/compiler-sfc'
import { SRC, isFile, lineOf, read, rel, report, sourceFiles, walk } from '../support.js'

const components = walk(SRC, ['.vue'])
const GLOBALS = new Set(['$t', '$te', '$tm', '$rt', '$d', '$n', '$route', '$router', '$i18n', '$attrs', '$slots', '$emit',
  '$props', '$refs', '$el', '$data', '$options', '$parent', '$root', '$forceUpdate', '$nextTick', '$watch'])

function compile (file) {
  const source = read(file)
  const { descriptor, errors } = sfc.parse(source, { filename: file })
  return { source, descriptor, errors }
}

const DECIMAL_FIELD_OF_THE_BROWSER = /<input\b(?=[^>]*\stype="number")(?=[^>]*step="[^"]*(any|\.\d))/
const BOUND_TYPE_OTHER_THAN_TEXT_OR_NUMBER = /<input\b[^>]*\s:type="(?![^"]*\? '(text|password|number)' : '(text|password|number)'")/

const where = (file, error) => {
  const line = error?.loc?.start?.line
  return `${rel(file)}${line ? `:${line}` : ''}`
}

describe('components (.vue)', () => {
  it('there are components to check', () => {
    expect(components.length).toBeGreaterThan(50)
  })

  it('every component compiles (template, script, style)', () => {
    const problems = []
    for (const file of components) {
      const { descriptor, errors } = compile(file)
      if (errors.length) {
        for (const error of errors) problems.push(`${where(file, error)} ${error.message}`)
        continue
      }
      let bindings
      try {
        if (descriptor.script || descriptor.scriptSetup) bindings = sfc.compileScript(descriptor, { id: 'check' }).bindings
      } catch (error) {
        problems.push(`${rel(file)} <script>: ${String(error.message).split('\n')[0]}`)
        continue
      }
      if (descriptor.template) {
        const result = sfc.compileTemplate({ source: descriptor.template.content, filename: file, id: 'check',
          compilerOptions: { bindingMetadata: bindings } })
        for (const error of result.errors) {
          const line = (error.loc?.start?.line || 0) + (descriptor.template.loc?.start?.line || 1) - 1
          problems.push(`${rel(file)}:${line} <template>: ${error.message || error}`)
        }
      }
      for (const style of descriptor.styles) {
        const result = sfc.compileStyle({ source: style.content, filename: file, id: 'data-v-check', scoped: style.scoped })
        for (const error of result.errors) problems.push(`${rel(file)} <style>: ${error.message}`)
      }
    }
    expect(problems, report(problems, 'These components cannot be compiled:',
      'Usually a tag is not closed (<div> without </div>), a quotation mark is missing or {{ }} is incomplete.')).toEqual([])
  })

  it('templates only use names the component defines', () => {
    const problems = []
    for (const file of components) {
      const { descriptor, errors } = compile(file)
      if (errors.length || !descriptor.scriptSetup || !descriptor.template) continue
      let output
      try {
        output = sfc.compileScript(descriptor, { id: 'check', inlineTemplate: true }).content
      } catch {
        continue
      }
      const unknown = [...new Set([...output.matchAll(/_ctx\.([A-Za-z_$][\w$]*)/g)].map(m => m[1]))]
        .filter(name => !GLOBALS.has(name))
      for (const name of unknown) {
        const index = descriptor.template.content.search(new RegExp(`(?<![\\w$.])${name.replace(/\$/g, '\\$')}(?![\\w$])`))
        const line = index >= 0 ? lineOf(descriptor.template.content, index) + descriptor.template.loc.start.line - 1 : ''
        problems.push(`${rel(file)}${line ? `:${line}` : ''} "${name}"`)
      }
    }
    expect(problems, report(problems, 'These names are in the <template>, but do not exist in the <script setup>:',
      'Probably a variable/function was renamed or deleted - the page would show an error when it opens. ' +
      'Adapt the name in the template or create it in the script again.')).toEqual([])
  })
})

describe('imports between the files of the app', () => {
  const IMPORT = /(?:\bfrom\s*|\bimport\s*\(\s*|^\s*import\s+)(['"])((?:\.{1,2}\/|@\/)[^'"]+)\1/gm
  const CANDIDATES = ['', '.js', '.vue', '.json', '.mjs', '/index.js']

  it('every imported file exists', () => {
    const problems = []
    for (const file of sourceFiles()) {
      const source = read(file)
      for (const match of source.matchAll(IMPORT)) {
        const target = match[2].split('?')[0]
        const base = target.startsWith('@/') ? path.join(SRC, target.slice(2)) : path.resolve(path.dirname(file), target)
        if (!CANDIDATES.some(ext => isFile(base + ext))) {
          problems.push(`${rel(file)}:${lineOf(source, match.index)} importiert "${match[2]}"`)
        }
      }
    }
    expect(problems, report(problems, 'These files are imported but do not exist (renamed, moved, deleted?):',
      'Restore the file or adapt the path in the named line.')).toEqual([])
  })

  it('yes/no attributes are not bound to a text that starts empty', () => {
    const problems = []
    const BOOLEAN = /:(disabled|readonly|required|checked|selected|hidden|multiple)="\s*(\w+)\s*(?:\|\|[^"]*)?"/g
    for (const file of components) {
      const source = read(file)
      const texts = new Set([...source.matchAll(/\bconst (\w+) = ref\(\s*(?:''|"")\s*\)/g)].map(match => match[1]))
      if (!texts.size) continue
      for (const match of source.matchAll(BOOLEAN)) {
        if (texts.has(match[2])) problems.push(`${rel(file)}:${lineOf(source, match.index)} :${match[1]}="${match[2]}…"`)
      }
    }
    expect(problems, report(problems, 'These attributes depend on a text that starts empty. Vue sets them then (empty text = on):',
      'Write !!name in the named line (or let the ref start with false/null).')).toEqual([])
  })
})

describe('one way for the same thing', () => {
  const pagesWith = (pattern, allowed) => components.filter(file => !file.endsWith(allowed) && pattern.test(read(file))).map(rel)

  it.each([
    ['a date is typed into DateInput, because the field of the browser follows Windows', /type="(date|time|datetime-local)"/, 'DateInput.vue'],
    ['a bound type of a field names what it can be, and that is no date', BOUND_TYPE_OTHER_THAN_TEXT_OR_NUMBER, 'DateInput.vue'],
    ['a number that may have a comma is typed into NumberInput, because the field of the browser follows its language', DECIMAL_FIELD_OF_THE_BROWSER,
      'NumberInput.vue'],
    ['tabs are BaseTabs, with the keys and roles that belong to them', /<button[^>]*class="[^"]*\btab-btn\b/, 'BaseTabs.vue']
  ])('%s', (_name, pattern, allowed) => {
    expect(pagesWith(pattern, allowed)).toEqual([])
  })

  it('every chart uses the colours of the theme', () => {
    const charts = components.filter(file => /from 'chart\.js/.test(read(file)))
    expect(charts.length).toBeGreaterThan(1)
    expect(charts.filter(file => !/useChartColours\(\)[^]*themed\(/.test(read(file))).map(rel)).toEqual([])
  })
})
