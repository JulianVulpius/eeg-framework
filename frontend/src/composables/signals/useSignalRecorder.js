import { computed, onUnmounted, reactive, ref, watch } from 'vue'
import api from '@/services/api'
import { nowEpochMs } from '@/services/engineApi'
import { holdAwake, releaseAwake } from '@/composables/useIdleLogout'
import { holdWindowWhile } from '@/composables/useUnsaved'
import { isRefused } from '@/utils/apiErrors'
import { wait } from '@/utils/values'
import { createSampleBuffer, deviceSeconds, MAX_BATCH } from '@/utils/signals/biosignal'

const FLUSH_MS = 5000
const QUIET = { hideToast: true, silentErrors: true }
const markerTime = () => new Date(nowEpochMs()).toISOString()

export function useSignalRecorder(awakeKey = 'biosignal') {
  const recording = reactive({ streamId: null, startedAt: null, elapsed: 0, saved: 0, pending: 0, dropped: 0, sendError: false })
  const isRecording = computed(() => recording.streamId !== null)
  const busy = ref(false)
  let buffer = createSampleBuffer()
  let flushTimer = null
  let tickTimer = null
  let flushing = null
  let refused = false

  watch(isRecording, (on) => (on ? holdAwake(awakeKey) : releaseAwake(awakeKey)))
  holdWindowWhile(isRecording)

  const startTimers = () => {
    flushTimer = setInterval(flush, FLUSH_MS)
    tickTimer = setInterval(() => { recording.elapsed = (nowEpochMs() - recording.startedAt) / 1000 }, 1000)
  }
  const stopTimers = () => {
    clearInterval(flushTimer)
    clearInterval(tickTimer)
  }

  const flush = async () => {
    if (flushing) return flushing
    if (!recording.streamId || buffer.size === 0) return
    const streamId = recording.streamId
    flushing = (async () => {
      while (buffer.size > 0) {
        const batch = buffer.take(MAX_BATCH)
        try {
          await api.post(`biosignal-streams/${streamId}/samples/`, batch, QUIET)
          recording.saved += batch.length
          recording.sendError = false
        } catch (error) {
          refused = isRefused(error)
          buffer.putBack(batch)
          recording.sendError = true
          break
        }
      }
      recording.pending = buffer.size
      recording.dropped = buffer.dropped
    })()
    try { await flushing } finally { flushing = null }
  }

  const add = (payload, value) => {
    if (!isRecording.value) return
    const sample = { timestamp: markerTime(), value }
    const deviceTime = deviceSeconds(payload)
    if (deviceTime !== null) sample.device_timestamp = deviceTime
    buffer.add(sample)
    recording.pending = buffer.size
    recording.dropped = buffer.dropped
    if (buffer.size >= MAX_BATCH) flush()
  }

  const start = async (payload) => {
    busy.value = true
    try {
      const response = await api.post('biosignal-streams/', { ...payload, started_at: markerTime() })
      buffer = createSampleBuffer()
      refused = false
      Object.assign(recording, {
        streamId: response.data.id, startedAt: nowEpochMs(), elapsed: 0, saved: 0, pending: 0, dropped: 0, sendError: false
      })
      startTimers()
      return response.data
    } finally {
      busy.value = false
    }
  }

  const stop = async (config = { hideToast: true }) => {
    busy.value = true
    stopTimers()
    try {
      await flush()
      if (buffer.size > 0) {
        startTimers()
        return { stopped: false, saved: recording.saved }
      }
      try {
        await api.post(`biosignal-streams/${recording.streamId}/stop/`, null, config)
      } catch (error) {
        startTimers()
        throw error
      }
      const saved = recording.saved
      recording.streamId = null
      return { stopped: true, saved }
    } finally {
      busy.value = false
    }
  }

  const tryToStop = async () => {
    await stop(QUIET).catch((error) => { refused = isRefused(error) })
    if (refused) recording.streamId = null
  }
  onUnmounted(async () => {
    releaseAwake(awakeKey)
    while (isRecording.value) {
      await tryToStop()
      if (isRecording.value) await wait(FLUSH_MS)
    }
    stopTimers()
  })

  return { recording, isRecording, busy, add, start, stop, flush }
}
