import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'

export function useFreeIdentifier () {
  const auth = useAuth()

  return async (suggestion) => {
    if (!auth.onlyOwn('subjects') && !auth.onlyOwnStudies('subjects')) return suggestion
    const quiet = { hideToast: true, silentErrors: true }
    return api.get('subjects/next-identifier/', { params: { like: suggestion }, ...quiet })
      .then(({ data }) => data.identifier, () => suggestion)
  }
}
