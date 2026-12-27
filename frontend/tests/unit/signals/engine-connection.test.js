import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import engineApi, { connectEngineWS, disconnectEngineWS, engineConnection, engineError, lslApi, sendWSTrigger } from '@/services/engineApi'
import i18n from '@/i18n'
import { fakeEngine, pass, restore } from '../mountPage.js'

let engine
beforeEach(async () => {
  vi.useFakeTimers()
  engine = fakeEngine()
  connectEngineWS()
  await pass(10)
})
afterEach(() => {
  for (let i = 0; i < 3; i++) disconnectEngineWS()
  restore()
})

it('the engine is asked in the language of the app', async () => {
  const asked = []
  const before = [engineApi.defaults.adapter, i18n.global.locale.value]
  engineApi.defaults.adapter = async (config) => {
    asked.push(config.headers['Accept-Language'])
    throw new Error('off')
  }
  for (const language of ['de', 'en']) {
    i18n.global.locale.value = language
    const problem = await lslApi.sources().catch(error => error)
    expect(engineError(problem)).toBe(i18n.global.t('lsl.card.engine_unreachable'))
  }
  ;[engineApi.defaults.adapter, i18n.global.locale.value] = before
  expect(asked).toEqual(['de', 'en'])
})

describe('the connection to the engine is shared', () => {
  it('and stays open until its last user is gone', async () => {
    connectEngineWS()
    expect(engine.sockets).toHaveLength(1)
    disconnectEngineWS()
    await pass(10)
    expect(engineConnection.value).toBe('connected')
    expect((await Promise.all([sendWSTrigger('7', 'still here'), pass(10)]))[0]).toMatchObject({ ok: true, sent: true, acked: true })
    disconnectEngineWS()
    await pass(60000)
    expect(engineConnection.value).toBe('disconnected')
    expect([engine.sockets.length, engine.to('/ws').length]).toEqual([1, 0])
  })

  it('one goodbye too many does not close it for the next user', async () => {
    disconnectEngineWS()
    disconnectEngineWS()
    connectEngineWS()
    await pass(10)
    connectEngineWS()
    disconnectEngineWS()
    expect(engineConnection.value).toBe('connected')
  })

  it('and comes back by itself after a loss, with the open marker told as unconfirmed', async () => {
    engine.reply = () => null
    const lost = sendWSTrigger('7', 'lost')
    await pass(100)
    engine.drop()
    await pass(100)
    expect(await lost).toMatchObject({ sent: true, acked: false, ok: false, error: 'engine connection closed' })
    expect(await sendWSTrigger('8', 'offline')).toMatchObject({ sent: false, ok: false })
    engine.up = true
    await pass(10000)
    expect(engineConnection.value).toBe('connected')
  })

  it('a marker without an answer is unconfirmed after a second', async () => {
    engine.reply = () => null
    const waiting = sendWSTrigger('7', 'silence')
    await pass(1000)
    expect(await waiting).toMatchObject({ sent: true, acked: false, ok: false })
  })
})
