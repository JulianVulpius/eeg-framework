import { ref, computed } from 'vue'
import api from '@/services/api'
import { holdWindowWhile } from '@/composables/useUnsaved'
import i18n from '@/i18n'
import { failureMessage, isRefused } from '@/utils/apiErrors'
import { toTriggerEventPayload } from '@/utils/sessions/presentation'
import { wait } from '@/utils/values'

const QUIET = { hideToast: true, silentErrors: true }
const FLUSH_INTERVAL_MS = 3000
const FINAL_FLUSH_DELAY_MS = 1200
const FINAL_RETRY_DELAY_MS = 2000
const LATER_RETRY_DELAY_MS = 5000
const BATCH_SIZE = 500

const reasonOf = (error) => {
  const { key, params } = failureMessage(error)
  return i18n.global.t(key, params)
}

export function usePresentationRun(logs) {
  const runId = ref(null)
  const syncError = ref(null)
  const finishing = ref(false)
  const late = ref([])
  let accepting = false
  let sequence = 0
  let flushTimer = null
  let flushing = Promise.resolve()
  let finishPromise = Promise.resolve()

  const openOf = (entries) => entries.filter(entry => !entry.synced)
  const entriesOf = (id) => logs.value.filter(entry => entry.runId === id)

  const unsyncedCount = computed(() => (runId.value ? openOf(entriesOf(runId.value)).length : 0))
  const saving = computed(() => finishing.value || late.value.length > 0)
  holdWindowWhile(saving)

  const tagEntry = () => (runId.value && accepting
    ? { runId: runId.value, sequence: ++sequence, revision: 0, synced: false }
    : { runId: null, sequence: null, revision: 0, synced: true })

  const markChanged = (entry) => {
    if (entry.runId) { entry.revision++; entry.synced = false }
  }

  const send = (id, entriesNow) => {
    flushing = flushing.then(async () => {
      const entries = openOf(entriesNow())
      for (let start = 0; start < entries.length; start += BATCH_SIZE) {
        const batch = entries.slice(start, start + BATCH_SIZE)
        const revisions = batch.map(entry => entry.revision)
        try {
          await api.post(`presentation-runs/${id}/events/`, batch.map(toTriggerEventPayload), QUIET)
          batch.forEach((entry, i) => { if (entry.revision === revisions[i]) entry.synced = true })
          syncError.value = null
        } catch (error) {
          syncError.value = reasonOf(error)
          return isRefused(error)
        }
      }
      return false
    })
    return flushing
  }
  const flush = () => {
    const id = runId.value
    return id ? send(id, () => entriesOf(id).filter(entry => entry.status !== 'pending')) : flushing
  }

  const resetRun = async () => {
    await finishPromise
    clearInterval(flushTimer)
    runId.value = null
    accepting = false
    sequence = 0
    syncError.value = null
  }

  const startRun = async (payload) => {
    await resetRun()
    try {
      const response = await api.post('presentation-runs/', payload, QUIET)
      runId.value = response.data.id
      accepting = true
      flushTimer = setInterval(flush, FLUSH_INTERVAL_MS)
      return runId.value
    } catch (error) {
      syncError.value = reasonOf(error)
      return null
    }
  }

  const finishRun = (status) => {
    clearInterval(flushTimer)
    const id = runId.value
    if (!id || !accepting) return finishPromise
    accepting = false
    finishing.value = true
    const entries = entriesOf(id)
    flush()
    const closeRun = async () => {
      if (await send(id, () => entries)) return true
      if (openOf(entries).length) return false
      try {
        await api.post(`presentation-runs/${id}/finish/`, { status }, QUIET)
        syncError.value = null
        return true
      } catch (error) {
        syncError.value = reasonOf(error)
        return isRefused(error)
      }
    }
    const keepTrying = async () => {
      late.value = [...late.value, id]
      do await wait(LATER_RETRY_DELAY_MS)
      while (!await closeRun())
      late.value = late.value.filter(run => run !== id)
    }
    finishPromise = (async () => {
      await wait(FINAL_FLUSH_DELAY_MS)
      let closed = await closeRun()
      if (!closed) {
        await wait(FINAL_RETRY_DELAY_MS)
        closed = await closeRun()
      }
      if (!closed) keepTrying()
      finishing.value = false
    })()
    return finishPromise
  }

  return {
    runId, syncError, unsyncedCount, finishing, saving,
    tagEntry, markChanged, flush, startRun, finishRun, resetRun
  }
}
