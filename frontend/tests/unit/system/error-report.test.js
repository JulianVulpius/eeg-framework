import { describe, expect, it, vi } from 'vitest'
import { createReporter, describeError, isRequestError, MAX_REPORTS, shouldReport, watchErrors } from '@/utils/system/errorReport'

describe('unexpected errors are reported once', () => {
  it('come from the pages, from promises and from the window, and still stand in the console', () => {
    const logged = vi.spyOn(console, 'error').mockImplementation(() => {})
    const app = { config: {} }
    const listeners = {}
    const told = []
    watchErrors(app, { addEventListener: (name, run) => { listeners[name] = run } }, (...what) => told.push(what))
    app.config.errorHandler('a', null, 'render')
    listeners.unhandledrejection({ reason: 'b' })
    listeners.error({ message: 'c' })
    expect(told).toEqual([['a', 'vue', 'render'], ['b', 'promise'], ['c', 'window']])
    expect(logged).toHaveBeenCalledWith('a')
    logged.mockRestore()
  })

  it('describes whatever was thrown', () => {
    expect(describeError(new TypeError('x is undefined')).message).toBe('TypeError: x is undefined')
    expect(describeError(new Error('kaputt')).message).toBe('kaputt')
    expect(describeError('nur Text')).toEqual({ message: 'nur Text', stack: '' })
    expect(describeError({ code: 7 }).message).toBe('{"code":7}')
    expect(describeError(null)).toEqual({ message: '', stack: '' })
    expect(describeError(new Error('y'.repeat(900))).message.length).toBe(500)
    expect(describeError(new Error('mit Stapel')).stack).toContain('mit Stapel')
  })

  it('leaves failed requests to the API client', () => {
    expect(isRequestError({ isAxiosError: true })).toBe(true)
    expect(isRequestError({ name: 'CanceledError' })).toBe(true)
    expect(isRequestError(new Error('x'))).toBe(false)
    expect(isRequestError(null)).toBe(false)
  })

  it('skips repeats, empty messages, browser notices and everything after the limit', () => {
    const seen = new Set(['schon gemeldet'])
    expect(shouldReport('neu', seen)).toBe(true)
    expect(shouldReport('schon gemeldet', seen)).toBe(false)
    expect(shouldReport('', seen)).toBe(false)
    expect(shouldReport('ResizeObserver loop completed with undelivered notifications.', seen)).toBe(false)
    expect(shouldReport('Script error.', seen)).toBe(false)
    const full = new Set(Array.from({ length: MAX_REPORTS }, (_, number) => `Fehler ${number}`))
    expect(shouldReport('noch einer', full)).toBe(false)
  })

  it('sends each new error once and survives a failing send', () => {
    const sent = []
    const report = createReporter((payload) => { sent.push(payload); return Promise.reject(new Error('offline')) })
    expect(report(new Error('a'), 'vue', 'render', '/events')).toBe(true)
    expect(report(new Error('a'), 'vue', 'render', '/events')).toBe(false)
    expect(report({ isAxiosError: true, message: 'Network Error' }, 'promise')).toBe(false)
    expect(sent.length).toBe(1)
    expect(sent[0]).toMatchObject({ message: 'a', source: 'vue', info: 'render', path: '/events' })
    const throwing = createReporter(() => { throw new Error('send kaputt') })
    expect(throwing(new Error('b'), 'window')).toBe(true)
    for (let number = 0; number < MAX_REPORTS + 3; number++) report(new Error(`Fehler ${number}`), 'vue')
    expect(sent.length).toBe(MAX_REPORTS)
  })
})
