import { computed, ref, watch } from 'vue'
import { emptyFlow, flowOf, isSameFlow } from '@/utils/sessions/presentationFlow'

export function usePresentationFlow (planned) {
  const flow = ref(emptyFlow())
  const isOpen = ref(false)
  const plannedFlow = computed(() => planned.current.value?.flow || null)
  const differs = computed(() => !!plannedFlow.value && !isSameFlow(plannedFlow.value, flow.value))
  const hasTransitions = computed(() => flow.value.autoTransition && !flow.value.blackscreen)

  const takePlanned = () => {
    flow.value = flowOf(plannedFlow.value)
    isOpen.value = false
  }
  watch(plannedFlow, (now, before) => { if (now || before) takePlanned() })

  return { flow, isOpen, plannedFlow, differs, hasTransitions, takePlanned }
}
