import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { queryId } from '@/utils/routeQuery'

const SRC = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'src')
const REPORT_VIEWS = ['SingleSessionReportView.vue', 'CombinedReportView.vue']

describe('record numbers from the address (iteration 16)', () => {
  it('accepts record numbers', () => {
    expect(queryId('7')).toBe(7)
    expect(queryId(' 12 ')).toBe(12)
    expect(queryId(['8', '9'])).toBe(8)
    expect(queryId('123456789012345')).toBe(123456789012345)
  })

  it('refuses what a broken link puts there', () => {
    for (const value of [undefined, null, '', 'undefined', 'null', '0', '-1', '1.5', '1e3', 'abc', '12abc',
      '1234567890123456', [], [null]]) {
      expect(queryId(value), JSON.stringify(value)).toBeNull()
    }
  })

  it('the report pages check their address before they ask the server', () => {
    for (const name of REPORT_VIEWS) {
      const source = fs.readFileSync(path.join(SRC, 'views', 'session', name), 'utf8')
      expect(source, `${name} prüft route.query nicht`).toContain('queryId(route.query')
      expect(source, `${name} zeigt keinen Hinweis ohne Auswahl`).toMatch(/<ReportPage .*:missing="\w+ === null/)
    }
    expect(fs.readFileSync(path.join(SRC, 'components', 'domain', 'session', 'ReportPage.vue'), 'utf8')).toContain('<ReportUnavailable v-if="missing"')
  })
})
