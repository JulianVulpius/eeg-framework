import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { isExclusiveChoice, toggleMulti } from '@/utils/metadataValues'
import { REMIND_DAYS, backupState } from '@/utils/backupReminder'
import { DEFAULT_PREFERENCES, PREFERENCE_CHOICES, PREFERENCE_VALUE_LABELS, differsFromDefaults, standardWith, withDefaults } from '@/utils/preferences'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const SRC = path.resolve(HERE, '..', '..', 'src')
const locale = (name) => JSON.parse(fs.readFileSync(path.join(SRC, 'locales', `${name}.json`), 'utf8'))
const lookup = (doc, key) => key.split('.').reduce((node, part) => (node == null ? undefined : node[part]), doc)
const DAY = 24 * 60 * 60 * 1000

describe('options that stand alone (iteration 30)', () => {
  const def = { expected_data_type: 'MULTI_CHOICE', choices: ['Kaffee', 'Tee', 'Mate', 'Nichts davon', 'Keine Angabe'],
    exclusive_choices: ['Nichts davon', 'Keine Angabe'] }

  it('one of them clears the others, and another option clears it', () => {
    expect(toggleMulti(['Kaffee', 'Mate'], 'Nichts davon', def)).toEqual(['Nichts davon'])
    expect(toggleMulti(['Nichts davon'], 'Keine Angabe', def)).toEqual(['Keine Angabe'])
    expect(toggleMulti(['Keine Angabe'], 'Tee', def)).toEqual(['Tee'])
    expect(toggleMulti(['Tee'], 'Kaffee', def)).toEqual(['Kaffee', 'Tee'])
  })

  it('questions without such options work as before', () => {
    const plain = { expected_data_type: 'MULTI_CHOICE', choices: ['a', 'b', 'c'] }
    expect(toggleMulti(['a'], 'c', plain)).toEqual(['a', 'c'])
    expect(toggleMulti(['a', 'c'], 'a', plain)).toEqual(['c'])
    expect(isExclusiveChoice(plain, 'a')).toBe(false)
    expect(isExclusiveChoice(def, 'Keine Angabe')).toBe(true)
  })
})

describe('backup reminder (iteration 30)', () => {
  const now = Date.parse('2026-11-20T10:00:00Z')

  it('no backup at all, an old one and a fresh one', () => {
    expect(backupState([], now).state).toBe('none')
    expect(backupState(undefined, now).state).toBe('none')
    const old = backupState([{ created_at: new Date(now - 9 * DAY).toISOString() }], now)
    expect(old).toMatchObject({ state: 'old', days: 9 })
    expect(backupState([{ created_at: new Date(now - DAY).toISOString() }], now).state).toBe('ok')
  })

  it('the newest backup of any kind counts, broken dates are ignored', () => {
    const list = [{ created_at: new Date(now - 30 * DAY).toISOString() }, { created_at: 'kaputt' },
      { created_at: new Date(now - 2 * DAY).toISOString() }]
    expect(backupState(list, now)).toMatchObject({ state: 'ok', days: 2 })
    expect(backupState([{ created_at: new Date(now - REMIND_DAYS * DAY).toISOString() }], now).state).toBe('old')
  })
})

describe('lab standard of the look (iteration 30)', () => {
  it('only differences from the built-in defaults are kept', () => {
    expect(standardWith({}, 'toast_position', 'bottom-center')).toEqual({ toast_position: 'bottom-center' })
    expect(standardWith({ toast_position: 'bottom-center' }, 'toast_position', 'top-right')).toEqual({})
    expect(differsFromDefaults({})).toBe(false)
    expect(differsFromDefaults({ density: 'compact' })).toBe(true)
    expect(withDefaults({ density: 'compact' }).toast_position).toBe(DEFAULT_PREFERENCES.toast_position)
  })

  it('every value of every setting has a name in both languages', () => {
    for (const name of ['de', 'en']) {
      const doc = locale(name)
      for (const [key, values] of Object.entries(PREFERENCE_CHOICES)) {
        expect(lookup(doc, `prefs.${key}`), `${name}: prefs.${key}`).toBeTruthy()
        for (const value of values) {
          expect(lookup(doc, `prefs.${PREFERENCE_VALUE_LABELS[key]}.${value}`), `${name}: ${key}=${value}`).toBeTruthy()
        }
      }
    }
  })
})

describe('texts of iteration 30', () => {
  it('every new text exists in both languages', () => {
    const keys = ['views.metadata.exclusive', 'views.metadata.exclusive_hint', 'prefs.lab_hint', 'settings.display_title',
      'settings.display_hint', 'auth.show_password', 'auth.hide_password', 'backup_reminder.title', 'backup_reminder.none',
      'backup_reminder.old', 'form_file.import', 'form_file.export', 'form_file.preview_title', 'form_file.action_new',
      'form_file.action_reuse', 'form_file.action_renamed', 'form_file.done', 'form_file.failed']
    for (const name of ['de', 'en']) {
      const doc = locale(name)
      for (const key of keys) expect(lookup(doc, key), `${name}: ${key}`).toBeTruthy()
    }
  })
})
