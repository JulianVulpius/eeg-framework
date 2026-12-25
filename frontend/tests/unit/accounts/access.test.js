import { describe, expect, it } from 'vitest'
import de from '@/locales/de.json'
import en from '@/locales/en.json'
import { createI18n } from 'vue-i18n'
import { codeComplete, invitationSheetHtml, invitedMayOpen, phonesReachThis, shownCode } from '@/utils/participants/invitation'
import { mailLink, mailTemplate } from '@/utils/participants/takeHome'
import { recoverySheetHtml, spaced } from '@/utils/accounts/twoFactor'

const text = (locale) => createI18n({ legacy: false, locale, messages: { de, en } }).global.t

describe('invitation', () => {
  it('writes a code the way it is printed, however it is typed', () => {
    expect(shownCode('abcde fghjk')).toBe('ABCDE-FGHJK')
    expect(shownCode('ABCDE-FGHJKXYZ')).toBe('ABCDE-FGHJK')
    expect(shownCode('abc')).toBe('ABC')
    expect(shownCode(undefined)).toBe('')
    expect([codeComplete('abcde-fghj'), codeComplete('abcde-fghjk')]).toEqual([false, true])
  })

  it('opens the own questionnaire only', () => {
    const invitation = { session: 7, done: false }
    const fill = (sessionId) => ({ name: undefined, path: '/my-data/fill', query: { sessionId } })
    expect(invitedMayOpen(fill('7'), invitation)).toBe(true)
    expect(invitedMayOpen(fill('8'), invitation)).toBe(false)
    expect(invitedMayOpen(fill('7'), { ...invitation, done: true })).toBe(false)
    expect(invitedMayOpen(fill('7'), null)).toBe(false)
    expect(invitedMayOpen({ name: 'home', path: '/', query: {} }, invitation)).toBe(false)
    expect(invitedMayOpen({ name: 'join', path: '/join', query: {} }, null)).toBe(true)
  })

  it('is offered only when phones reach the computer', () => {
    expect(phonesReachThis({ phones_reach: false, lab_network: { on: true } })).toBe(false)
    expect(phonesReachThis({ phones_reach: true })).toBe(true)
    expect(phonesReachThis(null)).toBe(false)
  })

  it('prints study names as text', () => {
    const html = invitationSheetHtml({ code: 'ABCDE-FGHJK', addresses: ['http://192.168.1.2:8002/join/ABCDE-FGHJK'] },
      { title: 'T', study: '<img src=x onerror=alert(1)>', steps: ['<b>'], until: 'U' })
    expect(html).toContain('&lt;img src=x')
    expect(html).not.toContain('<img')
    expect(html).toContain('<svg')
  })
})

describe('second factor', () => {
  it('shows the key in groups and prints the codes', () => {
    expect(spaced('ABCDEFGHIJ')).toBe('ABCD EFGH IJ')
    expect(recoverySheetHtml(['aaaaa-bbbbb'], { title: 'T', who: '<x>', hint: 'H' })).toContain('&lt;x&gt;')
  })
})

describe('e-mail for the questionnaire at home', () => {
  it('names address and date only when they are given', () => {
    const full = mailTemplate({ study: 'Schlaf & Traum', n: 2, reply: 'labor@example.org', deadline: '05.01.2027' }, text('de'))
    expect(full.subject).toBe('Fragebogen zur Studie „Schlaf & Traum“, Termin 2')
    expect(full.body).toContain('an labor@example.org.')
    expect(full.body).toContain('bis 05.01.2027')
    const short = mailTemplate({ study: 'Schlaf', n: 1, reply: '', deadline: '' }, text('de'))
    expect(short.body).toContain('Antworten Sie auf diese E-Mail')
    expect(short.body).not.toContain('Bitte antworten Sie bis')
  })

  it('fits into a mail link in both languages', () => {
    for (const locale of ['de', 'en']) {
      const { subject, body } = mailTemplate({ study: 'Ä'.repeat(60), n: 12, reply: 'studienleitung@hochschule.example', deadline: '05.01.2027' }, text(locale))
      const link = mailLink(subject, body)
      expect(link.startsWith('mailto:?subject=')).toBe(true)
      expect(link).toContain('%0D%0A')
      expect(link.length).toBeLessThan(2000)
    }
  })
})
