import { beforeEach, describe, expect, it, vi } from 'vitest'

const calls = vi.hoisted(() => ({ asked: [], deleted: [], told: [], answer: null }))
vi.mock('@/services/api', () => ({
  default: { delete: async (url) => { calls.deleted.push(url); if (calls.answer) throw calls.answer } },
  reportApiError: (error) => calls.told.push(error.message)
}))
vi.mock('@/composables/useGlobalModal', () => ({
  useGlobalModal: () => ({ requireConfirmation: (action, options) => calls.asked.push({ action, options }) })
}))
const { useDelete } = await import('@/composables/useDelete')

describe('deleting an entry of a list', () => {
  const reload = vi.fn()
  beforeEach(() => {
    Object.assign(calls, { asked: [], deleted: [], told: [], answer: null })
    reload.mockClear()
  })

  it('asks first, with the preview of this entry, and loads the list again', async () => {
    useDelete('pages', reload).confirmAndDelete(7)
    expect([calls.asked[0].options, calls.deleted]).toEqual([{ previewUrl: 'pages/7/delete-preview/' }, []])
    await calls.asked[0].action()
    expect([calls.deleted, calls.told]).toEqual([['pages/7/'], []])
    expect(reload).toHaveBeenCalledTimes(1)
  })

  it('tells why an entry stays and keeps the list', async () => {
    calls.answer = new Error('Wird noch verwendet')
    useDelete('pages', reload).confirmAndDelete(7)
    await calls.asked[0].action()
    expect(calls.told).toEqual(['Wird noch verwendet'])
    expect(reload).not.toHaveBeenCalled()
  })

  it('follows a page that shows another table under the same address', async () => {
    let table = 'category/stimulus'
    const { confirmAndDelete } = useDelete(() => table, reload)
    table = 'category/event'
    confirmAndDelete(3)
    await calls.asked[0].action()
    expect([calls.asked[0].options.previewUrl, calls.deleted]).toEqual(['category/event/3/delete-preview/', ['category/event/3/']])
  })
})
