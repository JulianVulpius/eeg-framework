import { qrSvg } from '@/utils/qrcode'

const escapeHtml = (value) => String(value ?? '')
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')

export function loginUrl(appUrl, username) {
  const base = String(appUrl || window.location.origin).replace(/\/+$/, '')
  return `${base}/login?username=${encodeURIComponent(username || '')}`
}

export const isLocalUrl = (url) => /\/\/(localhost|127\.0\.0\.1)(:|\/|$)/.test(String(url || ''))

export function accessSheetHtml(data, texts, lang = 'de') {
  const qr = qrSvg(data.url, { scale: 5, margin: 4 })
  const steps = (texts.steps || []).map(step => `<li>${escapeHtml(step)}</li>`).join('')
  return `<!doctype html>
<html lang="${escapeHtml(lang)}">
<head>
<meta charset="utf-8">
<title>${escapeHtml(texts.title)} – ${escapeHtml(data.username)}</title>
<style>
  @page { size: A4; margin: 18mm; }
  * { box-sizing: border-box; }
  body { font-family: "Segoe UI", Arial, sans-serif; color: #111; margin: 0; padding: 24px; }
  h1 { font-size: 22pt; margin: 0 0 4px; }
  .who { font-size: 13pt; color: #444; margin: 0 0 24px; }
  .grid { display: flex; gap: 32px; align-items: flex-start; }
  table { border-collapse: collapse; font-size: 12pt; flex: 1; }
  th { text-align: left; font-weight: 600; padding: 10px 16px 10px 0; vertical-align: top; color: #444; white-space: nowrap; }
  td { padding: 10px 0; word-break: break-all; }
  .secret { font-family: Consolas, "Courier New", monospace; font-size: 18pt; letter-spacing: 0.12em; font-weight: 700; }
  .qr svg { width: 46mm; height: 46mm; display: block; }
  ol { font-size: 12pt; line-height: 1.6; padding-left: 1.3em; margin: 24px 0; }
  .note { border: 1px solid #999; border-radius: 6px; padding: 10px 14px; font-size: 10.5pt; background: #f6f6f6; }
  .issued { margin-top: 28px; font-size: 9pt; color: #666; }
  @media print { body { padding: 0; } }
</style>
</head>
<body>
  <h1>${escapeHtml(texts.title)}</h1>
  <p class="who">${escapeHtml(texts.who)}</p>
  <div class="grid">
    <table>
      <tr><th>${escapeHtml(texts.username)}</th><td class="secret">${escapeHtml(data.username)}</td></tr>
      <tr><th>${escapeHtml(texts.password)}</th><td class="secret">${escapeHtml(data.password)}</td></tr>
      <tr><th>${escapeHtml(texts.address)}</th><td>${escapeHtml(data.url)}</td></tr>
    </table>
    <div class="qr">${qr}</div>
  </div>
  <ol>${steps}</ol>
  <p class="note">${escapeHtml(texts.note)}</p>
  <p class="issued">${escapeHtml(texts.issued)}</p>
</body>
</html>`
}

export const printAccessSheet = (data, texts, lang) => printPage(accessSheetHtml(data, texts, lang))

export function printPage(html) {
  const win = window.open('', '_blank', 'width=860,height=1000')
  if (!win) return false
  win.document.open()
  win.document.write(html)
  win.document.close()
  win.focus()
  setTimeout(() => { try { win.print() } catch {} }, 300)
  return true
}
