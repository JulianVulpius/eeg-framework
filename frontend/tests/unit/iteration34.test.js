import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { LEARNING_PATH, TOURS, stepKeys } from '@/utils/tours'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const read = (...parts) => fs.readFileSync(path.resolve(HERE, '..', '..', ...parts), 'utf8')
const locale = (name) => JSON.parse(read('src', 'locales', `${name}.json`))
const lookup = (data, key) => key.split('.').reduce((node, part) => (node == null ? undefined : node[part]), data)
const HANDS_ON = ['build_report', 'build_export', 'build_stimulus', 'build_playlist', 'build_markers', 'build_presentation',
  'build_take_home']
const tour = (id) => TOURS.find(item => item.id === id)

describe('the learning path after the first session (iteration 34, shortened when the help was tidied up)', () => {
  it('has the hands-on tours after the first session, in the order of the work', () => {
    expect(LEARNING_PATH.slice(LEARNING_PATH.indexOf('build_session'))).toEqual(['build_session', 'build_report', 'analysis',
      'build_export', 'build_stimulus', 'build_playlist', 'build_markers', 'build_presentation', 'build_take_home',
      'build_analysis'])
    for (const id of ['build_location', 'build_category', 'build_registry', 'build_join', 'build_alpha', 'build_stimuli']) {
      expect(tour(id), id).toBeUndefined()
    }
  })

  it('every new tour really waits for the user at least once - it is "Mitmachen", not only showing', () => {
    for (const id of HANDS_ON) expect(tour(id).steps.some(step => step.waitFor), id).toBe(true)
  })

  it('the titles carry no number (the list counts) and every step has its text, in German and English', () => {
    const missing = []
    for (const lang of ['de', 'en']) {
      const data = locale(lang)
      HANDS_ON.forEach((id) => {
        const title = lookup(data, `tour.${id}.title`) || ''
        if (!title || /^\d+ · /.test(title)) missing.push(`${lang}: title of ${id}`)
        if (!lookup(data, `tour.${id}.desc`)) missing.push(`${lang}: tour.${id}.desc`)
        for (const step of tour(id).steps) {
          const keys = stepKeys(id, step)
          for (const key of [keys.title, keys.body]) if (!lookup(data, key)) missing.push(`${lang}: ${key}`)
        }
      })
    }
    expect(missing).toEqual([])
  })

  it('"Lernpfad aufräumen" has a word for every kind the server counts', () => {
    const kinds = ['sessions', 'runs', 'additional', 'studies', 'appointments', 'pages', 'components', 'registry', 'forms',
      'questions', 'subjects', 'playlists', 'stimuli', 'form_categories', 'locations', 'roles']
    const server = read('..', 'backend', 'eeg_api', 'services', 'learning.py')
    for (const kind of kinds) expect(server.includes(`'${kind}'`), kind).toBe(true)
    for (const lang of ['de', 'en']) {
      const words = locale(lang).tour.learning_kinds
      expect(kinds.filter(kind => !words[kind]), lang).toEqual([])
    }
  })

  it('the page of the guides opens the glossary beside the page, the export says where the file went', () => {
    expect(read('src', 'views', 'GuidesView.vue')).toMatch(/openHelp\('glossar'\)/)
    expect(read('src', 'views', 'session', 'SessionExportView.vue')).toMatch(/data-testid="export-done"/)
    for (const lang of ['de', 'en']) {
      expect(lookup(locale(lang), 'help.glossary'), lang).toBeTruthy()
      expect(lookup(locale(lang), 'views.export.saved_as'), lang).toMatch(/\{name\}/)
    }
  })
})
