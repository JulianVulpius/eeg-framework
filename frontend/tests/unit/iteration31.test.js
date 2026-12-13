import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { backupState } from '@/utils/backupReminder'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const locale = (name) => JSON.parse(fs.readFileSync(path.resolve(HERE, '..', '..', 'src', 'locales', `${name}.json`), 'utf8'))
const DAY = 24 * 60 * 60 * 1000

describe('backup reminder with the days of the server (iteration 31)', () => {
  it('a lab that backs up every 14 days is reminded after 28 days', () => {
    const now = Date.parse('2026-11-20T10:00:00Z')
    const list = [{ created_at: new Date(now - 20 * DAY).toISOString() }]
    expect(backupState(list, now, 28).state).toBe('ok')
    expect(backupState(list, now, 7).state).toBe('old')
  })
})

describe('texts of iteration 31', () => {
  it('copying a form has texts in both languages', () => {
    for (const name of ['de', 'en']) {
      const doc = locale(name)
      expect(doc.form_file.duplicate, name).toBeTruthy()
      expect(doc.form_file.duplicated, name).toBeTruthy()
    }
  })
})
