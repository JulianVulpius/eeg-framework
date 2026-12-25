import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { SAMPLE_TABLE, problemForAi, wishReady, wishText } from '@/utils/addonAssistant'
import { readAddonResult } from '@/utils/addonResults'
import { addonSettings, checkAnalysisAddon } from '@/utils/analysisAddons'
import { TOURS } from '@/utils/tours'
import { menuStructure } from '@/config/menuConfig'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const read = (...parts) => fs.readFileSync(path.resolve(HERE, '..', '..', ...parts), 'utf8')
const locale = (name) => JSON.parse(read('src', 'locales', `${name}.json`))
const lookup = (data, key) => key.split('.').reduce((node, part) => (node == null ? undefined : node[part]), data)
const PRACTICE = read('src', 'addons', 'analysis', 'practice-double.html')

describe('the add-on assistant (iteration 38)', () => {
  it('the wish names the kind of add-on and, for files, the first lines', () => {
    expect(wishReady({ wish: 'zu kurz' })).toBe(false)
    const step = wishText({ kind: 'step', wish: 'Rechne den Unterschied in Prozent aus.' })
    expect(step).toContain('Rechne den Unterschied')
    expect(step).toContain('"kind": "step"')
    const source = wishText({ kind: 'source', wish: 'Lies die Dateien meiner Pulsuhr ein.', sample: 'Zeit;Puls\n0;71' })
    expect(source).toContain('"kind": "source"')
    expect(source).toContain('Zeit;Puls')
    expect(wishText({ kind: 'step', wish: 'Calculate the difference.' }, 'en')).toContain('returns a new table')
    expect(problemForAi('Der Block fehlt.')).toMatch(/Der Block fehlt\.[\s\S]*vollständigen HTML-Datei/)
  })

  it('the practice answer is a valid add-on, runs on the example table and is named "Lernpfad …"', async () => {
    const checked = checkAnalysisAddon(`Hier ist die Datei:\n\`\`\`html\n${PRACTICE}\n\`\`\`\nViel Erfolg!`)
    expect([checked.ok, checked.manifest.kind]).toEqual([true, 'step'])
    expect(checked.manifest.name.startsWith('Lernpfad')).toBe(true)
    const { settings, missing } = addonSettings(checked.manifest, { spalte: 'wert_a' }, SAMPLE_TABLE)
    expect(missing).toEqual([])
    const scripts = [...checked.code.matchAll(/<script(?![^>]*application\/json)[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]).join('\n')
    let handler = null
    new Function('eeg', scripts)({ analysis (fn) { handler = fn } })
    const result = readAddonResult(await handler(JSON.parse(JSON.stringify({ table: SAMPLE_TABLE, settings }))))
    expect(result.table.rows.map(row => row.mal_faktor)).toEqual([24, 36, 18, 48, 30, 42])
  })

  it('every text of the assistant exists in German and English', () => {
    const missing = []
    for (const lang of ['de', 'en']) {
      const data = locale(lang)
      const keys = ['builder.assistant.title', 'builder.assistant.privacy', 'builder.assistant.privacy_ai', 'tour.learning_kinds.addons',
        ...[1, 2, 3, 4].flatMap(n => [`builder.assistant.steps.${n}`, `builder.assistant.ask.${n}`]),
        ...['step', 'source'].flatMap(kind => [`builder.assistant.kinds.${kind}.title`, `builder.assistant.examples.${kind}.1.text`, `builder.assistant.examples.${kind}.2.text`])]
      for (const key of keys) if (!lookup(data, key)) missing.push(`${lang}: ${key}`)
    }
    expect(missing).toEqual([])
  })
})

describe('the test centre (iteration 39)', () => {
  it('is in the administration menu, has a help chapter, a tour step and its texts', () => {
    const admin = menuStructure.find(area => area.items.some(item => item.route === '/admin/tests'))
    expect(admin).toBeTruthy()
    expect(read('src', 'config', 'helpTopics.js')).toMatch(/'\/admin\/tests', '8a-testzentrum'/)
    expect(TOURS.find(tour => tour.id === 'admin').steps.some(step => step.route === '/admin/tests')).toBe(true)
    for (const lang of ['de', 'en']) {
      const data = locale(lang)
      for (const key of ['nav.test_centre', 'test_centre.intro', 'test_centre.unavailable.installed', 'test_centre.remote',
        'test_centre.states.ok', 'test_centre.states.failed', 'test_centre.states.unfinished', 'tour.admin.steps.tests.body']) {
        expect(lookup(data, key), `${lang}: ${key}`).toBeTruthy()
      }
    }
  })
})
