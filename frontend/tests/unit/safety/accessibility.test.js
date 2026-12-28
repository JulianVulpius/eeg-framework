import path from 'node:path'
import { describe, expect, it } from 'vitest'
import * as sfc from 'vue/compiler-sfc'
import { SRC, read, rel, report, walk } from '../support.js'

const ELEMENT = 1
const TEXT = 2
const INTERPOLATION = 5
const ATTRIBUTE = 6
const DIRECTIVE = 7
const FIELDS = ['input', 'select', 'textarea', 'DateInput', 'NumberInput']
const SKIPPED_INPUT_TYPES = ['hidden', 'submit', 'button', 'reset', 'image']

const attr = (node, name) => node.props.find(p => (p.type === ATTRIBUTE && p.name === name) ||
  (p.type === DIRECTIVE && p.name === 'bind' && p.arg?.content === name))
const directive = (node, name) => node.props.find(p => p.type === DIRECTIVE && p.name === name)
const staticValue = (node, name) => {
  const found = attr(node, name)
  return found && found.type === ATTRIBUTE ? (found.value?.content ?? '') : null
}
const isComponent = (node) => node.tagType === 1 || /[A-Z-]/.test(node.tag)
const hiddenFromReaders = (node) => staticValue(node, 'aria-hidden') === 'true' || attr(node, 'hidden') ||
  (staticValue(node, 'class') || '').split(/\s+/).includes('hidden')
const isNamedByItsUser = (node) => node.props.some(p => p.type === DIRECTIVE && p.name === 'bind' && !p.arg)
const isField = (node) => node.type === ELEMENT && FIELDS.includes(node.tag) &&
  !SKIPPED_INPUT_TYPES.includes(staticValue(node, 'type')) && !hiddenFromReaders(node)

function fieldsIn (node, found = []) {
  if (isField(node)) found.push(node)
  for (const child of node.children || []) fieldsIn(child, found)
  return found
}

function names (node) {
  if (node.type === TEXT) return node.content.trim() !== ''
  if (node.type === INTERPOLATION) return true
  if (node.type !== ELEMENT) return (node.children || []).some(names)
  if (hiddenFromReaders(node)) return false
  if (node.tag === 'AppIcon') return Boolean(attr(node, 'label'))
  if (isComponent(node) && !['router-link', 'RouterLink'].includes(node.tag)) return true
  if (directive(node, 'text') || directive(node, 'html') || node.tag === 'slot') return true
  if (attr(node, 'aria-label') || attr(node, 'aria-labelledby') || attr(node, 'title')) return true
  if (node.tag === 'img') return Boolean(attr(node, 'alt')) && staticValue(node, 'alt') !== ''
  return (node.children || []).some(names)
}

function check (file) {
  const { descriptor, errors } = sfc.parse(read(file), { filename: file })
  if (errors.length || !descriptor.template?.ast) return []
  const problems = []
  const where = (node) => `${rel(file)}:${node.loc.start.line}`
  const fors = new Set()
  const linked = new Set()
  ;(function labels (node, parent) {
    if (node.type === ELEMENT && node.tag === 'label') {
      const target = attr(node, 'for')
      if (target) fors.add(target.type === ATTRIBUTE ? target.value?.content : '(bound)')
      else if (!fieldsIn(node).length && parent) {
        const around = fieldsIn(parent)
        if (around.length === 1) linked.add(around[0])
      }
    }
    for (const child of node.children || []) labels(child, node.type === ELEMENT ? node : parent)
  })(descriptor.template.ast, null)

  ;(function visit (node, inLoop, inLabel) {
    if (node.type !== ELEMENT) {
      for (const child of node.children || []) visit(child, inLoop, inLabel)
      return
    }
    const loop = inLoop || Boolean(directive(node, 'for'))
    const id = staticValue(node, 'id')
    if (id && loop) problems.push(`${where(node)} id="${id}" in einer Schleife (v-for): jede Zeile bekommt dieselbe id`)
    if (isField(node)) {
      const own = attr(node, 'aria-label') || attr(node, 'aria-labelledby') || attr(node, 'title') || attr(node, 'placeholder')
      const idAttr = attr(node, 'id')
      const byFor = idAttr && (idAttr.type === DIRECTIVE || fors.has(idAttr.value?.content))
      if (!own && !inLabel && !linked.has(node) && !byFor && !isNamedByItsUser(node)) {
        problems.push(`${where(node)} <${node.tag}> ohne Beschriftung (<label>, aria-label oder title)`)
      }
    }
    const control = node.tag === 'button' || (node.tag === 'a' && attr(node, 'href')) || ['router-link', 'RouterLink'].includes(node.tag)
    if (control && !hiddenFromReaders(node) && !names(node) && !attr(node, 'value')) {
      problems.push(`${where(node)} <${node.tag}> ohne Namen: nur ein Symbol? aria-label oder title ergänzen`)
    }
    if (node.tag === 'img' && !attr(node, 'alt')) problems.push(`${where(node)} <img> ohne alt (alt="" für reine Zierde)`)
    for (const child of node.children || []) visit(child, loop, inLabel || node.tag === 'label')
  })(descriptor.template.ast, false, false)
  return problems
}

const components = walk(SRC, ['.vue'])

describe('accessibility of the templates', () => {
  it('there are components to check', () => {
    expect(components.length).toBeGreaterThan(50)
  })

  it('buttons, links, fields and images have names for screen readers', () => {
    const problems = components.flatMap(check)
    expect(problems, report(problems, 'Diese Stellen sind ohne Bildschirm nicht bedienbar (Screenreader):',
      'Knöpfe mit nur einem Symbol brauchen aria-label oder title, Felder eine <label>, Bilder ein alt. ' +
      'Beispiel: <button :aria-label="$t(\'actions.close\')">✕</button>')).toEqual([])
  })

  it('tabs are tabs for screen readers too: BaseTabs, or role="tab" with aria-selected', () => {
    const problems = []
    for (const file of components) {
      if (file.endsWith(`${path.sep}BaseTabs.vue`)) continue
      const template = (read(file).match(/<template>([\s\S]*)<\/template>/) || [])[1] || ''
      if (/class="[^"]*\btab-btn\b|'tab-btn'/.test(template)) problems.push(`${rel(file)}: Reiter als einfacher Knopf (tab-btn) - <BaseTabs> verwenden`)
      for (const match of template.matchAll(/<[a-z][\w-]*\b[^>]*\brole="tab"[^>]*>/g)) {
        if (!/aria-selected/.test(match[0])) problems.push(`${rel(file)}: role="tab" ohne aria-selected`)
      }
    }
    expect(problems, report(problems, 'Reiter ohne Rolle für Bildschirmleser:', 'components/ui/BaseTabs.vue verwenden.')).toEqual([])
  })
})
