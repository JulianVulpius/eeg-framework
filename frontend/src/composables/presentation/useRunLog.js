import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useFormatters } from '@/composables/useFormatters'
import { engineInfo, nowEpochMs } from '@/services/engineApi'
import { fileStamp } from '@/utils/dates'
import { downloadText } from '@/utils/files/files'
import { buildLogCsv, buildLogTxt, formatClock, triggerStatusText } from '@/utils/sessions/presentation'

export const rightNow = () => ({ epochMs: nowEpochMs(), perf: performance.now() })

export function useRunLog ({ logs, clock, tagEntry, playlistName }) {
  const { t } = useI18n()
  const { formatDuration } = useFormatters()
  const exported = ref(0)
  const hasOnlyHere = computed(() => logs.value.length > exported.value)

  const add = (message, isWarning = false, extra = {}, { epochMs, perf } = rightNow()) => {
    logs.value.unshift({
      time: formatClock(epochMs),
      iso: new Date(epochMs).toISOString(),
      runElapsedS: clock.secondsSinceStart(perf),
      sessionDur: formatDuration(clock.seconds.value),
      msg: message, isWarning,
      kind: 'event', code: null, status: null, roundTripMs: null, engineWallNs: null, lslTime: null, error: null,
      ...tagEntry(),
      ...extra
    })
    return logs.value[0]
  }
  const clear = () => {
    logs.value = []
    exported.value = 0
  }

  const nameForFile = () => playlistName.value || t('common.unknown')
  const save = (text, ending, type) => {
    if (!logs.value.length) return
    downloadText(text(), `EEG_Log_${fileStamp()}_${nameForFile().replace(/\s+/g, '_')}.${ending}`, type)
    exported.value = logs.value.length
  }
  const exportTxt = () => save(() => buildLogTxt(logs.value, {
    playlistName: nameForFile(), udpTarget: engineInfo.value.udpTarget, statusText: entry => triggerStatusText(entry, t)
  }), 'txt', 'text/plain')
  const exportCsv = () => save(() => buildLogCsv(logs.value), 'csv', 'text/csv')

  return { add, clear, exportTxt, exportCsv, hasOnlyHere }
}
