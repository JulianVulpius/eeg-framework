import { currentLanguage } from '@/i18n'
import { isGiven } from '@/utils/values'

const marks = new Map()

function decimalMark (locale) {
  if (!marks.has(locale)) marks.set(locale, new Intl.NumberFormat(locale).format(1.5).charAt(1))
  return marks.get(locale)
}

export const inLanguage = (text, locale = currentLanguage()) => text.replace('.', decimalMark(locale))

export function shownNumber (value, locale) {
  if (!isGiven(value)) return ''
  return typeof value === 'number' ? inLanguage(String(value), locale) : String(value)
}

export const fixedNumber = (number, digits) => inLanguage(number.toFixed(digits))
