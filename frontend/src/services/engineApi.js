import axios from 'axios'
import { ref } from 'vue'
import i18n, { askInLanguage } from '@/i18n'
import { engineBaseUrl } from '@/utils/system/network'

const baseURL = engineBaseUrl(import.meta.env.VITE_ENGINE_URL,
  typeof window !== 'undefined' ? window.location.hostname : '')
const wsURL = baseURL.replace(/^http/, 'ws') + 'ws'

export const HEARTRATE_URL = 'ws://localhost:8001/ws/heartrate'

const ACK_TIMEOUT_MS = 1000
const PING_INTERVAL_MS = 5000

const engineApi = axios.create({
  baseURL: baseURL,
  timeout: 5000,
  headers: {
    'Content-Type': 'application/json',
  }
})

engineApi.interceptors.request.use(askInLanguage)

export const engineConnection = ref('disconnected')
export const engineInfo = ref({ udpTarget: null, udp: null, lastRoundTripMs: null, lslMarkers: false })

let ws = null
let users = 0
let reconnectTimer = null
let reconnectDelay = 500
let pingTimer = null
let messageCounter = 0
const pendingAcks = new Map()

export const nowEpochMs = () => performance.timeOrigin + performance.now()

const resolvePending = (id, result) => {
  const pending = pendingAcks.get(id)
  if (!pending) return
  clearTimeout(pending.timer)
  pendingAcks.delete(id)
  pending.resolve({ ...pending.base, ...result })
}

const failAllPending = (reason) => {
  for (const id of [...pendingAcks.keys()]) {
    resolvePending(id, { acked: false, ok: false, error: reason })
  }
}

const handleMessage = (event) => {
  let message
  try { message = JSON.parse(event.data) } catch { return }

  if (message.type === 'ack') {
    const pending = pendingAcks.get(message.id)
    const roundTripMs = pending ? nowEpochMs() - pending.base.clientTs : null
    resolvePending(message.id, {
      acked: true,
      ok: !!message.ok,
      error: message.error || null,
      roundTripMs,
      engineWallNs: message.engine_wall_ns,
      udpSendUs: message.udp_send_us,
      udp: message.udp || null,
      lslTime: typeof message.lsl_time === 'number' ? message.lsl_time : null,
      logError: message.log_error || null
    })
  } else if (message.type === 'hello') {
    engineInfo.value = { ...engineInfo.value, udpTarget: message.udp_target, udp: message.udp || null, lslMarkers: !!message.lsl_markers }
  } else if (message.type === 'pong' && typeof message.client_ts === 'number') {
    engineInfo.value = { ...engineInfo.value, lastRoundTripMs: nowEpochMs() - message.client_ts }
  }
}

const startPing = () => {
  clearInterval(pingTimer)
  pingTimer = setInterval(() => {
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ type: 'ping', client_ts: nowEpochMs() }))
    }
  }, PING_INTERVAL_MS)
}

const scheduleReconnect = () => {
  clearTimeout(reconnectTimer)
  reconnectTimer = setTimeout(openEngineWS, reconnectDelay)
  reconnectDelay = Math.min(reconnectDelay * 2, 5000)
}

const openEngineWS = () => {
  if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) return ws

  engineConnection.value = 'connecting'
  const socket = new WebSocket(wsURL)
  ws = socket

  socket.onopen = () => {
    if (socket !== ws) return
    engineConnection.value = 'connected'
    reconnectDelay = 500
    startPing()
  }
  socket.onmessage = (event) => {
    if (socket === ws) handleMessage(event)
  }
  socket.onclose = () => {
    if (socket !== ws) return
    engineConnection.value = 'disconnected'
    clearInterval(pingTimer)
    failAllPending('engine connection closed')
    if (users > 0) scheduleReconnect()
  }
  socket.onerror = () => {}
  return socket
}

export const connectEngineWS = () => {
  users++
  return openEngineWS()
}

