const escapeHtml = (value) => String(value ?? '')
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')

export const spaced = (secret) => String(secret || '').replace(/(.{4})(?=.)/g, '$1 ')

export function recoverySheetHtml (codes, texts, lang = 'de') {
  return `<!doctype html>
<html lang="${escapeHtml(lang)}"><head><meta charset="utf-8"><title>${escapeHtml(texts.title)}</title>
<style>body { font-family: "Segoe UI", Arial, sans-serif; color: #111; padding: 24px; } li { font: 14pt Consolas, monospace; margin: 6px 0; }</style>
</head><body><h1>${escapeHtml(texts.title)}</h1><p>${escapeHtml(texts.who)}</p>
<ol>${codes.map(code => `<li>${escapeHtml(code)}</li>`).join('')}</ol><p>${escapeHtml(texts.hint)}</p></body></html>`
}
