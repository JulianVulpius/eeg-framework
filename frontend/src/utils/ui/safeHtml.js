import DOMPurify from 'dompurify'

export const safeHtml = (html) => DOMPurify.sanitize(html, { ADD_ATTR: ['target'] })
