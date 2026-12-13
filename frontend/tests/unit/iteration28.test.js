import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { canDelete, confirmMatches, downloadUrl, lastRestoreState, problemText, spaceLow } from '@/utils/backups'
import { nextTabKey, panelIdFor, tabIdFor } from '@/utils/tabs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const SRC = path.resolve(HERE, '..', '..', 'src')
const BACKEND = path.resolve(HERE, '..', '..', '..', 'backend', 'eeg_api')
const locale = (name) => JSON.parse(fs.readFileSync(path.join(SRC, 'locales', `${name}.json`), 'utf8'))
const MB = 1024 ** 2

describe('backups on the page (iteration 28)', () => {
  const manual = { name: 'eeg_framework_2026-11-18_1200_von_hand.zip', kind: 'manual', size: 40 * MB }
  const automatic = { name: 'eeg_framework_2026-11-18_0300.zip', kind: 'automatic', size: 40 * MB }

  it('only backups made by hand can be deleted - and not the one waiting to be restored', () => {
    expect(canDelete(manual, null)).toBe(true)
    expect(canDelete(automatic, null)).toBe(false)
    expect(canDelete(manual, { name: manual.name })).toBe(false)
    expect(canDelete(manual, { name: automatic.name })).toBe(true)
    expect(canDelete(undefined, null)).toBe(false)
  })

  it('a restore is confirmed by typing the exact name (spaces around it do not matter)', () => {
    expect(confirmMatches(manual.name, manual)).toBe(true)
    expect(confirmMatches(`  ${manual.name} `, manual)).toBe(true)
    expect(confirmMatches(manual.name.toUpperCase(), manual)).toBe(false)
    expect(confirmMatches('', manual)).toBe(false)
    expect(confirmMatches(undefined, manual)).toBe(false)
    expect(confirmMatches(manual.name, null)).toBe(false)
  })

  it('the download is a link below the API, with the name encoded', () => {
    expect(downloadUrl('a b.zip')).toBe('/api/admin/backups/a%20b.zip/download/')
    expect(downloadUrl('x.zip', '/api')).toBe('/api/admin/backups/x.zip/download/')
    expect(downloadUrl('../x.zip')).toBe('/api/admin/backups/..%2Fx.zip/download/')
  })

  it('an error of the server is shown in the language of the page when its code is known', () => {
    const t = (key, params) => `${key}:${JSON.stringify(params)}`
    expect(problemText({ code: 'no_space', params: { needed: '80 MB' }, detail: 'Not enough space.' }, t))
      .toBe('backups.problem.no_space:{"needed":"80 MB"}')
    expect(problemText({ code: 'new_thing', detail: 'Something new.' }, t, () => false)).toBe('Something new.')
    expect(problemText({ detail: 'No code.' }, t)).toBe('No code.')
    expect(problemText(undefined, t)).toBe('')
  })

  it('every code the server can answer with has a text in German and in English', () => {
    const sources = ['services/backups.py', 'views/backups.py']
      .map(file => path.join(BACKEND, ...file.split('/')))
      .filter(file => fs.existsSync(file))
      .map(file => fs.readFileSync(file, 'utf8'))
      .join('\n')
    const codes = [...new Set([...sources.matchAll(/BackupError\(\s*'([a-z_]+)'/g)].map(match => match[1]))]
    expect(codes.length).toBeGreaterThanOrEqual(7)
    for (const name of ['de', 'en']) {
      const texts = locale(name).backups.problem
      expect(codes.filter(code => !texts[code]), `${name}.json: backups.problem.*`).toEqual([])
    }
  })

  it('the drive counts as getting full below two backups of the newest size plus 500 MB', () => {
    const overview = (free) => ({ free_space: free, backups: [{ size: 100 * MB }, { size: 10 * MB }] })
    expect(spaceLow(overview(699 * MB))).toBe(true)
    expect(spaceLow(overview(700 * MB))).toBe(false)
    expect(spaceLow({ free_space: 1, backups: [] })).toBe(false)
    expect(spaceLow({ free_space: null, backups: [{ size: 1 }] })).toBe(false)
  })

  it('the last restore is reported as done or failed - or not at all', () => {
    expect(lastRestoreState({ last_restore: { ok: true } })).toBe('ok')
    expect(lastRestoreState({ last_restore: { ok: false, error: 'x' } })).toBe('failed')
    expect(lastRestoreState({ last_restore: null })).toBe('')
    expect(lastRestoreState(undefined)).toBe('')
  })
})

describe('tabs: the keyboard of the WAI-ARIA pattern (iteration 28)', () => {
  const keys = ['general', 'groups', 'roles']

  it('the arrow keys go round, Home and End jump to the ends', () => {
    expect(nextTabKey(keys, 'general', 'ArrowRight')).toBe('groups')
    expect(nextTabKey(keys, 'roles', 'ArrowRight')).toBe('general')
    expect(nextTabKey(keys, 'general', 'ArrowLeft')).toBe('roles')
    expect(nextTabKey(keys, 'groups', 'Home')).toBe('general')
    expect(nextTabKey(keys, 'groups', 'End')).toBe('roles')
  })

  it('other keys are left to the browser, an unknown tab starts at the first', () => {
    expect(nextTabKey(keys, 'groups', 'Enter')).toBe(null)
    expect(nextTabKey(keys, 'groups', 'Tab')).toBe(null)
    expect(nextTabKey([], 'groups', 'ArrowRight')).toBe(null)
    expect(nextTabKey(undefined, 'groups', 'ArrowRight')).toBe(null)
    expect(nextTabKey(keys, 'gone', 'ArrowRight')).toBe('groups')
  })

  it('tab and panel ids are stable and safe as HTML ids', () => {
    expect(tabIdFor('study', 'groups')).toBe('study-tab-groups')
    expect(tabIdFor('device', 'meta data')).toBe('device-tab-meta_data')
    expect(tabIdFor('device', 7)).toBe('device-tab-7')
    expect(panelIdFor('study')).toBe('study-panel')
  })

  it('the pages with tabs use the component, not buttons of their own', () => {
    for (const file of ['views/events/EventDetailView.vue', 'components/domain/DeviceMetadataManagerModal.vue']) {
      const source = fs.readFileSync(path.join(SRC, ...file.split('/')), 'utf8')
      expect(source, file).toContain('<BaseTabs')
      expect(source, file).toMatch(/:?role="[^"]*tabpanel/)
      expect(source, file).not.toMatch(/<button[^>]*class="tab-btn/)
    }
  })
})
