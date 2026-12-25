import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import api from '@/services/api'
import { useToast } from '@/composables/useToast'
import { downloadBlob } from '@/utils/files/files'
import { helpPackageFileName } from '@/utils/system/support'

const busy = ref(false)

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
      const { detail, error_code: code } = error.response?.data || {}
      const reason = detail || code || ''
      showToast(t('support.help_package_failed') + (reason ? ` (${reason})` : ''), 'error')
    } finally {
      busy.value = false
    }
  }

  return { busy, download }
}
