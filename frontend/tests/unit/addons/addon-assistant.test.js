import { describe, expect, it } from 'vitest'
import {
  ADDON_SKELETON_EN, AI_WISH_PLACEHOLDER, AI_WISH_PLACEHOLDER_EN, buildAiTemplate, buildCorrectionPrompt
} from '@/addons/aiTemplate'
import { buildAnalysisTemplate } from '@/addons/analysisTemplate'
import { addonIn } from '@/addons/inLanguage'
import { buildRecordingTemplate, RECORDING_TEMPLATES } from '@/addons/recordingTemplate'
import { problemForAi, sampleTable, wishReady, wishText } from '@/utils/addons/addonAssistant'
import { readAddonResult } from '@/utils/addons/addonResults'
import { checkAddon } from '@/utils/addons/addons'
import { addonSettings, checkAnalysisAddon } from '@/utils/addons/analysisAddons'
import { read } from '../support.js'

describe('AI template', () => {
  it('has the rules, the skeleton, an example and room for the wish', () => {
    const template = buildAiTemplate()
    expect(template).toContain(AI_WISH_PLACEHOLDER)
    expect(template).toContain('id="eeg-addon"')
    expect(template).toContain('eeg.complete')
    expect(template).toContain('Reaktionstest')
    expect(template).toContain('localStorage')
    const filled = buildAiTemplate('Ein Stroop-Test mit 20 Wörtern')
    expect(filled).toContain('Ein Stroop-Test mit 20 Wörtern')
    expect(filled).not.toContain(AI_WISH_PLACEHOLDER)
  })

  it('builds the follow-up message with the problems', () => {
    const text = buildCorrectionPrompt(['Der key „rt mean“ ist ungültig.', '', 'eeg.complete fehlt.'])
    expect(text).toContain('- Der key „rt mean“ ist ungültig.')
    expect(text).toContain('- eeg.complete fehlt.')
    expect(text.split('\n').filter(line => line.startsWith('- ')).length).toBe(2)
  })
})

describe('AI template in English', () => {
  it('follows the language of the app', () => {
    const english = buildAiTemplate('', 'en')
    expect(english).toContain(AI_WISH_PLACEHOLDER_EN)
    expect(english).toContain('## 2. Rules')
    expect(english).toContain('NEVER wait in a loop')
    expect(english).not.toContain(AI_WISH_PLACEHOLDER)
    expect(buildAiTemplate('A Stroop task', 'en-GB')).toContain('A Stroop task')
    expect(buildAiTemplate()).toContain('## 2. Regeln')
    expect(buildAiTemplate()).toContain('NIE in einer Schleife warten')
    const skeleton = checkAddon(ADDON_SKELETON_EN)
    expect(skeleton.ok).toBe(true)
    expect(skeleton.notes).toEqual([])
    expect(buildCorrectionPrompt(['The key is invalid.'], 'en')).toContain('Please correct the file.')
    expect(buildCorrectionPrompt(['Der key ist ungültig.'])).toContain('Bitte korrigiere die Datei.')
  })

  it('no template mixes the languages, neither in the skeleton nor in the example', () => {
    const builders = [buildAiTemplate, buildAnalysisTemplate, (wish, language) => buildRecordingTemplate(wish, { language }),
      ...['recording', 'step', 'source'].map(kind => (wish, language) => buildRecordingTemplate(wish, { language, python: true, kind }))]
    for (const build of builders) {
      expect(build('A wish', 'en')).not.toMatch(/[äöüßÄÖÜ„]|\b(?:und|der|die|das|ein|eine|HIER|NAME DES|Wert|Kanal|lang="de")\b/)
      expect(build('Ein Wunsch', 'de')).not.toMatch(/lang="en"|\b(?:the|with|and|HERE|NAME OF)\b/)
    }
  })
})

const PRACTICE = read('frontend/src/addons/analysis/practice-double.html')

describe('the add-on assistant', () => {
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

  it.each([['de', 'Lernpfad: Verdoppeln', ['Proband', 'Gruppe', 'Wert A', 'Wert B', 'Mal 2']],
    ['en', 'Learning path: Doubling', ['Subject', 'Group', 'Value A', 'Value B', 'Times 2']]
  ])('the practice answer is a valid add-on, runs on the example table and has the name of the learning path (%s)', async (language, name, labels) => {
    const checked = checkAnalysisAddon(`Hier ist die Datei:\n\`\`\`html\n${addonIn(PRACTICE, language)}\n\`\`\`\nViel Erfolg!`)
    expect([checked.ok, checked.manifest.kind, checked.manifest.name]).toEqual([true, 'step', name])
    const table = sampleTable(language)
    const { settings, missing } = addonSettings(checked.manifest, { spalte: 'wert_a' }, table)
    expect(missing).toEqual([])
    const scripts = [...checked.code.matchAll(/<script(?![^>]*application\/json)[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]).join('\n')
    let handler = null
    new Function('eeg', scripts)({ analysis (fn) { handler = fn } })
    const result = readAddonResult(await handler(JSON.parse(JSON.stringify({ table, settings }))))
    expect(result.table.rows.map(row => row.mal_faktor)).toEqual([24, 36, 18, 48, 30, 42])
    expect(result.table.columns.map(column => column.label)).toEqual(labels)
  })
})

describe('the five prompts', () => {
  it('name the columns that are checked and fit the example', () => {
    expect(RECORDING_TEMPLATES.map(template => template.id)).toEqual(['heart', 'bands', 'response', 'quality', 'free'])
    for (const template of RECORDING_TEMPLATES) {
      for (const language of ['de', 'en']) {
        for (const isPython of [false, true]) {
          const text = buildRecordingTemplate('Mein Wunsch', { language, python: isPython, template: template.id })
          expect(text).toContain('Mein Wunsch')
          for (const column of template.columns) expect(text).toContain(`"${column.key}"`)
          expect(text).toContain(isPython ? 'def analyse(recording, settings)' : 'eeg.analysis(function (input)')
          expect(text).not.toMatch(/undefined|\[object/)
        }
      }
      if (template.check) expect(template.columns.map(column => column.key)).toContain(template.check.column)
    }
    expect(buildRecordingTemplate('x', { python: true, kind: 'step' })).toContain('def analyse(table, settings)')
    expect(buildRecordingTemplate('', { language: 'en', python: true, kind: 'source' })).toContain('def analyse(files, settings)')
  })
})
