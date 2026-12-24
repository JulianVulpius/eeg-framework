import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import { useToast } from '@/composables/useToast'

export function useCopy (resource, reload) {
  const { t } = useI18n()
  const { showToast } = useToast()
  let copying = false

  const copyRecord = async (item, body = null) => {
    if (!item || copying) return null
    copying = true
    try {
      const response = await api.post(`${resource}/${item.id}/copy/`, body, { hideToast: true })
      showToast(t('copies.done', { name: response.data.name }), 'success')
      if (reload) await reload()
      return response.data
    } catch (error) {
      reportApiError(error)
      return null
    } finally {
      copying = false
    }
  }

  return { copyRecord }
}
