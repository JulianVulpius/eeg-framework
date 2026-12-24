import api, { reportApiError } from '@/services/api'
import { useGlobalModal } from '@/composables/useGlobalModal'

export function useDelete (resource, reload) {
  const { requireConfirmation } = useGlobalModal()

  const confirmAndDelete = (id) => {
    const url = `${typeof resource === 'function' ? resource() : resource}/${id}`
    requireConfirmation(async () => {
      try {
        await api.delete(`${url}/`)
        reload()
      } catch (error) { reportApiError(error) }
    }, { previewUrl: `${url}/delete-preview/` })
  }

  return { confirmAndDelete }
}
