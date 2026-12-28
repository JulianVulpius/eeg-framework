import { describe, it, expect } from 'vitest'
import fs from 'node:fs'
import path from 'node:path'
import { ROOT as root, SRC, read } from '../support.js'
import exceptions from './doc-labels.exceptions.json'

const de = JSON.parse(read(path.join(SRC, 'locales', 'de.json')))
const en = JSON.parse(read(path.join(SRC, 'locales', 'en.json')))
const guides = fs.readdirSync(path.join(root, 'docs', 'anleitungen'))
const documents = {
  de: ['README.de.md', 'docs/HANDBUCH.md', 'docs/INSTALLATION.md', 'docs/FUNKTIONEN.md', 'docs/datenschutz.md',
    ...guides.filter(name => name.endsWith('.de.md')).map(name => `docs/anleitungen/${name}`)],
  en: ['README.md', 'docs/MANUAL.md', 'docs/INSTALLATION.en.md', 'docs/FEATURES.md', 'docs/datenschutz.en.md',
    ...guides.filter(name => name.endsWith('.en.md')).map(name => `docs/anleitungen/${name}`)],
}

function normalise (text) {
  return text.replace(/\{[^}]*\}/g, ' ').replace(/\.\.\.|…/g, ' ').replace(/\s+/g, ' ').trim()
    .replace(/[.:]+$/, '').trim().toLowerCase()
}

function localeValues (locale) {
  const values = new Set()
  const walk = node => {
    if (typeof node === 'string') values.add(normalise(node))
    else Object.values(node).forEach(walk)
  }
  walk(locale)
  return [...values]
}

function known (label, values) {
  const wanted = normalise(label.replace(/^\+ /, '').replace(/^\d+\.? /, ''))
  if (!wanted) return true
  return values.some(value => value === wanted ||
    (value.startsWith(wanted) && [': ', ' (', ', ', '. '].some(next => value.startsWith(next, wanted.length))))
}

function labels (file) {
  const text = fs.readFileSync(path.join(root, file), 'utf8').replace(/\r\n/g, '\n')
    .replace(/```[\s\S]*?```/g, '').replace(/`[^`\n]*`/g, '')
    .replace(/\[([^\]\n]+)\]\([^)\n]+\)/g, '$1')
    .replace(/([^\n])\n(?!\n)(?![|#*\-\d])/g, '$1 ')
  const found = []
  const add = span => span.split('→').map(part => part.trim()).filter(Boolean).forEach(part => found.push(part))
  for (const match of text.matchAll(/\*\*([^*\n]+?)\*\*/g)) {
    const span = match[1].replace(/\s+/g, ' ')
    if (span.includes('→') || (!/[.:?!]$/.test(span) && span.split(' ').length <= 6)) add(span)
  }
  const rest = text.replace(/\*\*[^*\n]+?\*\*/g, '')
  for (const match of rest.matchAll(/(?<![*\w])\*([^*\n]+?)\*(?![*\w])/g)) {
    if (match[1].includes('→')) add(match[1])
  }
  return found
}

describe('the documents name buttons and menus as the app does', () => {
  for (const [language, locale] of [['de', de], ['en', en]]) {
    const values = localeValues(locale)
    const allowed = new Set(exceptions[language])
    const used = new Set()
    const unknown = []
    for (const file of documents[language]) {
      for (const label of labels(file)) {
        if (known(label, values)) continue
        if (allowed.has(label)) used.add(label)
        else unknown.push(`${file}: ${label}`)
      }
    }

    it(`${language}: every bold name and every menu path is a text of the app or a listed exception`, () => {
      expect(unknown, 'Diese Namen stehen fett oder als Menüpfad in einem Dokument, aber nicht in ' +
        `frontend/src/locales/${language}.json. Entweder heißt der Knopf anders (Dokument anpassen), oder der ` +
        'Name gehört nicht zur App (Windows, Browser, Setup, Betonung): dann in ' +
        'frontend/tests/unit/safety/doc-labels.exceptions.json eintragen.').toEqual([])
    })

    it(`${language}: the list of exceptions holds nothing that is no longer needed`, () => {
      expect([...allowed].filter(label => !used.has(label)), 'Diese Ausnahmen kommen in keinem Dokument mehr vor ' +
        'oder stehen inzwischen in der Sprachdatei: aus doc-labels.exceptions.json entfernen.').toEqual([])
    })
  }

  it('the check reads documents of both languages', () => {
    for (const files of Object.values(documents)) {
      expect(files.length).toBeGreaterThanOrEqual(10)
      for (const file of files) expect(fs.existsSync(path.join(root, file)), file).toBe(true)
    }
  })
})
