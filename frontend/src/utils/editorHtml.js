const LIST_TAG = /<(\/?)(ul|ol|li)\b([^>]*)>/gi
const CHECKED = /\bdata-checked\s*=\s*["']?(true|false)\b/i
const CHECKED_ATTRIBUTE = /\s*\bdata-checked\s*=\s*("[^"]*"|'[^']*'|[^\s>]+)/i

function listKind (name, attributes) {
  const checked = CHECKED.exec(attributes)
  if (checked) return checked[1].toLowerCase() === 'true' ? 'checked' : 'unchecked'
  return name === 'ul' ? 'bullet' : 'ordered'
}

export function toQuill2Html (html) {
  if (typeof html !== 'string' || !/<(ul|ol)\b/i.test(html)) return html
  const kinds = []
  return html.replace(LIST_TAG, (tag, closing, tagName, attributes) => {
    const name = tagName.toLowerCase()
    if (name === 'li') {
      if (closing || !kinds.length || /\bdata-list\s*=/i.test(attributes)) return tag
      return `<li data-list="${kinds[kinds.length - 1]}"${attributes}>`
    }
    if (closing) {
      kinds.pop()
      return '</ol>'
    }
    kinds.push(listKind(name, attributes))
    return `<ol${attributes.replace(CHECKED_ATTRIBUTE, '')}>`
  })
}
