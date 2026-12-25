import { describe, expect, it } from 'vitest'
import { csvCell, csvText, tableToCsv } from '@/utils/files/csv'
import { formatBytes } from '@/utils/files/files'

describe('files for Excel with German settings', () => {
  it('have a byte order mark, semicolons, decimal commas and Windows line ends', () => {
    const table = {
      columns: [{ key: 'id', label: 'Kennung' }, { key: 'ms', label: 'Zeit (ms)' }, { key: 'note', label: 'Notiz; frei' }],
      rows: [{ id: 'P01', ms: 312.5, note: 'müde\nabgelenkt' }, { id: 'P02', ms: null, note: '1.5' }, { id: '007', ms: -0.25 }]
    }
    expect(tableToCsv(table)).toBe('\uFEFFKennung;Zeit (ms);"Notiz; frei"\r\nP01;312,5;"müde\nabgelenkt"\r\nP02;;1.5\r\n007;-0,25;\r\n')
  })

  it('show numbers without the dust of the computer, and nothing for no number', () => {
    expect([0.1 + 0.2, 1234567.891, 1e21, 0, NaN, Infinity].map(csvCell)).toEqual(['0,3', '1234567,891', '1e+21', '0', '', ''])
  })

  it('never let an answer run as a formula, and leave numbers and single signs alone', () => {
    const formulas = ['=HYPERLINK("http://x")', '+49 170 1', '-nein', '@SUM(A1)', '\t=1', "'=1", "''+x"]
    for (const text of formulas) expect(csvCell(text).replace(/^"/, ''), text).toMatch(/^'/)
    expect(csvCell("'=1")).toBe("''=1")
    for (const text of ['-3,5', '+7', '-.5', '1e-3', '-', '=', "it's", "'zitat'"]) expect(csvCell(text)).toBe(text)
  })

  it('keep truth values and empty rows', () => {
    expect(csvText([[true, false], []])).toBe('\uFEFFtrue;false\r\n\r\n')
  })
})

const MB = 1024 ** 2

describe('sizes of files', () => {
  it('are shown like in the messages of the backend', () => {
    expect([null, '', -1, 0, 512, 1536, 250 * MB, 819.5 * MB, 11.5 * 1024 * MB].map(formatBytes))
      .toEqual(['-', '-', '-', '0 B', '512 B', '2 KB', '250.0 MB', '819.5 MB', '11.50 GB'])
  })
})
