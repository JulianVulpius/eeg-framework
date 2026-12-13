import { computed } from 'vue'
import { theme } from '@/composables/useTheme'
import { chartColours } from '@/utils/chartTheme'

export function useChartColours () {
  return computed(() => {
    theme.value
    return chartColours()
  })
}
