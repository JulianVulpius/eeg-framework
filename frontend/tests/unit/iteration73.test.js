import fs from 'node:fs'
import path from 'node:path'
import vm from 'node:vm'
import { describe, expect, it } from 'vitest'
import { RECORDING_TEMPLATES, buildRecordingTemplate, checkAgainstSample, recordingTemplate } from '@/addons/recordingTemplate'
import { ANALYSIS_ADDON_EXAMPLES } from '@/addons/analysis/index.js'
import { MAX_TABLES, chosenTable, readAddonPictures, readAddonResult } from '@/utils/addonResults'
import { addonScripts, addonSettings, checkAnalysisAddon, importedModules, needsPage } from '@/utils/analysisAddons'
import { TEMPLATES } from '@/utils/analysisExamples'
import { compactLevels, completeLevels, roleLevel } from '@/utils/permissions'
import { RECORDING_COLUMNS, ResultCollector, decodeRecording, storedTable } from '@/utils/recordingRun'
import { SAMPLE_SRATE, encodeRecording, fittingSettings, markerNames, sampleEntry, sampleRecording } from '@/utils/sampleRecording'

const bridge = fs.readFileSync(path.resolve('src', 'addons', 'worker', 'js-bridge.js'), 'utf8')
const example = (key) => checkAnalysisAddon(ANALYSIS_ADDON_EXAMPLES.find(entry => entry.key === key).code)
const python = (body, extra = '') => `<!DOCTYPE html><html><head><script type="application/json" id="eeg-analysis">{"name": "P", "kind": "recording"${extra}}</script></head>
<body><script type="text/python">\n${body}\n</script></body></html>`

function inWorker (code, input) {
  return new Promise((resolve) => {
    const listeners = {}
    const self = {
      postMessage: ({ action, payload }) => {
        if (action === 'ready') listeners.message({ data: { action: 'run', input } })
        else resolve({ action, payload })
      },
      addEventListener: (name, handler) => { listeners[name] = handler }
    }
    self.self = self
    const context = vm.createContext(Object.assign(self, { Float32Array, Float64Array, Math, JSON, Promise, String, Number, Array, Object, Date }))
    vm.runInContext(bridge, context)
    context.__load(addonScripts(code))
  })
}
const evaluate = async (key, language = 'de', values = {}) => {
  const checked = example(key)
  const { settings, missing } = addonSettings(checked.manifest, values, null)
  expect(missing).toEqual([])
  const answer = await inWorker(checked.code, { recording: decodeRecording(encodeRecording(sampleRecording(checked.manifest.signal, language))), settings, language })
  expect(answer.action, JSON.stringify(answer.payload).slice(0, 300)).toBe('result')
  return readAddonResult(answer.payload)
}

