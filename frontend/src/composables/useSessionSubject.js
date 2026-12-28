import { onUnmounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { useGlobalModal } from '@/composables/useGlobalModal'
import api, { setAuthHandlers } from '@/services/api'

const HEADER = 'X-Session-Subject'

export function useSessionSubject ({ sessionId, inSubjectMode, reload }) {
  const { t } = useI18n()
  const { requireConfirmation } = useGlobalModal()
  const headers = api.defaults.headers.common

  const showSubject = (id) => {
    if (id) headers[HEADER] = `${sessionId}:${id}`
  }
  const goOnWith = async (id) => {
    await reload()
    showSubject(id)
  }
  const ask = ({ subject, identifier: name }) => requireConfirmation(() => goOnWith(subject), {
    title: t('views.runner.reassigned_title', { name }),
    message: `${inSubjectMode() ? t('views.runner.reassigned_call') : ''} ${t('views.runner.reassigned', { name })}`.trim(),
    hint: t('views.runner.reassigned_hint', { name }),
    confirmLabel: t('views.runner.reassigned_yes', { name })
  })

  setAuthHandlers({ onReassigned: ask })
  onUnmounted(() => {
    delete headers[HEADER]
    setAuthHandlers({ onReassigned: null })
  })
  return { showSubject }
}
