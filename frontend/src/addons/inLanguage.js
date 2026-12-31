import WORDS from './english.json'

const escaped = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
const WHOLE_TEXT = new RegExp(`(?<=["'>]|// |# )(?:${Object.keys(WORDS).map(escaped).join('|')})(?=["'<]|$)`, 'gm')

const isEnglish = (language) => String(language || '').toLowerCase().startsWith('en')
const isProgramInBothLanguages = (code) => code.includes('eeg.language')

export function addonIn (code, language) {
  if (!isEnglish(language)) return code
  const end = isProgramInBothLanguages(code) ? code.indexOf('</head>') : code.length
  const translated = code.slice(0, end).replace('<html lang="de">', '<html lang="en">').replace(WHOLE_TEXT, text => WORDS[text])
  return translated + code.slice(end)
}
