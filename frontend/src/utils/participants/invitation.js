import { escapeHtml } from '@/utils/help/markdown'
import { qrSvg } from '@/utils/files/qrcode'
import { isSame } from '@/utils/values'

export const INVITATION_DAYS = [1, 7, 14, 30, 90]
const CODE_LENGTH = 10

export const plainCode = (code) => String(code || '').toUpperCase().replace(/[^A-Z0-9]/g, '')

export function shownCode (code) {
  const plain = plainCode(code).slice(0, CODE_LENGTH)
  return plain.length > 5 ? `${plain.slice(0, 5)}-${plain.slice(5)}` : plain
}

export const codeComplete = (code) => plainCode(code).length === CODE_LENGTH

export function invitedMayOpen (to, invitation) {
  if (to.name === 'join') return true
  return !!invitation && !invitation.done && to.path === '/my-data/fill' && isSame(to.query?.sessionId, invitation.session)
}

export const phonesReachThis = (user) => Boolean(user?.phones_reach)

function sheetPage (invitation, texts) {
  const address = invitation.addresses[0] || ''
  const steps = (texts.steps || []).map(step => `<li>${escapeHtml(step)}</li>`).join('')
  const who = invitation.identifier && texts.who ? `\n  <p class="who">${escapeHtml(texts.who(invitation))}</p>` : ''
  return `<section>
  <h1>${escapeHtml(texts.title)}</h1>
  <p class="study">${escapeHtml(texts.study)}</p>${who}
  <div class="qr">${qrSvg(address, { scale: 6, margin: 4 })}</div>
  <p class="code">${escapeHtml(invitation.code)}</p>
  <p class="address">${escapeHtml(address)}</p>
  <ol>${steps}</ol>
  <p class="until">${escapeHtml(texts.until(invitation))}</p>
</section>`
}

export function invitationSheetsHtml (invitations, texts, lang = 'de') {
  return `<!doctype html>
<html lang="${escapeHtml(lang)}">
<head>
<meta charset="utf-8">
<title>${escapeHtml(texts.title)}</title>
<style>
  @page { size: A5; margin: 14mm; }
  * { box-sizing: border-box; }
  body { font-family: "Segoe UI", Arial, sans-serif; color: #111; margin: 0; padding: 20px; text-align: center; }
  section + section { break-before: page; margin-top: 40px; }
  h1 { font-size: 20pt; margin: 0 0 4px; }
  .study { font-size: 12pt; color: #444; margin: 0 0 14px; }
  .who { font-size: 12pt; font-weight: 600; margin: 0 0 10px; }
  .qr svg { width: 60mm; height: 60mm; }
  .code { font-family: Consolas, "Courier New", monospace; font-size: 20pt; letter-spacing: 0.12em; font-weight: 700; margin: 8px 0; }
  .address { font-size: 10pt; color: #444; word-break: break-all; margin: 0 0 14px; }
  ol { text-align: left; font-size: 11pt; line-height: 1.5; padding-left: 1.3em; }
  .until { font-size: 10pt; color: #444; }
  @media print { body { padding: 0; } section + section { margin-top: 0; } }
</style>
</head>
<body>
${invitations.map(invitation => sheetPage(invitation, texts)).join('\n')}
</body>
</html>`
}

export const invitationSheetHtml = (invitation, texts, lang) =>
  invitationSheetsHtml([invitation], { ...texts, until: () => texts.until }, lang)
