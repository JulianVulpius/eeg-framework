import { ICONS } from './icons'

export const TEXT_ARROWS = Object.freeze({ '←': 'arrowLeft', '→': 'arrowRight', '↑': 'arrowUp', '↓': 'arrowDown', '↔': 'arrowLeftRight' })
const SPLIT = /([←→↑↓↔])/

export function iconParts(text) {
  return String(text ?? '').split(SPLIT).filter(part => part !== '')
    .map(part => (TEXT_ARROWS[part] ? { icon: TEXT_ARROWS[part], char: part } : { text: part }))
}

export function iconSvg(name, { size = '1em', className = 'md-icon', label = '' } = {}) {
  const paths = (ICONS[name] || []).map(line => `<path d="${line}"></path>`).join('')
  const speech = label ? `role="img" aria-label="${label}"` : 'aria-hidden="true"'
  return `<svg class="${className}" viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor"`
    + ` stroke-width="2" stroke-linecap="round" stroke-linejoin="round" ${speech} focusable="false">${paths}</svg>`
}

export const arrowsAsIcons = (html) => String(html).replace(/[←→↑↓↔]/g, char => iconSvg(TEXT_ARROWS[char], { label: char }))
