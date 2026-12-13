import { describe, expect, it } from 'vitest'
import {
  answerOutcome, answersFormData, appointments, blobJson, contentOf, fileNameOf, filesRequest, problemText,
  replyAddressOk, rowState, rowsOf, selectable, suggested
} from '@/utils/takeHome'
import { helpAnchorFor } from '@/config/helpTopics'

const phase = (order, group, name, usable = true, extra = {}) => ({
  order, group, group_name: `Gruppe ${group}`, page_group_name: name, usable, pages: usable ? 2 : 0,
  questions: usable ? 5 : 0, forms: usable ? 1 : 0, left_out: [], team_pages: 0, ...extra
})
const row = (subject, identifier, phaseId, order, extra = {}) => ({
  subject, identifier, group: 1, phase: phaseId, order, session: null, state: null, take_home: null, allowed: true, ...extra
})
const overview = {
  phases: {
    10: phase(1, 1, 'Vorab', true, { left_out: [{ type: 'DEVICE_SETUP', name: 'Haube', page: 'Labor' }, { type: 'MEDIA', name: 'Film', page: 'Labor' }], team_pages: 1 }),
    11: phase(2, 1, 'Messung', false),
    20: phase(1, 2, 'Vorab B', true, { questions: 8, pages: 3, left_out: [{ type: 'DEVICE_SETUP', name: 'Uhr', page: 'Labor' }, { type: 'DEVICE_SETUP', name: 'Haube', page: 'Labor' }] }),
    21: phase(2, 2, 'Messung', false)
  },
  rows: [
    row(3, 'P10', 10, 1),
    row(1, 'P2', 10, 1, { session: 5, state: 'empty', take_home: { created_at: '2026-11-16T10:00:00Z', imported_at: null } }),
    row(2, 'P1', 20, 1, { group: 2, session: 6, state: 'started', take_home: { created_at: '2026-11-15T10:00:00Z', imported_at: '2026-11-17T08:00:00Z' } }),
    row(4, 'P3', 20, 1, { group: 2, session: 7, state: 'started' }),
    row(5, 'P4', 10, 1, { allowed: false }),
    row(3, 'P10', 11, 2)
  ]
}

describe('the page of the questionnaire for at home', () => {
  it('lists the appointments of a study once, with the names of all groups', () => {
    expect(appointments(overview)).toEqual([
      { order: 1, names: ['Vorab', 'Vorab B'], usable: true },
      { order: 2, names: ['Messung'], usable: false }
    ])
    expect(appointments(null)).toEqual([])
  })

  it('says where every subject stands', () => {
    const list = rowsOf(overview, 1)
    expect(list.map(entry => [entry.identifier, entry.status, entry.selectable, entry.group_name])).toEqual([
      ['P1', 'answered', true, 'Gruppe 2'], ['P2', 'waiting', true, 'Gruppe 1'], ['P3', 'lab', true, 'Gruppe 2'],
      ['P4', 'open', false, 'Gruppe 1'], ['P10', 'open', true, 'Gruppe 1']
    ])
    expect(rowsOf(overview, 2).map(entry => [entry.identifier, entry.status, entry.selectable])).toEqual([['P10', 'none', false]])
    expect(rowState(row(1, 'x', 99, 1), overview.phases)).toBe('none')
    expect(selectable(row(1, 'x', 10, 1, { allowed: false }), overview.phases)).toBe(false)
  })

  it('suggests the subjects nothing happened with yet', () => {
    expect(suggested(rowsOf(overview, 1))).toEqual(['3:10'])
    expect(suggested(rowsOf(overview, 2))).toEqual([])
  })

  it('sums up what is in the file and what stays for the lab', () => {
    expect(contentOf(overview, 1)).toEqual({
      pages: 3, questions: 8,
      leftOut: [{ type: 'DEVICE_SETUP', names: ['Haube', 'Uhr'] }, { type: 'MEDIA', names: ['Film'] }],
      teamPages: 1
    })
    expect(contentOf(overview, 2)).toEqual({ pages: 0, questions: 0, leftOut: [], teamPages: 0 })
  })

  it('asks the server only for files that can be made', () => {
    const list = rowsOf(overview, 1)
    expect(filesRequest(list, ['3:10', '5:10', '2:20', 'unbekannt'], ' studie@uni.example ', ' Bis Freitag. ')).toEqual({
      items: [{ subject: 2, phase: 20 }, { subject: 3, phase: 10 }], reply_to: 'studie@uni.example', note: 'Bis Freitag.'
    })
    const form = answersFormData([new Blob(['{}'])], '  ', 'overwrite', false)
    expect([form.getAll('files').length, form.get('text'), form.get('mode'), form.get('dry_run')]).toEqual([1, null, 'overwrite', '0'])
    const check = answersFormData([], 'EEG-ANTWORT:x:ENDE', 'anything', true)
    expect([check.getAll('files').length, check.get('text'), check.get('mode'), check.get('dry_run')]).toEqual([0, 'EEG-ANTWORT:x:ENDE', 'fill', '1'])
  })

  it('reads file names, problems and outcomes', () => {
    expect(fileNameOf('attachment; filename="Fragebogen_P1_Termin1.html"', 'x')).toBe('Fragebogen_P1_Termin1.html')
    expect(fileNameOf(undefined, 'Fragebogen.html')).toBe('Fragebogen.html')
    const t = (key, params) => `${key}:${JSON.stringify(params)}`
    const te = (key) => key === 'take_home.problem.no_questions'
    expect(problemText({ code: 'no_questions', params: { subject: 'P1' }, detail: 'english' }, t, te)).toBe('take_home.problem.no_questions:{"subject":"P1"}')
    expect(problemText({ code: 'neu', detail: 'english text' }, t, te)).toBe('english text')
    expect(problemText({ code: 'neu', message: 'row text' }, t, te)).toBe('row text')
    expect(answerOutcome({ status: 'error', summary: { save: 0 } })).toBe('error')
    expect(answerOutcome({ status: 'ok', summary: { save: 0 } })).toBe('nothing')
    expect(answerOutcome({ status: 'ok', summary: { save: 3 } })).toBe('ok')
  })

  it('reads the problem out of a file answer', async () => {
    expect(await blobJson(new Blob(['{"error_code":"TAKE_HOME","code":"no_questions"}']))).toEqual({ error_code: 'TAKE_HOME', code: 'no_questions' })
    expect(await blobJson(new Blob(['<html>Server Error</html>']))).toBeNull()
    expect(await blobJson(undefined)).toBeNull()
  })

  it('accepts an empty or a real e-mail address for the answers', () => {
    expect(['', '  ', 'a@b.de', ' studie@uni-example.org '].map(replyAddressOk)).toEqual([true, true, true, true])
    expect(['a@b', 'a b@c.de', 'kein', 'a@@b.de', '<a@b.de>'].map(replyAddressOk)).toEqual([false, false, false, false, false])
  })

  it('has its own chapter for F1', () => {
    expect(helpAnchorFor('/sessions/take-home')).toBe('5a-fragebogen-fur-zu-hause')
  })
})
