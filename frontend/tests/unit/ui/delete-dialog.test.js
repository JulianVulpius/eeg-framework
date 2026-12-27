import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import api from '@/services/api'
import ConfirmDeleteModal from '@/components/ui/ConfirmDeleteModal.vue'
import { fakeBrowser, fakeServer, mountPage, pass, restore } from '../mountPage.js'

beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
})
afterEach(restore)

it('says what is deleted too, one in the singular', async () => {
  fakeServer(api, () => ({
    can_delete: true, severity: 'high', object: { label: 'P-001' }, will_unlink: [], files: { count: 0, bytes: 0 },
    will_delete: [{ model: 'session', count: 1, examples: [] }, { model: 'recording', count: 2, examples: [] }]
  }))
  const page = await mountPage(ConfirmDeleteModal, { isOpen: true, options: { previewUrl: 'subjects/1/delete_preview/' } })
  await pass()
  expect(page.text).toContain('1 Sitzung 2 Aufnahmen / Dokumente')
  await page.leave()
})
