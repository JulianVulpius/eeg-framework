import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { SRC, read } from './support'

function load (file, names) {
  const code = read(path.join(SRC, 'utils', file)).replace(/^export /gm, '')
  return new Function(`${code}\nreturn { ${names.join(', ')} }`)()
}

const near = (value, expected, digits = 6) => Math.abs(value - expected) < 10 ** -digits
const SLEEP_A = [0.7, -1.6, -0.2, -1.2, -0.1, 3.4, 3.7, 0.8, 0.0, 2.0]
const SLEEP_B = [1.9, 0.8, 1.1, 0.1, -0.1, 4.4, 5.5, 1.6, 4.6, 3.4]
const DEPRESSION_1 = [1.83, 0.50, 1.62, 2.48, 1.68, 1.88, 1.55, 3.06, 1.30]
const DEPRESSION_2 = [0.878, 0.647, 0.598, 2.05, 1.06, 1.29, 1.06, 3.14, 1.29]

describe('statistics of the analysis builder (safety net)', () => {
  const stats = load('analysisBuilder.js', ['ranksOf', 'welchTest', 'pairedTest', 'mannWhitney', 'wilcoxonTest', 'chiSquare', 'applyStep', 'newStep'])

  it('equal values share the middle rank', () => {
    expect(stats.ranksOf([1, 2, 2, 3, 4, 4])).toEqual([1, 2.5, 2.5, 4, 5.5, 5.5])
  })

  it('Welch and the paired t test give the numbers of SciPy and R', () => {
    const welch = stats.welchTest(SLEEP_A, SLEEP_B).test
    expect(near(welch.t, -1.8608135) && near(welch.df, 17.7764735) && near(welch.p, 0.0793941)).toBe(true)
    const paired = stats.pairedTest(SLEEP_A, SLEEP_B).test
    expect(near(paired.t, -4.0621277) && paired.df === 9 && near(paired.p, 0.0028329)).toBe(true)
  })

  it('the rank tests are exact without ties and with few values (R: V = 40, p = 0.03906)', () => {
    const u = stats.mannWhitney([1.1, 2.5, 3.3, 4.7, 5.2], [3.9, 6.1, 7.4, 8.8, 9.0, 10.3]).test
    expect([u.u, u.exact, near(u.p, 0.0173160)]).toEqual([2, true, true])
    const w = stats.wilcoxonTest(DEPRESSION_1, DEPRESSION_2).test
    expect([w.w, w.exact, w.p]).toEqual([40, true, 0.0390625])
  })

  it('chi squared corrects a 2 x 2 table after Yates (SciPy: chi2_contingency)', () => {
    const rows = []
    const add = (a, b, times) => { for (let i = 0; i < times; i++) rows.push([a, b]) }
    add('A', 'ja', 12); add('A', 'nein', 5); add('B', 'ja', 6); add('B', 'nein', 14)
    const test = stats.chiSquare(rows.map(row => row[0]), rows.map(row => row[1])).test
    expect(test.yates).toBe(true)
    expect(near(test.chi2, 4.5439392) && near(test.p, 0.0330355)).toBe(true)
  })

  it('"wide" averages several rows of one person and says so', () => {
    const table = {
      columns: [{ key: 'subject', label: 'Person', type: 'text' }, { key: 'eyes', label: 'Augen', type: 'text' }, { key: 'alpha', label: 'Alpha', type: 'number' }],
      rows: [{ subject: 'P1', eyes: 'auf', alpha: 2 }, { subject: 'P1', eyes: 'auf', alpha: 4 }, { subject: 'P1', eyes: 'zu', alpha: 6 }]
    }
    const result = stats.applyStep(table, { ...stats.newStep('reshape'), id: 'b', kind: 'wide', by: ['subject'], names: 'eyes', value: 'alpha' })
    expect(Object.values(result.table.rows[0]).slice(1)).toEqual([3, 6])
    expect(result.warnings.map(warning => warning.code)).toEqual(['reshape_several'])
  })
})

describe('questions, tours and the lab network (safety net)', () => {
  it('a scale is a slider from 12 points on - 1 to 5 and 0 to 10 stay buttons', () => {
    const { isSliderScale } = load('metadataValues.js', ['isSliderScale'])
    const scale = (min, max) => ({ expected_data_type: 'SCALE', min_value: min, max_value: max })
    expect([scale(1, 5), scale(0, 10), scale(1, 12), scale(0, 100)].map(isSliderScale)).toEqual([false, false, true, true])
  })

  it('the card of a tour stays inside the window, wherever its target is', () => {
    const { placePopover } = load('tours.js', ['placePopover'])
    const view = { width: 1400, height: 900 }
    const pop = { width: 380, height: 220 }
    const inside = (pos) => pos.top >= 8 && pos.top + pop.height <= view.height - 8 && pos.left >= 8 && pos.left + pop.width <= view.width - 8
    const below = { top: 1240, bottom: 1700, left: 280, right: 1360, width: 1080, height: 460 }
    const above = { top: -900, bottom: -500, left: 280, right: 1360, width: 1080, height: 400 }
    for (const box of [below, above]) {
      for (const wanted of ['right', 'top', 'bottom', 'left']) expect(inside(placePopover(box, pop, view, wanted)), wanted).toBe(true)
    }
  })

  it('only http addresses of the server become links and QR codes in the lab network', () => {
    const { labNetworkLinks } = load('support.js', ['labNetworkLinks'])
    const user = { lab_network: { on: true, addresses: ['http://192.168.1.20:8000', 'javascript:alert(1)', 'http://a b'] } }
    expect(labNetworkLinks(user)).toEqual(['http://192.168.1.20:8000'])
  })
})
