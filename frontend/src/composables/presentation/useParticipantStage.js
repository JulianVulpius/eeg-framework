import { useI18n } from 'vue-i18n'
import { useStageWindow } from '@/composables/presentation/useStageWindow'

export function useParticipantStage ({ home, host, media, isRunning, isPaused, warn, onKeydown }) {
  const { t } = useI18n()

  const continueAt = (player, seconds) => {
    const resume = () => {
      player.currentTime = seconds
      if (!isPaused.value) player.play()?.catch(() => {})
    }
    if (player.readyState >= 1 && player.currentTime > 0) resume()
    else player.addEventListener('loadedmetadata', resume, { once: true })
  }

  const participant = useStageWindow({
    home,
    host,
    title: () => t('views.session_control.participant'),
    onKeydown,
    beforeMove: () => (isRunning.value ? media()?.currentTime ?? null : null),
    afterMove: (seconds) => { if (seconds !== null && media()) continueAt(media(), seconds) },
    onLost: () => { if (isRunning.value) warn('log_participant_closed') },
    onHidden: (hidden) => { if (hidden && isRunning.value) warn('log_participant_hidden') }
  })
  const toggle = () => (participant.isOpen.value ? participant.close() : participant.open())

  return { ...participant, toggle }
}
