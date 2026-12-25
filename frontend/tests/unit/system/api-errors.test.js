import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import api, { apiErrorMessage, reportApiError } from '@/services/api'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { fakeServer, refused, t } from '../mountPage.js'

const { isWarningOpen, warningMessage, closeWarning } = useGlobalModal()
const answerWith = (status, data) => fakeServer(api, () => { throw refused(status, data) })
const file = (data) => new Blob([typeof data === 'string' ? data : JSON.stringify(data)], { type: 'application/json' })
const failure = (request) => request.then(() => null, error => error)
const shown = (error) => {
  reportApiError(error)
  return isWarningOpen.value ? warningMessage.value : null
}

beforeEach(() => {
  closeWarning()
  vi.spyOn(console, 'error').mockImplementation(() => {})
})
afterEach(() => vi.restoreAllMocks())

describe('the reason why a file could not be fetched', () => {
  it('is read out of the answer although a file was expected', async () => {
    answerWith(400, file({ error_code: 'TOO_SHORT', detail: 'Die Aufnahme ist zu kurz.' }))
    const error = await failure(api.get('recordings/1/bands/', { responseType: 'blob' }))
    expect(error.response.data).toEqual({ error_code: 'TOO_SHORT', detail: 'Die Aufnahme ist zu kurz.' })
    expect(shown(error)).toBe('Die Aufnahme ist zu kurz.')
  })

  it('is shown at once for errors of the server, and a missing right is told as such', async () => {
    answerWith(503, file({ detail: 'Die Datei wird gerade geschrieben.' }))
    await failure(api.get('sessions/export/', { responseType: 'blob' }))
    expect(warningMessage.value).toBe('Die Datei wird gerade geschrieben.')
    answerWith(403, file({ error_code: 'PERMISSION_DENIED', detail: 'no' }))
    await failure(api.get('sessions/export/', { responseType: 'blob' }))
    expect(warningMessage.value).toBe(t('auth.no_permission'))
  })

  it('stays readable when it is plain text', async () => {
    answerWith(400, file('Kein gültiger Zeitraum'))
    expect(shown(await failure(api.get('x/', { responseType: 'blob' })))).toBe('Kein gültiger Zeitraum')
  })
})

describe('the reason why something was not saved', () => {
  const message = async (data) => shown(await failure((answerWith(400, data), api.post('y/', { data }))))

  it('is found in nested answers too, without the code for programs', async () => {
    expect(await message({ error_code: 'INVALID', components: [{}, { parameters: { height: ['Höchstens 1600.'] } }], name: ['Fehlt.'] }))
      .toBe('Höchstens 1600. Fehlt.')
    expect(await message({ detail: { rows: { 3: ['Zeile 3 passt nicht.'] } } })).toBe('Zeile 3 passt nicht.')
    expect(await message({ error: 'Schon vergeben.' })).toBe('Schon vergeben.')
  })

  it('falls back to a general sentence, never to an empty dialog', async () => {
    expect(await message({ error_code: 'INVALID' })).toBe(t('errors.save_failed'))
    expect(await message({ name: [null], rows: [{}] })).toBe(t('errors.save_failed'))
    expect(apiErrorMessage(new Error('Network Error'))).toBe('Network Error')
  })
})