describe('add-ons for recordings', () => {
  it('the ready-made add-ons find what is hidden in the example recording', async () => {
    const response = await evaluate('recording_response')
    expect(checkAgainstSample(recordingTemplate('response'), response.table, 'de')).toMatchObject({ expected: 300, ok: true })
    expect(response.chart.datasets.map(entry => entry.label)).toEqual(['Ziel (n = 18)', 'Standard (n = 54)'])
    const quality = await evaluate('recording_quality')
    expect(checkAgainstSample(recordingTemplate('quality'), quality.table, 'de')).toMatchObject({ expected: 45, ok: true })
    expect(quality.table.rows.filter(row => row.rating !== 'gut').map(row => row.channel)).toEqual(['C4'])
    const heart = await evaluate('recording_heart')
    expect(checkAgainstSample(recordingTemplate('heart'), heart.table, 'de')).toMatchObject({ expected: 90, ok: true })
    expect(heart.table.rows.map(row => [row.section, row.beats])).toEqual([['Ruhe', 130], ['Aufgabe', 179]])
  })

  it('the English example recording has the same solution', async () => {
    const response = await evaluate('recording_response', 'en', { ziel: 'Target' })
    expect(checkAgainstSample(recordingTemplate('response'), response.table, 'en').ok).toBe(true)
  })

  it('the promised alpha power is really in the example recording', () => {
    const { channels, samples, values } = sampleRecording('eeg')
    const series = values.subarray(channels.indexOf('Oz') * samples, (channels.indexOf('Oz') + 1) * samples)
    const size = 2 * SAMPLE_SRATE
    let power = 0
    let windows = 0
    for (let from = 0; from + size <= samples; from += size, windows++) {
      for (let bin = 16; bin <= 26; bin++) {
        let re = 0
        let im = 0
        for (let i = 0; i < size; i++) {
          re += series[from + i] * Math.cos(2 * Math.PI * bin * i / size)
          im += series[from + i] * Math.sin(2 * Math.PI * bin * i / size)
        }
        power += 2 * (re * re + im * im) / (size * size)
      }
    }
    const { expected, tolerance } = recordingTemplate('bands').check
    expect(Math.abs(power / windows - expected)).toBeLessThan(tolerance)
  })

  it('a wrong result is noticed, a result with other columns is not judged', () => {
    const template = recordingTemplate('response')
    const table = (rows) => ({ columns: [{ key: 'marker' }, { key: 'channel' }, { key: 'latency_ms' }], rows })
    expect(checkAgainstSample(template, table([{ marker: 'Ziel', channel: 'Pz', latency_ms: 0.3 }]), 'de')).toMatchObject({ found: 0.3, ok: false })
    expect(checkAgainstSample(template, table([{ marker: 'Ziel', channel: 'Fz', latency_ms: 900 }, { marker: 'Ziel', channel: 'Pz', latency_ms: 304 }]), 'de').ok).toBe(true)
    expect(checkAgainstSample(template, { columns: [{ key: 'x' }], rows: [{ x: 1 }] }, 'de')).toBeNull()
    expect(checkAgainstSample(recordingTemplate('free'), table([]), 'de')).toBeNull()
  })

  it('a recording survives packing and unpacking', () => {
    const before = sampleRecording('pulse')
    const after = decodeRecording(encodeRecording(before))
    expect(after.channels).toEqual(['heart_rate', 'rr_interval'])
    expect([after.times[3], after.values[5]]).toEqual([before.times[3], before.values[5]])
    expect(after.markers).toEqual(before.markers)
    expect(markerNames(before.markers)).toEqual(['Ruhe', '1', 'Aufgabe', '2'])
  })
})

describe('markers of a recording in the settings', () => {
  it('a preset that does not occur is replaced in the example and left open in a study', () => {
    const { manifest } = example('recording_response')
    const offer = { markers: ['Target', '2', 'Standard', '1'], channels: ['Pz'] }
    expect(fittingSettings(manifest, {}, offer, true)).toEqual({ ziel: 'Target' })
    expect(fittingSettings(manifest, {}, { markers: ['Bild 1'], channels: ['Cz'] })).toEqual({ ziel: '', vergleich: '', kanal: '' })
    expect(fittingSettings(manifest, { ziel: 'eigener' }, offer, true)).toEqual({ ziel: 'eigener' })
    expect(fittingSettings(manifest, {}, { markers: [], channels: [] })).toEqual({})
  })
})

describe('Python add-ons', () => {
  it('are recognised, and the libraries they import are completed', () => {
    const checked = checkAnalysisAddon(python('import numpy as np, os\nfrom sklearn.svm import SVC\ndef analyse(recording, settings):\n    return {}'))
    expect(checked.manifest).toMatchObject({ language: 'python', libraries: ['numpy', 'scikit-learn'], kind: 'recording', signal: 'any' })
    expect(importedModules('import mne.io as io\nfrom scipy.signal import welch  # x\n  import json')).toEqual(['mne', 'scipy', 'json'])
  })

  it('say what is wrong', () => {
    expect(checkAnalysisAddon(python('def rechne(): pass')).error.code).toBe('no_python_function')
    expect(checkAnalysisAddon(python('def analyse(r, s): pass', ', "libraries": ["torch"]')).error).toMatchObject({ code: 'library_unknown', params: { name: 'torch' } })
    expect(checkAnalysisAddon(python('import torch\ndef analyse(r, s): pass')).notes).toEqual([{ code: 'import_unknown', params: { name: 'torch' } }])
  })
})

