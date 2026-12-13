import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { setToastPreferences, useToast } from '@/composables/useToast'

describe('toast deduplication', () => {
  beforeEach(() => { vi.useFakeTimers() })
  afterEach(() => {
    const { toasts, removeToast } = useToast()
    ;[...toasts.value].forEach(t => removeToast(t.id))
    setToastPreferences(null)
    vi.useRealTimers()
  })

  it('counts repeated messages instead of stacking them', () => {
    const { toasts, showToast } = useToast()
    showToast('Saved', 'success')
    showToast('Saved', 'success')
    showToast('Saved', 'success')
    expect(toasts.value.length).toBe(1)
    expect(toasts.value[0].count).toBe(3)
  })

  it('keeps different messages apart and removes them after their time (iteration 29: 4.5 s by default)', () => {
    const { toasts, showToast } = useToast()
    showToast('Saved', 'success')
    showToast('Deleted', 'deleted')
    expect(toasts.value.length).toBe(2)
    vi.advanceTimersByTime(4400)
    expect(toasts.value.length).toBe(2)
    vi.advanceTimersByTime(200)
    expect(toasts.value.length).toBe(0)
  })

  it('errors stay longer than "saved", and the account chooses how long (iteration 29)', () => {
    const { toasts, showToast } = useToast()
    showToast('Something failed', 'error')
    vi.advanceTimersByTime(4600)
    expect(toasts.value.length).toBe(1)
    vi.advanceTimersByTime(2700)
    expect(toasts.value.length).toBe(0)
    setToastPreferences({ toast_duration: 'short' })
    showToast('Saved', 'success')
    vi.advanceTimersByTime(2600)
    expect(toasts.value.length).toBe(0)
  })

  it('a message under the mouse stays; at most four at once; unknown types become "info" (iteration 29)', () => {
    const { toasts, showToast, pauseToast, resumeToast } = useToast()
    showToast('Read me', 'success')
    const id = toasts.value[0].id
    vi.advanceTimersByTime(2000)
    pauseToast(id)
    vi.advanceTimersByTime(20000)
    expect(toasts.value.length).toBe(1)
    resumeToast(id)
    vi.advanceTimersByTime(2600)
    expect(toasts.value.length).toBe(0)
    for (const text of ['a', 'b', 'c', 'd', 'e']) showToast(text, 'strange')
    expect(toasts.value.map(t => t.message)).toEqual(['b', 'c', 'd', 'e'])
    expect(toasts.value[0].type).toBe('info')
  })
})
