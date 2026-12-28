import { computed, onMounted, onUnmounted, reactive, ref, shallowRef } from 'vue'
import { connectLive, HEARTRATE_URL } from '@/services/engineApi'
import { PULSE_KIND, sampleKind, sampleValue } from '@/utils/signals/biosignal'
import { createLiveBuffer } from '@/utils/signals/lsl'
import { addPoint } from '@/utils/signals/pulse'

const LIVE_MS = 10000
const RECONNECT_MS = 2000
const RELAYED_SOURCE = 'smartwatch'
const FRESH_S = 2

export const isPulseStream = (stream) => stream?.modality === PULSE_KIND && stream.key !== RELAYED_SOURCE

const watchSenders = () => {
  const heardAt = new Map()
  let last = null
  return (sender, at) => {
    const takesTurns = sender !== last && at - (heardAt.get(sender) ?? -Infinity) < LIVE_MS
    heardAt.set(sender, at)
    last = sender
    return takesTurns
  }
}

export function useLiveSignals ({ withValues = true, withStreams = true, onValue = () => {}, onPayload = () => {} } = {}) {
  const values = reactive({})
  const seen = reactive({})
  const mixed = reactive({})
  const senders = {}
  const history = {}
  const streams = shallowRef([])
  const buffers = {}
  const ticks = reactive({})
  const qualities = reactive({})
  const now = ref(Date.now())
  let hub = null
  let live = null
  let reconnect = null
  let clock = null
  let closed = false

  const kinds = computed(() => Object.keys(values))
  const isRecent = (time) => now.value - (time || 0) < LIVE_MS
  const isLive = (kind) => isRecent(seen[kind])
  const isMixed = (kind) => isRecent(mixed[kind])
  const otherStreams = computed(() => streams.value.filter(stream => stream.modality !== PULSE_KIND))

  const take = (payload) => {
    const value = sampleValue(payload)
    if (value === null) return
    const kind = sampleKind(payload)
    const at = Date.now()
    values[kind] = value
    seen[kind] = at
    senders[kind] ??= watchSenders()
    if (senders[kind](payload.sender ?? payload.source, at)) mixed[kind] = at
    if (at > now.value) now.value = at
    history[kind] = addPoint(history[kind] || [], { t: at, v: value })
    onValue(payload, value, kind)
  }

  const connectHub = () => {
    hub = new WebSocket(HEARTRATE_URL)
    hub.onmessage = (event) => {
      let payload
      try { payload = JSON.parse(event.data) } catch { return }
      onPayload(payload)
      if (payload.action !== 'session_start') take(payload)
    }
    hub.onclose = () => { if (!closed) reconnect = setTimeout(connectHub, RECONNECT_MS) }
  }

  const onLive = (message) => {
    if (message.meta) {
      for (const stream of message.meta) if (!buffers[stream.key]) buffers[stream.key] = createLiveBuffer()
      streams.value = message.meta
    }
    for (const [key, chunk] of Object.entries(message.streams || {})) {
      if (!buffers[key]) buffers[key] = createLiveBuffer()
      buffers[key].push(chunk)
      if (chunk.quality) qualities[key] = chunk.quality
      ticks[key] = (ticks[key] || 0) + 1
      if (!withValues || !isPulseStream(streams.value.find(stream => stream.key === key))) continue
      const newest = chunk.t[chunk.t.length - 1]
      chunk.t.forEach((time, i) => {
        if (newest - time <= FRESH_S) take({ bpm: chunk.max[i]?.[0], source: key })
      })
    }
  }

  onMounted(() => {
    if (withValues) connectHub()
    if (withStreams) live = connectLive(onLive)
    clock = setInterval(() => { now.value = Date.now() }, 1000)
  })
  onUnmounted(() => {
    closed = true
    clearInterval(clock)
    clearTimeout(reconnect)
    if (hub) { hub.onclose = null; hub.close() }
    if (live) live.close()
  })

  return { values, kinds, history, isLive, isMixed, streams, otherStreams, buffers, ticks, qualities, now, take }
}
