import { ref, computed } from 'vue'
import api from '@/services/api'
import { toTriggerEventPayload } from '@/utils/presentation'

const QUIET = { hideToast: true, silentErrors: true }
const FLUSH_INTERVAL_MS = 3000
const FINAL_FLUSH_DELAY_MS = 1200
const FINAL_RETRY_DELAY_MS = 2000
const BATCH_SIZE = 500

export function usePresentationRun(logs) {
  const runId = ref(null)
  const syncError = ref(null)
  const finishing = ref(false)
  let accepting = false
  let sequence = 0
  let flushTimer = null
  let flushing = Promise.resolve()
  let finishPromise = Promise.resolve()

  const unsyncedCount = computed(() =>
    runId.value ? logs.value.filter(l => l.runId === runId.value && !l.synced).length : 0
  )

  const tagEntry = () => (runId.value && accepting
    ? { runId: runId.value, sequence: ++sequence, revision: 0, synced: false }
    : { runId: null, sequence: null, revision: 0, synced: true })

  const markChanged = (entry) => {
    if (entry.runId) { entry.revision++; entry.synced = false }
  }

  const flush = (id = runId.value, includePending = false) => {
    flushing = flushing.then(async () => {
      if (!id) return
      const entries = logs.value.filter(l => l.runId === id && !l.synced && (includePending || l.status !== 'pending'))
      for (let start = 0; start < entries.length; start += BATCH_SIZE) {
        const batch = entries.slice(start, start + BATCH_SIZE)
        const revisions = batch.map(e => e.revision)
        try {
          await api.post(`presentation-runs/${id}/events/`, batch.map(toTriggerEventPayload), QUIET)
          batch.forEach((e, i) => { if (e.revision === revisions[i]) e.synced = true })
          syncError.value = null
        } catch (error) {
          syncError.value = error?.message || 'save failed'
          return
        }
      }
    })
    return flushing
  }

  const waitForFinish = () => finishPromise

  const startRun = async (payload) => {
    await finishPromise
    clearInterval(flushTimer)
    runId.value = null
    accepting = false
    sequence = 0
    syncError.value = null
    try {
      const response = await api.post('presentation-runs/', payload, QUIET)
      runId.value = response.data.id
      accepting = true
      flushTimer = setInterval(() => flush(runId.value, false), FLUSH_INTERVAL_MS)
      return runId.value
    } catch (error) {
      syncError.value = error?.message || 'run could not be created'
      return null
    }
  }

  const finishRun = (status) => {
    clearInterval(flushTimer)
    const id = runId.value
    if (!id || !accepting) return finishPromise
    accepting = false
    finishing.value = true
    const hasUnsynced = () => logs.value.some(l => l.runId === id && !l.synced)
    finishPromise = (async () => {
      try {
        await new Promise(resolve => setTimeout(resolve, FINAL_FLUSH_DELAY_MS))
        await flush(id, true)
        if (hasUnsynced()) {
          await new Promise(resolve => setTimeout(resolve, FINAL_RETRY_DELAY_MS))
          await flush(id, true)
        }
        try {
          await api.post(`presentation-runs/${id}/finish/`, { status }, QUIET)
        } catch (error) {
          syncError.value = error?.message || 'run could not be closed'
        }
      } finally {
        finishing.value = false
      }
    })()
    return finishPromise
  }

  const resetRun = async () => {
    await finishPromise
    clearInterval(flushTimer)
    runId.value = null
    accepting = false
    sequence = 0
    syncError.value = null
  }

  return {
    runId, syncError, unsyncedCount, finishing,
    tagEntry, markChanged, flush, startRun, finishRun, waitForFinish, resetRun
  }
}
