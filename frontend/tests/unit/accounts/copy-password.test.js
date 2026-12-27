import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { useAuth } from '@/composables/useAuth'
import StartPasswordBox from '@/components/accounts/StartPasswordBox.vue'
import { copyText } from '@/utils/files/clipboard'
import { fakeBrowser, mountPage, restore, t } from '../mountPage.js'

vi.mock('@/utils/files/clipboard', () => ({ copyText: vi.fn() }))

let page
beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  useAuth().user.value = { id: 1, app_url: 'http://10.0.0.5:8000' }
})
afterEach(async () => {
  await page.leave()
  restore()
})

it.each([[true, 'admin.copied'], [false, 'admin.copy']])('copies the start password on a page without https as well (%s)', async (works, label) => {
  copyText.mockResolvedValue(works)
  page = await mountPage(StartPasswordBox, { username: 'anna', password: 'Start-123' })
  await page.click(t('admin.copy'))
  expect(copyText).toHaveBeenLastCalledWith('Start-123')
  expect(page.button(t(label))).toBeTruthy()
})
