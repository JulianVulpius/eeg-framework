import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { invitationSheetsHtml } from '@/utils/participants/invitation'
import { mailTemplate, missing, problemsFirst, reminded, rowState, startOrder, suggested, wayOf } from '@/utils/participants/takeHome'
import TakeHomeAnswer from '@/components/domain/sessions/TakeHomeAnswer.vue'
import TakeHomeLinks from '@/components/domain/sessions/TakeHomeLinks.vue'
import TakeHomeView from '@/views/sessions/TakeHomeView.vue'
import { fakeBrowser, fakeServer, mountPage, pass, refused, restore, t, textOf } from '../mountPage.js'

let server, page, files

beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  files = []
  vi.stubGlobal('URL', Object.assign(URL, { createObjectURL: (blob) => { files.push(blob); return 'blob:x' }, revokeObjectURL () {} }))
  document.body = { appendChild () {} }
  document.createElement = () => ({ click () {}, remove () {} })
  useAuth().user.value = { username: 'admin', is_admin: true }
})
afterEach(async () => {
  if (page) await page.leave()
  page = null
  restore()
})

const phase = (order, usable = true) => ({ order, group: 1, group_name: 'A', page_group_name: `T${order}`, usable, pages: 1, questions: 3, left_out: [], team_pages: 0 })
const row = (subject, order, extra = {}) => ({ subject, identifier: `VP${subject}`, group: 1, phase: order, order, session: null, state: null, take_home: null, link: null, allowed: true, ...extra })
const sent = (day) => ({ take_home: { created_at: `2026-12-${day}T10:00:00Z`, last_made_at: `2026-12-${day}T10:00:00Z`, imported_at: null } })
const linked = { link: { created_at: '2026-12-05T10:00:00Z', valid_until: '2027-01-05T10:00:00Z', ended: false, done: false } }
const phases = { 1: phase(1), 2: phase(2), 3: phase(3) }

describe('where every subject stands', () => {
  it('knows files, links and answers from the lab', () => {
    const cases = [
      [{}, 'open'], [{ state: 'started' }, 'lab'], [{ state: 'complete' }, 'lab_done'], [sent('10'), 'waiting'],
      [{ ...sent('10'), state: 'complete' }, 'lab_done'], [{ ...sent('10'), state: 'started', filled: true }, 'lab_done'], [linked, 'linked'], [{ link: { ...linked.link, ended: true } }, 'link_ended'],
      [{ ...sent('10'), link: { ...linked.link, done: true }, state: 'complete' }, 'link_done'], [{ ...sent('10'), ...linked }, 'waiting']
    ]
    for (const [extra, status] of cases) expect(rowState(row(1, 1, extra), phases), JSON.stringify(extra)).toBe(status)
  })

  it('reminds only those whose file or link still works', () => {
    const rows = [['waiting', true], ['linked', true], ['link_ended', true], ['answered', true], ['waiting', false]]
      .map(([status, selectable], key) => ({ key, status, selectable }))
    expect(missing(rows).map(entry => entry.key)).toEqual([0, 1, 2])
    expect(reminded(rows).map(entry => entry.key)).toEqual([0, 1])
    expect([wayOf(reminded(rows)), wayOf([rows[0]]), wayOf([rows[1]])]).toEqual(['both', 'file', 'link'])
  })

  it('opens the appointment that waits for answers and ticks nobody of an appointment in the lab', () => {
    const lab = [row(1, 1, { state: 'complete' }), row(2, 1)]
    expect(startOrder({ phases, rows: [...lab, row(1, 2, sent('01')), row(1, 3, sent('10'))] })).toBe(3)
    expect(startOrder({ phases, rows: lab })).toBe(1)
    expect(startOrder({ phases: { 1: phase(1, false), 2: phase(2) }, rows: [] })).toBe(2)
    const rows = (list) => list.map(entry => ({ ...entry, key: entry.subject, selectable: true, status: rowState(entry, phases) }))
    expect(suggested(rows(lab))).toEqual([])
    expect(suggested(rows([row(1, 1), row(2, 1)]))).toEqual([1, 2])
    expect(suggested(rows([...lab, row(3, 1, sent('01'))]))).toEqual([2])
  })
})

describe('the texts for the mail program', () => {
  const given = { study: 'Schlaf', n: 3, reply: 'labor@example.org', deadline: '05.01.2027' }

  it('a reminder names no new attachment, and with links it leaves out the steps for the file', () => {
    const file = mailTemplate({ ...given, kind: 'reminder', way: 'file' }, t)
    expect(file.subject).toMatch(/^Erinnerung: /)
    expect(file.body).toContain('Anhang der ersten E-Mail')
    expect(file.body).toContain('labor@example.org')
    expect(file.body).toContain('05.01.2027')
    for (const way of ['link', 'both']) expect(mailTemplate({ ...given, kind: 'reminder', way }, t).body).not.toContain('Antwortdatei speichern')
    expect(mailTemplate({ ...given, kind: 'link' }, t).body).toContain(t('take_home.mail_link_place'))
    expect(mailTemplate(given, t).body).toContain(t('take_home.mail_step_open'))
  })
})

