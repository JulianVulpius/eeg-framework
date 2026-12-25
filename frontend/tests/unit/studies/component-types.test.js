import { describe, expect, it } from 'vitest'
import { componentTypeKey, componentTypeName, STANDARD_TYPE_NAMES } from '@/utils/studies/componentTypes'
import { locale } from '../support.js'

const translator = (messages) => (key) => key.split('.').reduce((node, part) => node?.[part], messages) ?? key

describe('names of the component types', () => {
  const de = translator(locale('de')); const en = translator(locale('en'))

  it('shows a standard type in the language of the account', () => {
    const form = { id: 2, identifier: 'METADATA_FORM', name: 'Questionnaire' }
    expect(componentTypeName(form, de)).toBe('Fragebogen')
    expect(componentTypeName(form, en)).toBe('Questionnaire')
    expect(componentTypeName({ identifier: 'RECORDING_UPLOAD', name: 'Recording Upload' }, de)).toBe('Upload einer Aufnahme')
    expect(componentTypeName({ identifier: 'DEVICE_SETUP', name: ' Device Setup ' }, de)).toBe('Geräte-Setup')
  })

  it('keeps a name a lab chose itself', () => {
    expect(componentTypeName({ identifier: 'METADATA_FORM', name: 'Fragebogen (kurz)' }, de)).toBe('Fragebogen (kurz)')
    expect(componentTypeName({ identifier: 'METADATA_FORM', name: 'Questionnaire 2' }, de)).toBe('Questionnaire 2')
    expect(componentTypeName({ identifier: 'MY_TASK', name: 'Meine Aufgabe' }, de)).toBe('Meine Aufgabe')
    expect(componentTypeKey({ identifier: 'MY_TASK', name: 'Text' })).toBe('')
    expect(componentTypeName(null, de)).toBe('')
    expect(componentTypeName({ identifier: 'TEXT_BLOCK' }, de)).toBe('')
  })

  it('has a text in both languages for every standard type', () => {
    for (const identifier of Object.keys(STANDARD_TYPE_NAMES)) {
      for (const t of [de, en]) expect(t(`component_types.${identifier}`), identifier).not.toBe(`component_types.${identifier}`)
    }
    expect(Object.keys(locale('de').component_types).sort()).toEqual(Object.keys(STANDARD_TYPE_NAMES).sort())
  })
})
