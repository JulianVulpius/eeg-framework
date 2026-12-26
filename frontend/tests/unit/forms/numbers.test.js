import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import MetadataValueInput from '@/components/ui/MetadataValueInput.vue'
import { numberIn, shownNumber } from '@/utils/forms/numbers'
import { formatAnswer, validateValue } from '@/utils/forms/metadataValues'
import { fakeBrowser, fire, mountPage, pass, restore } from '../mountPage.js'

const t = (key) => key
const whole = { id: 1, name: 'Alter', expected_data_type: 'INTEGER' }
const decimal = { id: 2, name: 'Schlaf', expected_data_type: 'FLOAT' }

describe('numbers as people type them', () => {
  it('reads comma and point as decimal sign', () => {
    expect(['7,5', '7.5', ' 7,5 ', '7', '7,', ',5', '-1,25', '+3'].map(text => numberIn(text, 'FLOAT')))
      .toEqual([7.5, 7.5, 7.5, 7, 7, 0.5, -1.25, 3])
  })

  it('never guesses what a number with separators means', () => {
    for (const text of ['1.000', '1,000', '7,5', '1 000', '7 Jahre', '', '1e3', '0x10']) expect(numberIn(text, 'INTEGER'), text).toBeNaN()
    for (const text of ['1.000,5', '1,000.5', '7,5 h', '1e3', '.', ',']) expect(numberIn(text, 'FLOAT'), text).toBeNaN()
    expect(numberIn('0012', 'INTEGER')).toBe(12)
  })

  it('says what is wrong instead of storing something else', () => {
    expect(validateValue(whole, '1.000', true, t)).toBe('errors.invalid_whole_number')
    expect(validateValue(whole, 7.5, true, t)).toBe('errors.invalid_whole_number')
    expect(validateValue(decimal, '7,5 h', true, t)).toBe('errors.invalid_number')
    expect([validateValue(whole, 0, true, t), validateValue(whole, '12', true, t), validateValue(decimal, 7.5, true, t)]).toEqual(['', '', ''])
    expect(validateValue(whole, '', true, t)).toBe('errors.required_field')
  })

  it('shows numbers in the language of the page', () => {
    expect([shownNumber(7.5, 'de'), shownNumber(7.5, 'en'), shownNumber('', 'de'), shownNumber(0, 'de'), shownNumber('7,5 h', 'de')])
      .toEqual(['7,5', '7.5', '', '0', '7,5 h'])
    expect(['de', 'en'].map(language => formatAnswer('FLOAT', '7.5', t, null, language))).toEqual(['7,5', '7.5'])
    expect(['0.0', '12.0', '1e-07'].map(stored => formatAnswer('FLOAT', stored, t))).toEqual(['0', '12', '1e-07'])
  })
})

describe('the field for a number', () => {
  let page
  beforeEach(() => {
    vi.useFakeTimers()
    fakeBrowser()
  })
  afterEach(async () => {
    await page.leave()
    restore()
  })
  const open = async (def, modelValue = '') => {
    page = await mountPage(MetadataValueInput, { def, modelValue, inputId: 'zahl', 'onUpdate:modelValue': value => { page.props.modelValue = value } })
  }
  const field = () => page.node(node => node.props.id === 'zahl')
  const type = async (text) => {
    await fire(field(), 'input', { target: { value: text } })
    await pass()
  }

  it('lets a comma stand while somebody is typing', async () => {
    await open(decimal)
    for (const [text, value] of [['7', 7], ['7,', 7], ['7,5', 7.5], ['7,50', 7.5]]) {
      await type(text)
      expect([field().props.value, page.props.modelValue]).toEqual([text, value])
    }
    await fire(field(), 'change')
    await pass()
    expect(field().props.value).toBe('7,5')
  })

  it('offers a keyboard with a minus where an answer may be negative', async () => {
    await open({ ...whole, min_value: -3 })
    expect(field().props.inputmode).toBe('text')
    page.props.def = whole
    await pass()
    expect(field().props.inputmode).toBe('numeric')
  })

  it('keeps the text it does not understand, so that it can be corrected', async () => {
    await open(whole)
    await type('1.000')
    await fire(field(), 'change')
    await pass()
    expect([field().props.value, page.props.modelValue]).toEqual(['1.000', '1.000'])
    await type('')
    expect(page.props.modelValue).toBe('')
  })

  it('shows a stored answer and follows a change from outside', async () => {
    await open(decimal, 6.5)
    expect(field().props.value).toBe('6,5')
    page.props.modelValue = 8
    await pass()
    expect(field().props.value).toBe('8')
  })
})