describe('reading many answers', () => {
  const answer = (file, status, save = 0, kept = 0) => ({ file, status, code: status === 'error' ? 'outlook_msg' : '', identifier: status === 'error' ? undefined : file, appointment: 1, study: 'S', summary: { save, kept }, forms: [] })

  it('puts problems first and keeps the order otherwise', () => {
    const rows = [answer('a', 'ok', 2), answer('b', 'skipped'), answer('c', 'error'), answer('d', 'ok', 1), answer('e', 'error')]
    expect(problemsFirst(rows).map(entry => entry.file)).toEqual(['c', 'e', 'a', 'd', 'b'])
  })

  it('folds good answers but never one that differs from the session', async () => {
    for (const [entry, folded] of [[answer('VP1', 'ok', 3), true], [answer('VP2', 'ok', 1, 2), false], [answer('VP3', 'error'), false]]) {
      page = await mountPage(TakeHomeAnswer, { row: entry, short: true })
      expect(page.nodes(node => node.type === 'summary').length > 0, entry.file).toBe(folded)
      await page.leave()
    }
    page = null
  })
})

describe('links for many subjects', () => {
  const made = (more = {}) => ({
    rows: [{ identifier: '=VP1', code: 'ABCDE-FGHJK', addresses: ['http://10.0.0.5/join/ABCDE-FGHJK'], valid_until: '2027-01-05T10:00:00Z' }],
    left_out: [{ identifier: 'VP2', reason: 'done' }], lab_network: true, ...more
  })
  const open = async (answer) => {
    server = fakeServer(api, answer)
    page = await mountPage(TakeHomeLinks, { study: 'Schlaf', appointment: 2, items: [{ subject: 1, phase: 5 }, { subject: 2, phase: 5 }], labOnly: true })
    expect(page.node('links-lab')).toBeTruthy()
    await page.click(page.node('links-make'))
    await pass(10)
  }

  it('saves a table, names who is left out and warns about the lab network beforehand', async () => {
    await open(() => made())
    expect(server.of('take-home/links/')[0].data).toEqual({ items: [{ subject: 1, phase: 5 }, { subject: 2, phase: 5 }], days: 14 })
    expect((await files[0].text()).split('\r\n')[1]).toBe("'=VP1;http://10.0.0.5/join/ABCDE-FGHJK;ABCDE-FGHJK;05.01.2027, 11:00")
    expect(page.text).toContain(`VP2 (${t('take_home.links_reason_done')})`)
    page.props.labOnly = false
    await pass()
    expect(page.node('links-lab')).toBe(null)
    expect(page.text).toContain(t('take_home.links_secret'))
  })

  it('says why there are no links', async () => {
    await open(() => { throw refused(400, { error_code: 'TAKE_HOME', code: 'not_reachable', params: {}, detail: 'x' }) })
    expect(page.text).toContain(t('take_home.problem.not_reachable'))
    expect(files).toEqual([])
  })

  it('prints one sheet for each subject with the right code', () => {
    const rows = ['VP1', 'VP<2'].map((identifier, index) => ({ identifier, code: `CODE${index}`, addresses: [`http://x/join/CODE${index}`], valid_until: index }))
    const html = invitationSheetsHtml(rows, { title: 'T', study: 'S', who: (entry) => `Kennung ${entry.identifier}`, until: (entry) => `bis ${entry.valid_until}`, steps: [] })
    const sheets = html.split('<section>').slice(1)
    expect(sheets.length).toBe(2)
    expect(sheets[1]).toContain('Kennung VP&lt;2')
    for (const [index, sheet] of sheets.entries()) for (const part of [`CODE${index}</p>`, `bis ${index}`]) expect(sheet).toContain(part)
  })
})

describe('the page of the questionnaire for at home', () => {
  const rows = [row(1, 1, sent('01')), row(2, 1)]
  const open = async (user = {}) => {
    Object.assign(useAuth().user.value, user)
    server = fakeServer(api, ({ url }) => (url === 'events/' ? [{ id: 7, name: 'Schlaf' }] : url === 'take-home/overview/' ? { phases, rows } : new Blob(['x'])))
    page = await mountPage(TakeHomeView, {}, { path: '/sessions/take-home?event=7' })
    await pass(10)
  }

  it('offers links only when phones reach the app', async () => {
    await open()
    expect(page.node('links')).toBe(null)
    await page.leave()
    await open({ phones_reach: true })
    expect(textOf(page.node('links'))).toBe(t('take_home.links', { n: 1 }))
  })

  it('writes a reminder with the missing identifiers and makes no file for it', async () => {
    await open()
    await page.click(page.node('remind'))
    expect(textOf(page.node('mail-missing'))).toContain('VP1')
    expect(textOf(page.node('mail-missing'))).not.toContain('VP2')
    expect(server.of('take-home/files/')).toEqual([])
  })

  it('sends the text of the drafts only when they are wanted', async () => {
    await open()
    page.node('drafts').props['onUpdate:modelValue'](true)
    await pass(10)
    const button = page.nodes(node => node.props['data-test'] === 'make-files')[0]
    expect(textOf(button)).toBe(t('take_home.make_drafts', { n: 1 }, 1))
    await page.click(button)
    await pass(10)
    expect(server.of('take-home/files/')[0].data.mail.subject).toContain('Schlaf')
  })
})
