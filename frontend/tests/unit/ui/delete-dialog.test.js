import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import api from '@/services/api'
import ConfirmDeleteModal from '@/components/ui/ConfirmDeleteModal.vue'
import { fakeBrowser, fakeServer, mountPage, pass, restore } from '../mountPage.js'

beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
})
afterEach(restore)

it('says what is deleted too, one in the singular and the kind of a signal in the language of the app', async () => {
  fakeServer(api, () => ({
    can_delete: true, severity: 'high', object: { label: 'P-001' }, will_unlink: [], files: { count: 0, bytes: 0 },
    will_delete: [{ model: 'session', count: 1, examples: [] }, { model: 'recording', count: 2, examples: [] },
      { model: 'biosignalstream', count: 2, examples: ['Heart rate · P-001 · Studie', 'Eigenes Signal · P-001 · Studie'] }]
  }))
  const page = await mountPage(ConfirmDeleteModal, { isOpen: true, options: { previewUrl: 'subjects/1/delete_preview/' } })
  await pass()
  expect(page.text).toContain('1 Sitzung 2 Aufnahmen / Dokumente')
  expect(page.text).toContain('2 Biosignalaufnahmen : Herzfrequenz · P-001 · Studie, Eigenes Signal · P-001 · Studie')
  await page.leave()
})

it.each([[true, 1], [false, 0]])('says how a session lets go of an entry it still needs, and whom to ask without the right (%s)', async (waits, times) => {
  const examples = waits ? ['P-001 · Studie · 1. Ruhe'] : []
  fakeServer(api, () => ({
    can_delete: false, waits_for_sessions: waits, object: { label: 'Händigkeit' },
    blocked_by: [{ model: 'session', count: 1, examples, links: examples.map(() => '') }]
  }))
  const page = await mountPage(ConfirmDeleteModal, { isOpen: true, options: { previewUrl: 'metadata/definitions/1/delete-preview/' } })
  await pass()
  expect(page.text.includes('P-001 · Studie · 1. Ruhe')).toBe(waits)
  expect(page.text.split('wenn Sie sie abschließen, löschen oder ohne ihn neu beginnen').length - 1).toBe(times)
  expect(page.text.includes('Fragen Sie jemanden')).toBe(!waits)
  await page.leave()
})
