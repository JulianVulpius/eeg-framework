import { describe, expect, it } from 'vitest'
import { failureMessage, serverDetail } from '@/utils/apiErrors'

describe('message for a failed request', () => {
  const failed = (method, status) => ({ config: { method }, response: { status, data: {} } })

  it('says whether loading, saving or deleting failed', () => {
    expect(failureMessage(failed('get', 403)).key).toBe('errors.load_failed')
    expect(failureMessage(failed('GET', 409)).key).toBe('errors.load_failed')
    expect(failureMessage(failed('post', 409)).key).toBe('errors.save_failed')
    expect(failureMessage(failed('patch', 409)).key).toBe('errors.save_failed')
    expect(failureMessage(failed('delete', 409)).key).toBe('errors.delete_failed')
  })

  it('tells a server that is off from one that answers too late', () => {
    expect(failureMessage({ message: 'Network Error', config: { method: 'get' } }).key).toBe('errors.server_unreachable')
    expect(failureMessage({ code: 'ECONNABORTED', message: 'timeout of 5000ms exceeded' }).key).toBe('errors.timeout')
    expect(failureMessage({ message: 'timeout of 5000ms exceeded' }).key).toBe('errors.timeout')
    expect(failureMessage(undefined).key).toBe('errors.server_unreachable')
  })

  it('a closed backend window behind the development server is "not reachable", not a server error', () => {
    const proxy = (status, data) => ({ config: { method: 'get' }, response: { status, data } })
    for (const empty of ['', '  ', null, undefined]) {
      expect(failureMessage(proxy(500, empty)).key, JSON.stringify(empty)).toBe('errors.server_unreachable')
    }
    for (const status of [502, 503, 504]) {
      expect(failureMessage(proxy(status, '<html>Bad Gateway</html>')).key, String(status)).toBe('errors.server_unreachable')
    }
  })

  it('names server errors with their number and missing records', () => {
    expect(failureMessage(failed('post', 500))).toEqual({ key: 'errors.server_error', params: { status: 500 } })
    expect(failureMessage(failed('get', 501)).params.status).toBe(501)
    const page = { config: { method: 'get' }, response: { status: 500, data: '<!doctype html><h1>Server Error (500)</h1>' } }
    expect(failureMessage(page).key).toBe('errors.server_error')
    expect(failureMessage(failed('get', 404)).key).toBe('errors.not_found')
    expect(failureMessage(failed('post', 413)).key).toBe('errors.too_large')
  })

  it('uses a short message of the server, never an HTML error page', () => {
    expect(serverDetail({ response: { data: { detail: ' Nicht gefunden. ' } } })).toBe('Nicht gefunden.')
    expect(serverDetail({ response: { data: { message: 'Belegt' } } })).toBe('Belegt')
    expect(serverDetail({ response: { data: '<!DOCTYPE html><html>Server Error (500)</html>' } })).toBe('')
    expect(serverDetail({ response: { data: { detail: ['a'] } } })).toBe('')
    expect(serverDetail({ response: { data: { detail: 'x'.repeat(501) } } })).toBe('')
    expect(serverDetail({})).toBe('')
  })
})
