import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import { useToast } from '@/composables/useToast'

export function useCopy (resource, reload) {
  const { t } = useI18n()
  const { showToast } = useToast()
  const copyingId = ref(null)

  const copyRecord = async (item, body = null) => {
    if (!item || copyingId.value !== null) return null
    copyingId.value = item.id
    try {
      const response = await api.post(`${resource}/${item.id}/copy/`, body, { hideToast: true })
      showToast(t('copies.done', { name: response.data.name }), 'success')
      if (reload) await reload()
      return response.data
    } catch (error) {
      reportApiError(error)
      return null
    } finally {
      copyingId.value = null
    }
  }

  return { copyRecord, copyingId }
}
