import { describe, expect, it } from 'vitest'
import { createSSRApp, h } from 'vue'
import { createI18n } from 'vue-i18n'
import { renderToString } from 'vue/server-renderer'
import MetadataValueInput from '@/components/ui/MetadataValueInput.vue'
import de from '@/locales/de.json'
import {
  formatAnswer, formatDateValue, groupScaleBlocks, isExclusiveChoice, isSliderScale, parseMulti, SLIDER_FROM_POINTS,
  sliderStart, toApiValue, toDatetimeLocal, toFormValue, toggleMulti, validateValue
} from '@/utils/forms/metadataValues'
import { QUESTION_TYPES } from '@/utils/forms/questionTypes'

const t = (key, params) => (params ? `${key}:${JSON.stringify(params)}` : key)
const multi = { expected_data_type: 'MULTI_CHOICE', choices: ['Rot', 'Blau', 'Grün'], min_value: 1, max_value: 2 }

describe('question types multiple choice, date, date and time', () => {
  it('keeps ticked options in the order of the question', () => {
    expect(parseMulti('["Grün","Rot"]', multi)).toEqual(['Rot', 'Grün'])
    expect(toggleMulti(['Grün'], 'Rot', multi)).toEqual(['Rot', 'Grün'])
    expect(toggleMulti(['Rot', 'Grün'], 'Rot', multi)).toEqual(['Grün'])
    expect(toFormValue(multi)).toEqual([])
    expect(toFormValue(multi, '["Blau"]')).toEqual(['Blau'])
    expect(toApiValue(multi, ['Blau'])).toEqual(['Blau'])
  })

  it('checks how many options are ticked', () => {
    expect(validateValue(multi, [], true, t)).toBe('errors.required_field')
    expect(validateValue(multi, [], false, t)).toBe('')
    expect(validateValue(multi, ['Rot', 'Blau', 'Grün'], false, t)).toContain('limit_multi_max')
    expect(validateValue(multi, ['Rot'], false, t)).toBe('')
  })

  it('reads, checks and shows dates', () => {
    const date = { expected_data_type: 'DATE' }
    const moment = { expected_data_type: 'DATETIME' }
    expect(toFormValue(date, '2026-11-15')).toBe('2026-11-15')
    expect(toFormValue(moment, '2026-11-15T14:30:05')).toBe('2026-11-15T14:30')
    expect(toDatetimeLocal('2026-11-15 08:00')).toBe('2026-11-15T08:00')
    expect(validateValue(date, '15.11.2026', false, t)).toBe('views.runner.invalid_date')
    expect(validateValue(moment, '2026-11-15T14:30', true, t)).toBe('')
    expect(formatDateValue('2026-11-15T14:30', true, 'de')).toBe('15.11.2026, 14:30')
    expect(formatDateValue('2026-11-15', false, 'en')).toBe('2026-11-15')
    expect(formatAnswer('DATE', '2026-11-15', t)).toBe('15.11.2026')
    expect(formatAnswer('MULTI_CHOICE', '["Rot","Blau"]', t)).toBe('Rot, Blau')
    expect(formatAnswer('MULTI_CHOICE', '[]', t)).toBe('-')
  })
})

describe('options that stand alone', () => {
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

describe('a scale with many points is a slider', () => {
  const scale = (min, max, extra = {}) => ({ id: `${min}-${max}`, name: 'Frage', expected_data_type: 'SCALE', min_value: min, max_value: max, ...extra })

  it('up to 11 points buttons, from 12 a slider', () => {
    expect(SLIDER_FROM_POINTS).toBe(12)
    expect([scale(1, 5), scale(0, 10), scale(1, 12), scale(0, 100)].map(isSliderScale)).toEqual([false, false, true, true])
    expect(isSliderScale({ expected_data_type: 'INTEGER', min_value: 0, max_value: 100 })).toBe(false)
    expect(isSliderScale({ expected_data_type: 'SCALE' })).toBe(false)
    expect(sliderStart(scale(0, 100))).toBe(50)
  })

  it('a slider is never a row of a matrix; the answers are checked like every scale', () => {
    const blocks = groupScaleBlocks([scale(1, 10), scale(1, 10), scale(0, 100), scale(0, 100), scale(1, 10)])
    expect(blocks.map(block => block.kind)).toEqual(['matrix', 'single', 'single', 'single'])
    expect(blocks[0].defs.length).toBe(2)
    const t = (key) => key
    expect(validateValue(scale(0, 100), 100, true, t)).toBe('')
    expect(validateValue(scale(0, 100), 37, true, t)).toBe('')
    expect(validateValue(scale(0, 100), 101, true, t)).toBe('views.runner.limit_between')
    expect(validateValue(scale(0, 100), '', true, t)).toBeTruthy()
  })
})

const render = (component, props) => {
  const app = createSSRApp({ render: () => h(component, props) })
  app.use(createI18n({ legacy: false, locale: 'de', messages: { de } }))
  return renderToString(app)
}

describe('the field for an answer', () => {
  it.each(QUESTION_TYPES.map(type => type.id))('%s has one of its own, only JSON falls back to the text area', async (type) => {
    const html = await render(MetadataValueInput, { def: { id: 1, expected_data_type: type, choices: ['A', 'B'] }, modelValue: '' })
    expect((html.match(/<textarea/g) || []).length).toBe(type === 'JSON' ? 1 : 0)
  })
})

describe('answers nobody gave are not stored as answers', () => {
  const field = (definition, props = {}) => render(MetadataValueInput, { def: definition, modelValue: '', inputId: 'f', ...props })
  const checked = (html) => [...html.matchAll(/<input[^>]*type="radio"[^>]*>/g)].map(match => / checked/.test(match[0]))

  it('yes and no are two choices, and at first neither is chosen', async () => {
    const bool = { id: 1, expected_data_type: 'BOOLEAN' }
    expect(checked(await field(bool))).toEqual([false, false])
    expect(checked(await field(bool, { modelValue: true }))).toEqual([true, false])
    expect(checked(await field(bool, { modelValue: false }))).toEqual([false, true])
  })

  it('a ranking asks for a confirmation until it is answered', async () => {
    const ranking = { id: 2, expected_data_type: 'RANKING', choices: ['A', 'B', 'C'] }
    expect(await field(ranking)).toContain('data-testid="ranking-keep"')
    expect(await field(ranking, { modelValue: ['B', 'A', 'C'] })).not.toContain('data-testid="ranking-keep"')
  })
})
