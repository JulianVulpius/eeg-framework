import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import api from '@/services/api'
import { useToast } from '@/composables/useToast'
import { downloadBlob } from '@/utils/systemSettings'
import { helpPackageFileName } from '@/utils/support'

const busy = ref(false)

export async function blobErrorText(error) {
  const data = error?.response?.data
  try {
    const text = data && typeof data.text === 'function' ? await data.text() : ''
    const parsed = text ? JSON.parse(text) : null
    return (parsed && (parsed.detail || parsed.error_code)) || ''
  } catch {
    return ''
  }
}

export function useHelpPackage() {
  const { t } = useI18n()
  const { showToast } = useToast()

  const download = async () => {
    if (busy.value) return
    busy.value = true
    try {
      const response = await api.get('admin/help-package/', { responseType: 'blob', hideToast: true, timeout: 180000 })
      downloadBlob(response.data, helpPackageFileName(response.headers?.['content-disposition']))
      showToast(t('support.help_package_done'), 'success')
    } catch (error) {
      const reason = await blobErrorText(error)
      showToast(t('support.help_package_failed') + (reason ? ` (${reason})` : ''), 'error')
    } finally {
      busy.value = false
    }
  }

  return { busy, download }
}
