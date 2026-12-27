import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import api from '@/services/api'
import engineApi from '@/services/engineApi'
import { useAuth } from '@/composables/useAuth'
import DevicesView from '@/views/sessions/DevicesView.vue'
import { fakeBrowser, fakeEngine, fakeServer, fire, mountPage, offline, pass, restore, t } from '../mountPage.js'

const recorder = vi.hoisted(() => ({ startChecked: null }))
vi.mock('@/components/domain/signals/LslRecordingCard.vue', () => ({
  default: {
    inheritAttrs: false,
    setup (_props, { expose }) {
      expose({ phase: 'idle', ready: true, startChecked: () => recorder.startChecked() })
      return () => null
    }
  }
}))

let page, engine
beforeEach(async () => {
  vi.useFakeTimers()
  const browser = fakeBrowser()
  browser.stored.set('eeg.devices.pulse', '0').set('eeg.devices.lsl', '1')
  fakeEngine()
  recorder.startChecked = vi.fn(async () => true)
  useAuth().user.value = { id: 1, is_admin: true }
  engine = fakeServer(engineApi, () => ({ sources: [] }))
  fakeServer(api, ({ url }) => (url === 'sessions/' ? [{ id: 1, subject_identifier: 'P01' }, { id: 2, subject_identifier: 'P02' }] : []))
  page = await mountPage(DevicesView, {}, { path: '/sessions/devices?sessionId=1' })
  await pass(20)
})
afterEach(async () => {
  await page.leave()
  restore()
})

const startButton = () => page.node('record-start')
const choose = async (id) => {
  page.parts('BaseSearchSelect')[0].emit('update:modelValue', id)
  await pass()
}

it('a session that is only typed starts no recording: it would belong to nobody', async () => {
  expect(startButton().props.disabled).toBe(false)
  const field = page.node(node => node.props.id === 'devices-session')
  await fire(field, 'click')
  field.value = 'P02'
  await fire(field, 'input', { data: 'P02' })
  await pass()
  expect(startButton().props.disabled).toBe(true)
  expect(page.text).toContain(t('signals.say_undecided'))
  await choose(null)
  expect(startButton().props.disabled).toBe(false)
  await choose(2)
  await page.click(startButton())
  expect(recorder.startChecked).toHaveBeenCalledOnce()
})

it('nothing can be recorded while the engine does not answer and nothing arrives', async () => {
  engine.answer = () => { throw offline() }
  await pass(20000)
  expect(page.text).toContain(t('lsl.card.engine_unreachable'))
  expect(page.text).not.toContain(t('signals.empty_text'))
  expect(startButton().props.disabled).toBe(true)
})

it('asks the engine again after the language was changed: names of devices come from there', async () => {
  expect(engine.of('get sources')).toHaveLength(1)
  await page.speak('en')
  expect(engine.of('get sources')).toHaveLength(2)
})
