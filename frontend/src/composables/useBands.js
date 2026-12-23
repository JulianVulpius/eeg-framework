import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import api from '@/services/api'
import { BANDS, bandList, bandName, bandRange } from '@/utils/eegBands'

const bands = ref(BANDS)
const custom = ref(false)
const wanted = ref(false)
const leftOut = ref([])

export function useBands () {
  const { t } = useI18n()

  const loadBands = async (url = 'analysis/bands/') => {
    try {
      const { data } = await api.get(url, { hideToast: true })
      bands.value = data.custom ? bandList(data) : BANDS
      custom.value = Boolean(data.custom)
      wanted.value = Boolean(data.wanted)
      leftOut.value = Array.isArray(data.left_out) ? data.left_out : []
    } catch {
      bands.value = BANDS
      custom.value = false
    }
    return bands.value
  }
  const label = (band) => bandName(band, t)
  const labelWithRange = (band) => `${label(band)} (${bandRange(band, t)})`
  const validKey = (key) => (bands.value.some(band => band.key === key) ? key
    : bands.value.some(band => band.key === 'alpha') ? 'alpha' : bands.value[0]?.key || 'alpha')

  return { bands, custom, wanted, leftOut, loadBands, label, labelWithRange, validKey }
}
