import { escapeHtml } from '@/utils/markdown'
import { arrowsAsIcons } from '@/utils/iconText'

export const GUIDES = [
  { id: 'erste-installation', minutes: 5 },
  { id: 'erste-studie', minutes: 5, route: '/events' },
  { id: 'messen-unicorn-uhr', minutes: 5, route: '/sessions/control' },
  { id: 'eigene-analyse', minutes: 5, route: '/sessions/analysis/builder' },
  { id: 'addons-mit-ki', minutes: 10, route: '/sessions/analysis/builder#addons' },
  { id: 'aufnahmen-auswerten', minutes: 10, route: '/sessions/analysis/builder#addons' },
  { id: 'fertige-experimente', minutes: 10, route: '/events/page-groups' },
  { id: 'server-laptop', minutes: 10, route: '/admin/server' }
]

export const guideLanguage = (locale) => (String(locale || '').toLowerCase().startsWith('de') ? 'de' : 'en')
export const guideFile = (id, locale) => `${id}.${guideLanguage(locale)}.md`
export const findGuide = (id) => GUIDES.find(guide => guide.id === id) || null
export const guideKey = (id) => String(id || '').replace(/-/g, '_')

export function guideTitle (source) {
  const match = /^#[ \t]+(.+?)[ \t]*$/m.exec(String(source || ''))
  return match ? match[1].trim() : ''
}

export function guideFileName (title, extension = 'html') {
  const name = String(title || '').replace(/[–—]/g, '-').replace(/[\\/:*?"<>|]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 80)
  return `${name || 'Anleitung'}.${extension}`
}

export const FILE_STYLE = `
  :root { color-scheme: light; }
  body { font: 16px/1.55 system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif; color: #1b1f24; background: #fff;
         max-width: 46rem; margin: 0 auto; padding: 2rem 1.25rem 3rem; }
  h1 { font-size: 1.7rem; line-height: 1.25; margin: 0 0 1.2rem; }
  h2 { font-size: 1.25rem; margin: 2rem 0 .6rem; padding-top: .6rem; border-top: 1px solid #d8dde3; }
  h3 { font-size: 1.05rem; margin: 1.4rem 0 .4rem; }
  p, li { margin: 0 0 .5rem; }
  ul, ol { padding-left: 1.4rem; margin: 0 0 .9rem; }
  code { font-family: ui-monospace, Consolas, monospace; font-size: .92em; background: #eef1f4; padding: 1px 4px; border-radius: 4px; }
  .md-file code { background: none; padding: 0; }
  .md-file { background: #eef1f4; padding: 1px 4px; border-radius: 4px; }
  blockquote { margin: .9rem 0; padding: .5rem .9rem; border-left: 3px solid #2f6fde; background: #eef4ff; }
  blockquote p { margin: 0; }
  table { border-collapse: collapse; width: 100%; margin: .6rem 0 1rem; }
  th, td { border: 1px solid #c9d0d8; padding: .4rem .6rem; text-align: left; vertical-align: top; }
  th { background: #eef1f4; }
  a { color: #1d56b8; }
  .md-icon { display: inline-block; vertical-align: -0.125em; }
  .md-image { display: block; max-width: 100%; height: auto; margin: .6rem 0; border: 1px solid #c9d0d8; border-radius: 8px; }
  footer { margin-top: 2.5rem; padding-top: .8rem; border-top: 1px solid #d8dde3; color: #5b6570; font-size: .85rem; }
  @media print {
    body { max-width: none; padding: 0; font-size: 11pt; }
    h2 { break-after: avoid; }
    tr, li, blockquote { break-inside: avoid; }
    a { color: inherit; text-decoration: none; }
  }
`

export function buildGuideHtml ({ title, sections, language = 'de', footer = '' }) {
  const body = (sections || []).map(section => section.html).join('\n')
  return `<!DOCTYPE html>
<html lang="${escapeHtml(guideLanguage(language))}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${escapeHtml(title)}</title>
<style>${FILE_STYLE}</style>
</head>
<body>
${body}
${footer ? `<footer>${arrowsAsIcons(escapeHtml(footer))}</footer>` : ''}
</body>
</html>
`
}

export const LAB_PREFIX = 'labor-'
export const LAB_GUIDE_MAX = 100000
export const LAB_GUIDE_NEW = 'neu'

export const labGuideId = (number) => `${LAB_PREFIX}${number}`
export const isLabGuide = (id) => /^labor-\d+$/.test(String(id || ''))
export const labGuideNumber = (id) => (isLabGuide(id) ? Number(String(id).slice(LAB_PREFIX.length)) : null)

export function readingMinutes (text) {
  const words = String(text || '').trim().split(/\s+/).filter(Boolean).length
  return Math.max(1, Math.ceil(words / 180))
}

export function labGuideSource (guide) {
  const text = String(guide?.text || '')
  return /^\s*#[ \t]+\S/.test(text) ? text : `# ${String(guide?.title || '').trim()}\n\n${text}`
}

export function labGuideEntry (row) {
  return { id: labGuideId(row.id), lab: true, number: row.id, minutes: readingMinutes(row.text), title: row.title, text: row.summary || '',
    audience: '', plain: row.text || '', draft: !row.published, changedBy: row.changed_by_name || '', changedAt: row.changed_at || '' }
}

export function checkLabGuide ({ title, text }) {
  const problems = []
  if (!String(title || '').trim()) problems.push('title_missing')
  if (!String(text || '').trim()) problems.push('text_missing')
  if (String(text || '').length > LAB_GUIDE_MAX) problems.push('too_long')
  return problems
}

export const LAB_GUIDE_START = {
  de: `## Wofür ist das?

Ein, zwei Sätze: Was kann man danach, und wann braucht man es?

## Das brauchen Sie

- erster Gegenstand oder erste Voraussetzung
- zweiter Gegenstand

## Schritt für Schritt

1. Erster Schritt – was man tut und woran man sieht, dass es geklappt hat.
2. Zweiter Schritt.
3. Dritter Schritt.

> Wichtig: der eine Hinweis, den niemand übersehen darf.

## Wenn etwas nicht klappt

| Was passiert | Was hilft |
|---|---|
| Beschreibung des Problems | Was man dann tut |

## Wen fragen?

Name, Raum, Telefon oder E-Mail.
`,
  en: `## What is this for?

One or two sentences: what can you do afterwards, and when do you need it?

## What you need

- first thing or first requirement
- second thing

## Step by step

1. First step – what to do and how to see that it worked.
2. Second step.
3. Third step.

> Important: the one hint nobody may miss.

## If something does not work

| What happens | What helps |
|---|---|
| Description of the problem | What to do then |

## Whom to ask?

Name, room, phone or e-mail.
`
}

export function searchGuides (entries, query) {
  const words = String(query || '').toLowerCase().split(/\s+/).filter(Boolean)
  if (!words.length) return entries
  return entries.filter(entry => {
    const hay = `${entry.title} ${entry.text} ${entry.plain || ''}`.toLowerCase()
    return words.every(word => hay.includes(word))
  })
}
