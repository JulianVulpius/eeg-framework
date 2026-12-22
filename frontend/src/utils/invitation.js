import { qrSvg } from '@/utils/qrcode'

export const INVITATION_DAYS = [1, 7, 14, 30, 90]
export const CODE_LENGTH = 10

export const plainCode = (code) => String(code || '').toUpperCase().replace(/[^A-Z0-9]/g, '')

export function shownCode (code) {
  const plain = plainCode(code).slice(0, CODE_LENGTH)
  return plain.length > 5 ? `${plain.slice(0, 5)}-${plain.slice(5)}` : plain
}

export const codeComplete = (code) => plainCode(code).length === CODE_LENGTH

export function invitedMayOpen (to, invitation) {
  if (to.name === 'join') return true
  return !!invitation && !invitation.done && to.path === '/my-data/fill' && String(to.query?.sessionId) === String(invitation.session)
}

export const phonesReachThis = (user) => Boolean(user?.phones_reach)

const escapeHtml = (value) => String(value ?? '')
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')

export function invitationSheetHtml (invitation, texts, lang = 'de') {
  const address = invitation.addresses[0] || ''
  const steps = (texts.steps || []).map(step => `<li>${escapeHtml(step)}</li>`).join('')
  return `<!doctype html>
<html lang="${escapeHtml(lang)}">
<head>
<meta charset="utf-8">
<title>${escapeHtml(texts.title)}</title>
<style>
  @page { size: A5; margin: 14mm; }
  * { box-sizing: border-box; }
  body { font-family: "Segoe UI", Arial, sans-serif; color: #111; margin: 0; padding: 20px; text-align: center; }
  h1 { font-size: 20pt; margin: 0 0 4px; }
  .study { font-size: 12pt; color: #444; margin: 0 0 14px; }
  .qr svg { width: 60mm; height: 60mm; }
  .code { font-family: Consolas, "Courier New", monospace; font-size: 20pt; letter-spacing: 0.12em; font-weight: 700; margin: 8px 0; }
  .address { font-size: 10pt; color: #444; word-break: break-all; margin: 0 0 14px; }
  ol { text-align: left; font-size: 11pt; line-height: 1.5; padding-left: 1.3em; }
  .until { font-size: 10pt; color: #444; }
  @media print { body { padding: 0; } }
</style>
</head>
<body>
  <h1>${escapeHtml(texts.title)}</h1>
  <p class="study">${escapeHtml(texts.study)}</p>
  <div class="qr">${qrSvg(address, { scale: 6, margin: 4 })}</div>
  <p class="code">${escapeHtml(invitation.code)}</p>
  <p class="address">${escapeHtml(address)}</p>
  <ol>${steps}</ol>
  <p class="until">${escapeHtml(texts.until)}</p>
</body>
</html>`
}