export const disconnectEngineWS = () => {
  users = Math.max(0, users - 1)
  if (users > 0) return
  clearTimeout(reconnectTimer)
  clearInterval(pingTimer)
  failAllPending('engine connection closed')
  if (ws) {
    const socket = ws
    ws = null
    socket.close()
  }
  engineConnection.value = 'disconnected'
}

export const sendWSTrigger = (trigger_value, description = '', extra = {}) => {
  const id = `${Date.now().toString(36)}-${(++messageCounter).toString(36)}`
  const clientTs = nowEpochMs()
  const base = { id, clientTs, sent: false, acked: false, ok: false, error: null, roundTripMs: null }

  if (!ws || ws.readyState !== WebSocket.OPEN) {
    return Promise.resolve({ ...base, error: 'engine not connected' })
  }

  ws.send(JSON.stringify({ type: 'trigger', id, trigger_value: String(trigger_value), description, client_ts: clientTs, ...extra }))
  base.sent = true

  return new Promise(resolve => {
    const timer = setTimeout(
      () => resolvePending(id, { acked: false, ok: false, error: `no confirmation within ${ACK_TIMEOUT_MS} ms` }),
      ACK_TIMEOUT_MS
    )
    pendingAcks.set(id, { resolve, timer, base })
  })
}

export const engineError = (error, fallback = '') => {
  const detail = error?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (detail?.errors) return Object.values(detail.errors).join(' · ')
  if (!error?.response) return fallback || i18n.global.t('lsl.card.engine_unreachable')
  return fallback || error.message
}

const dataOf = (response) => response.data

export const lslApi = {
  status: () => engineApi.get('lsl/status').then(dataOf),
  streams: (wait = 1) => engineApi.get('lsl/streams', { params: { wait }, timeout: 10000 }).then(dataOf),
  saveSettings: (settings) => engineApi.put('lsl/settings', settings).then(dataOf),
  preflight: () => engineApi.post('lsl/preflight', {}, { timeout: 15000 }).then(dataOf),
  startRecording: (payload) => engineApi.post('lsl/recording/start', payload, { timeout: 20000 }).then(dataOf),
  stopRecording: () => engineApi.post('lsl/recording/stop', {}, { timeout: 40000 }).then(dataOf),
  forgetRecording: () => engineApi.post('lsl/recording/forget', {}).then(dataOf),
  startLabRecorder: () => engineApi.post('lsl/labrecorder/start', {}, { timeout: 20000 }).then(dataOf),
  sources: () => engineApi.get('sources').then(dataOf),
  discover: (kind) => engineApi.get(`sources/${kind}/discover`, { timeout: 10000 }).then(dataOf),
  startSource: (kind, config) => engineApi.post(`sources/${kind}/start`, { config }, { timeout: 15000 }).then(dataOf),
  stopSource: (kind) => engineApi.post(`sources/${encodeURIComponent(kind)}/stop`, {}, { timeout: 10000 }).then(dataOf),
  newPairingCode: () => engineApi.post('sources/smartwatch/pairing', {}).then(dataOf)
}

export const applyEngineStatus = (status) => {
  if (!status?.udp) return
  engineInfo.value = { ...engineInfo.value, udpTarget: status.udp.target, udp: status.udp, lslMarkers: !!status.markers?.active }
}

export const bridgeUrl = (address) => `ws://${address}:${new URL(baseURL).port || '8001'}/ws/biomarker`

export const connectLive = (onMessage, onState = () => {}) => {
  let socket = null
  let closed = false
  let timer = null
  const open = () => {
    onState('connecting')
    socket = new WebSocket(baseURL.replace(/^http/, 'ws') + 'ws/live')
    socket.onopen = () => onState('connected')
    socket.onmessage = (event) => {
      try { onMessage(JSON.parse(event.data)) } catch {}
    }
    socket.onclose = () => {
      onState('disconnected')
      if (!closed) timer = setTimeout(open, 2000)
    }
    socket.onerror = () => {}
  }
  open()
  return {
    close() {
      closed = true
      clearTimeout(timer)
      if (socket) socket.close()
    }
  }
}

export default engineApi
