import { nextTick } from 'vue'

const FIELD = 'input:not([type="file"]), select, textarea, button'

const topDialog = () => [...document.querySelectorAll('[role="dialog"][aria-modal="true"]')].at(-1)

export async function focusFirstInvalid (part = topDialog()) {
  await nextTick()
  const marked = part?.querySelector('.input-invalid')
  const field = marked?.matches(FIELD) ? marked : marked?.querySelector(FIELD)
  field?.focus()
}