describe('what an add-on gives back', () => {
  it('several tables, one of them is used', () => {
    const read = readAddonResult({ rows: [{ a: 1 }], tables: { Kanäle: [{ b: 2 }, { b: 3 }] } })
    expect(read.tables.map(entry => [entry.name, entry.table.rows.length])).toEqual([['', 1], ['Kanäle', 2]])
    expect(chosenTable(read, 'Kanäle').rows).toHaveLength(2)
    expect(chosenTable(read, 'weg').rows).toEqual([{ a: 1 }])
    expect(readAddonResult({ tables: Array.from({ length: 20 }, () => ({ name: 'x', rows: [{ a: 1 }] })) }).tables).toHaveLength(MAX_TABLES)
    expect(readAddonResult({ rows: [{ a: 1 }] }).tables).toBeUndefined()
    expect(readAddonResult(null).error.code).toBe('addon_no_table')
  })

  it('pictures only as pictures', () => {
    const { pictures, dropped } = readAddonPictures([{ name: 'Kurve', svg: '<svg viewBox="0 0 1 1"></svg>' }, { src: 'data:image/png;base64,AAAA' }, { src: 'https://example.org/x.png' }, { src: 'data:text/html,<b>' }])
    expect(pictures.map(entry => entry.src.slice(0, 26))).toEqual(['data:image/svg+xml;base64,', 'data:image/png;base64,AAAA'])
    expect(atob(pictures[0].src.split(',')[1])).toContain('xmlns="http://www.w3.org/2000/svg"')
    expect(dropped).toBe(2)
  })

  it('the app adds whose recording it was; columns of the same name step aside', () => {
    const collector = new ResultCollector()
    const entry = { ...sampleEntry('eeg', 'de'), session_id: 5 }
    collector.add(entry, readAddonResult({ rows: [{ channel: 'Pz', file: 'eigene' }], pictures: [{ name: 'B', src: 'data:image/png;base64,AA' }] }))
    collector.add({ ...entry, subject: 'P-2' }, readAddonResult({ rows: [{ channel: 'Oz', file: 'x' }] }))
    const done = collector.finish(key => key)
    expect(done.tables[0].columns.map(column => column.key)).toEqual([...RECORDING_COLUMNS.map(([key]) => key), 'channel', 'file_addon'])
    expect(done.tables[0].rows.map(row => [row.subject, row.channel, row.file_addon])).toEqual([['Beispiel', 'Pz', 'eigene'], ['P-2', 'Oz', 'x']])
    expect(done.pictures).toEqual([{ label: 'Beispiel, Beispielaufnahme', name: 'B', src: 'data:image/png;base64,AA' }])
    const table = storedTable({ data: { tables: done.tables }, table: '' })
    expect(table.columns[0]).toMatchObject({ key: 'subject', labelKey: 'builder.columns.subject' })
    expect(storedTable({ data: null })).toBeNull()
  })

  it('an add-on that needs a page keeps its page, all others run in the background', () => {
    expect(needsPage('<script>document.title</script>')).toBe(true)
    expect(needsPage('<p>document</p><script type="application/json">{"a": "document"}</script><script>eeg.analysis(f)</script>')).toBe(false)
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

describe('the right for add-ons on recordings', () => {
  it('follows the analysis builder until somebody sets it apart', () => {
    expect(roleLevel({ analyses: 'edit' }, 'recording_addons')).toBe('edit')
    expect(roleLevel({ analyses: 'edit', recording_addons: 'none' }, 'recording_addons')).toBe('none')
    expect(compactLevels(completeLevels({ analyses: 'edit' }))).toEqual({ analyses: 'edit' })
    expect(compactLevels(completeLevels({ analyses: 'edit', recording_addons: 'none' }))).toEqual({ analyses: 'edit', recording_addons: 'none' })
  })
  it('a template starts with the example recording', () => {
    expect(TEMPLATES.find(template => template.id === 'recording').steps[0]).toMatchObject({ kind: 'recording', sample: true, example: 'recording_response' })
  })
})
