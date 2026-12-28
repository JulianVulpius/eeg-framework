import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import MetaDataFilterModal from '@/components/domain/forms/MetaDataFilterModal.vue'
import MetadataValueInput from '@/components/ui/MetadataValueInput.vue'
import NumberInput from '@/components/ui/NumberInput.vue'
import api from '@/services/api'
import { numberIn } from '@/utils/forms/numbers'
import { formatAnswer, validateValue } from '@/utils/forms/metadataValues'
import { fakeBrowser, fakeServer, fire, mountPage, pass, restore, t as german } from '../mountPage.js'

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
    expect(validateValue({ ...decimal, max_value: 7.5 }, 8, true, (_key, limits) => limits?.max)).toBe('7,5')
  })

  it('shows numbers in the language of the page', () => {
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

  it('of a setting marks what it cannot use and never hands it over', async () => {
    page = await mountPage(NumberInput, { id: 'zahl', min: 0, modelValue: 2.5, 'onUpdate:modelValue': value => { page.props.modelValue = value } })
    expect(field().props.value).toBe('2,5')
    field().setCustomValidity = vi.fn()
    for (const [text, value, problem] of [
      ['7,5 h', '', german('errors.invalid_number')], ['7,5', 7.5, ''], ['-1', -1, german('views.runner.limit_min', { min: 0 })], ['', '', '']
    ]) {
      await type(text)
      expect([page.props.modelValue, page.text], text).toEqual([value, ''])
      await fire(field(), 'change')
      await pass()
      expect([field().props.value, page.text], text).toEqual([text, problem])
      expect(field().setCustomValidity, text).toHaveBeenLastCalledWith(problem)
    }
  })

  it('reads the text again when the type of the question changes', async () => {
    page = await mountPage(NumberInput, { id: 'zahl', whole: true, 'onUpdate:modelValue': value => { page.props.modelValue = value } })
    await type('7,5')
    expect(page.props.modelValue).toBe('')
    page.props.whole = false
    await pass()
    expect([field().props.value, page.props.modelValue]).toEqual(['7,5', 7.5])
  })

  it('follows the language of the page and leaves alone what it cannot read', async () => {
    page = await mountPage(NumberInput, { id: 'zahl', modelValue: 7.5, 'onUpdate:modelValue': value => { page.props.modelValue = value } })
    await page.speak('en')
    expect(field().props.value).toBe('7.5')
    await type('7,5 h')
    await page.speak('de')
    expect(field().props.value).toBe('7,5 h')
  })

  it('waits until the field is left where every change starts a calculation', async () => {
    page = await mountPage(NumberInput, { id: 'zahl', lazy: true, 'onUpdate:modelValue': value => { page.props.modelValue = value } })
    await type('0,5')
    expect(page.props.modelValue).toBeUndefined()
    await fire(field(), 'change')
    expect(page.props.modelValue).toBe(0.5)
  })

  it('in the filter for additional data takes numbers and days as people type them', async () => {
    const day = { id: 3, name: 'Sehtest', expected_data_type: 'DATE' }
    fakeServer(api, ({ url }) => (url === 'metadata/groups/'
      ? [{ id: 1, name: 'Augen', full_definitions: [decimal, day] }] : { group_ids: [1], definition_ids: [decimal.id, day.id] }))
    const apply = vi.fn()
    page = await mountPage(MetaDataFilterModal, { contentTypeId: 7, onApply: ({ rules }) => apply(rules.map(rule => rule.value)) })
    page.props.isOpen = true
    await pass(10)
    const enter = async (question, text) => {
      Object.assign(page.parts('MetaDataFilterModal')[0].setupState.rules[0], { definition: question.id, value: '' })
      await pass()
      const value = page.node(node => node.props['aria-label'] === german('metadata_filter.value'))
      value.value = text
      await fire(value, 'input')
      await fire(value, 'change')
      await pass()
      await page.click(german('metadata_filter.apply'))
    }
    await enter(decimal, '7,5 dpt')
    expect(page.text).toContain(german('errors.invalid_number'))
    expect(apply).not.toHaveBeenCalled()
    await enter(decimal, '7,5')
    await enter(day, '1.3.2026')
    expect(apply.mock.calls).toEqual([[[7.5]], [['2026-03-01']]])
  })

  it('shows a stored answer and follows a change from outside', async () => {
    await open(decimal, 6.5)
    expect(field().props.value).toBe('6,5')
    page.props.modelValue = 8
    await pass()
    expect(field().props.value).toBe('8')
  })
})
