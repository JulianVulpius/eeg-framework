import { describe, expect, it } from 'vitest'
import { createSSRApp, h } from 'vue'
import { createI18n } from 'vue-i18n'
import { renderToString } from 'vue/server-renderer'
import DateInput from '@/components/ui/DateInput.vue'
import de from '@/locales/de.json'
import { dateText, parseDateText } from '@/utils/ui/dateInput'

const render = (component, props) => {
  const app = createSSRApp({ render: () => h(component, props) })
  app.use(createI18n({ legacy: false, locale: 'de', messages: { de } }))
  return renderToString(app)
}

describe('dates typed by hand', () => {
  it('reads what people write', () => {
    const day = (text) => parseDateText(text, 'date', 'de', 2026)
    for (const text of ['1.2.2026', '01.02.2026', '01022026', '1/2/26', '1. 2. 2026', '2026-02-01']) expect(day(text), text).toBe('2026-02-01')
    expect(day('24.12.85')).toBe('1985-12-24')
    expect(day('')).toBe('')
    for (const text of ['31.02.2026', '29.02.2025', '1.2.', 'morgen', '13.13.2026']) expect(day(text), text).toBe(null)
    expect(day('29.02.2028')).toBe('2028-02-29')
    expect(parseDateText('2026-02-01', 'date', 'en')).toBe('2026-02-01')
    expect(parseDateText('2/1/2026', 'date', 'en'), 'day or month first? better ask').toBe(null)
  })

  it('reads times and both together', () => {
    for (const [text, clock] of [['9:30', '09:30'], ['930', '09:30'], ['9.30', '09:30'], ['14', '14:00'], ['0:05', '00:05']]) expect(parseDateText(text, 'time'), text).toBe(clock)
    for (const text of ['24:00', '9:75', 'früh']) expect(parseDateText(text, 'time'), text).toBe(null)
    for (const text of ['1.2.2026 9:30', '01.02.2026, 09:30', '2026-02-01T09:30', '010220260930']) expect(parseDateText(text, 'datetime', 'de', 2026), text).toBe('2026-02-01T09:30')
    expect(parseDateText('1.2.2026', 'datetime', 'de', 2026)).toBe(null)
  })

  it('writes them in the language of the app and back again', () => {
    expect(dateText('2026-02-01', 'date', 'de')).toBe('01.02.2026')
    expect(dateText('2026-02-01', 'date', 'en')).toBe('2026-02-01')
    expect(dateText('2026-02-01T09:30', 'datetime', 'de')).toBe('01.02.2026 09:30')
    for (const lang of ['de', 'en']) for (const [kind, value] of [['date', '2024-02-29'], ['time', '23:59'], ['datetime', '1999-12-31T00:00']]) {
      expect(parseDateText(dateText(value, kind, lang), kind, lang, 2026)).toBe(value)
    }
  })

  it('the field shows the day in the order of the app and offers the calendar', async () => {
    const html = await render(DateInput, { modelValue: '2026-02-01', id: 'tag', min: '2026-01-10' })
    expect(html).toMatch(/<input[^>]*type="text"[^>]*value="01\.02\.2026"[^>]*placeholder="TT\.MM\.JJJJ"/)
    expect(html).toMatch(/<input[^>]*type="date"[^>]*tabindex="-1"[^>]*aria-hidden="true"[^>]*value="2026-02-01"[^>]*min="2026-01-10"/)
    expect(await render(DateInput, { modelValue: '09:30', kind: 'time' })).not.toContain('type="date"')
  })
})
