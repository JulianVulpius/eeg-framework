const FIELDS = 'input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=submit]):not([type=button]), select, textarea'
let counter = 0

export function linkLabels(root) {
  const scope = root || (typeof document !== 'undefined' ? document : null)
  if (!scope) return 0
  let linked = 0
  scope.querySelectorAll('label').forEach((label) => {
    const auto = label.dataset.autoFor
    if (label.htmlFor && !auto) return
    if (auto && label.ownerDocument.getElementById(auto)) return
    if (label.querySelector('input, select, textarea, button')) return
    if (!label.parentElement) return
    const fields = label.parentElement.querySelectorAll(FIELDS)
    if (fields.length !== 1) return
    const field = fields[0]
    if (!field.id) field.id = `field-${++counter}`
    label.htmlFor = field.id
    label.dataset.autoFor = field.id
    linked++
  })
  return linked
}

export function watchLabels() {
  if (typeof document === 'undefined' || typeof MutationObserver === 'undefined') return null
  let queued = false
  const run = () => {
    queued = false
    linkLabels(document)
  }
  const observer = new MutationObserver(() => {
    if (queued) return
    queued = true
    requestAnimationFrame(run)
  })
  observer.observe(document.body, { childList: true, subtree: true })
  run()
  return observer
}
