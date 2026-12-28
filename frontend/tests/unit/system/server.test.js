import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useAuth } from '@/composables/useAuth'
import api from '@/services/api'
import { formOf, needsPreparation, payloadOf, problemText, versionsDiffer } from '@/utils/system/serverLink'
import { markerTestText, pulseCheck } from '@/utils/signals/recordingPlan'
import ServerView from '@/views/admin/ServerView.vue'
import de from '@/locales/de.json'
import { fakeBrowser, fakeServer, mountPage, pass, restore, textOf } from '../mountPage.js'

const lookup = (key) => key.split('.').reduce((value, part) => value?.[part], de)
const t = (key, params = {}) => String(lookup(key) ?? key).replace(/\{(\w+)\}/g, (_all, name) => params[name] ?? `{${name}}`)
const te = (key) => typeof lookup(key) === 'string'

describe('server and computers', () => {
  it('never puts a stored password into the form', () => {
    const form = formOf({ host: 'EEG-SERVER', port: 5433, has_password: true, media_root: '\\\\EEG-SERVER\\eeg', sslmode: 'require' })
    expect(form).toEqual({ host: 'EEG-SERVER', port: 5433, name: 'eeg', user: 'eeg', password: '', sslmode: 'require', media_root: '\\\\EEG-SERVER\\eeg' })
    expect(formOf(null).sslmode).toBe('prefer')
    expect(payloadOf({ ...form, host: ' EEG-SERVER ' }).host).toBe('EEG-SERVER')
  })

  it('explains a problem in words and falls back to the text of the server', () => {
    expect(problemText({ code: 'host', params: { host: '10.0.0.5', port: 5432 } }, t, te)).toContain('10.0.0.5 antwortet nicht (Port 5432)')
    expect(problemText({ code: 'copy', error: 'eeg_api.Event: value' }, t, te)).toBe('eeg_api.Event: value')
    expect(problemText(null, t, te)).toBe('')
    expect(needsPreparation('database')).toBe(true)
    expect(needsPreparation('host')).toBe(false)
  })

  it('notices different versions in the lab', () => {
    expect(versionsDiffer([{ version: '1.1.0' }, { version: '1.1.0' }])).toBe(false)
    expect(versionsDiffer([{ version: '1.1.0' }, { version: '1.2.0' }])).toBe(true)
    expect(versionsDiffer(undefined)).toBe(false)
  })
})

describe('the page of the server', () => {
  let page
  beforeEach(() => {
    vi.useFakeTimers()
    fakeBrowser()
    useAuth().user.value = { id: 1, is_admin: true, levels: {} }
  })
  afterEach(async () => {
    await page.leave()
    restore()
  })

  it.each([
    [{ studies: 1, subjects: 1, sessions: 1 }, '1 Studie, 1 Proband, 1 Sitzung'],
    [{ studies: 0, subjects: 2, sessions: 30 }, '0 Studien, 2 Probanden, 30 Sitzungen']
  ])('counts one thing and many things with the right word', async (content, text) => {
    fakeServer(api, () => ({ mode: 'local', connection: {}, content, this_computer: true, driver: true }))
    page = await mountPage(ServerView)
    await pass(10)
    expect(textOf(page.node('server-state'))).toContain(text)
  })
})

describe('what is recorded with a presentation', () => {
  const place = { code: '5', target: '127.0.0.1:1000', time: '10:00:00' }

  it('says where a test marker went and never claims it arrived', () => {
    expect(markerTestText({ sent: true, acked: true, ok: true, udp: 'sent', lslTime: null }, place, t).text).toContain('gesendet')
    const both = markerTestText({ sent: true, acked: true, ok: true, udp: 'sent', lslTime: 12.5 }, place, t).text
    expect(both).toContain('127.0.0.1:1000')
    expect(both).toContain('LSL')
    expect(markerTestText({ sent: true, acked: true, ok: true, udp: 'off', lslTime: null }, { ...place, target: '' }, t).text).toContain('kein Aufnahmeprogramm')
  })

  it('reports a marker that could not be sent', () => {
    expect(markerTestText({ sent: false, acked: false, ok: false, error: 'engine not connected' }, place, t)).toEqual(expect.objectContaining({ ok: false }))
    expect(markerTestText({ sent: true, acked: true, ok: false, error: 'labpc-9: unknown' }, place, t).text).toContain('labpc-9')
    const unheard = markerTestText({ sent: true, acked: true, ok: false, udp: 'sent', lslTime: 12.5, error: 'LSL: nobody records' }, place, t)
    expect([unheard.ok, unheard.text]).toEqual([false, `${t('plan.recorder.test_sent', place)} ${t('plan.recorder.test_lsl_failed', place)}`])
  })

  it('a pulse needs a session, a silent watch is only a warning, and so is one nobody records', () => {
    expect(pulseCheck({ wanted: false }, t)).toBeNull()
    expect(pulseCheck({ wanted: false, sessionId: 3, live: true }, t))
      .toEqual(expect.objectContaining({ ok: true, warn: true, label: t('plan.pulse.check_unrecorded') }))
    expect(pulseCheck({ wanted: true, sessionId: null, live: true }, t)).toEqual(expect.objectContaining({ ok: false, todo: true }))
    expect(pulseCheck({ wanted: true, sessionId: 3, live: false }, t)).toEqual(expect.objectContaining({ ok: true, warn: true }))
    expect(pulseCheck({ wanted: true, sessionId: 3, live: true }, t)).toEqual(expect.objectContaining({ ok: true }))
  })
})
