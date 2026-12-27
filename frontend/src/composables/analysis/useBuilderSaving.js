import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { onBeforeRouteLeave, useRouter } from 'vue-router'
import { useSaveQueue } from '@/composables/useSaveQueue'
import { useToast } from '@/composables/useToast'
import { holdWindowWhile, useUnsaved } from '@/composables/useUnsaved'
import api, { reportApiError } from '@/services/api'

const WAIT_MS = 700

export function useBuilderSaving ({ recipe, name, description, steps, pictures }) {
  const { t } = useI18n()
  const router = useRouter()
  const { showToast } = useToast()
  const { enqueue } = useSaveQueue(reportApiError)
  const saveState = ref('saved')
  let stored = ''
  let timer = null

  const contents = () => ({
    name: name.value.trim() || t('builder.name_default'),
    description: description.value,
    event: steps.value[0]?.event ? Number(steps.value[0].event) : null,
    steps: steps.value
  })
  const isStored = () => JSON.stringify(contents()) === stored
  const address = () => `analysis/recipes/${recipe.value.id}/`

  const send = async () => {
    if (!recipe.value?.mine) return
    if (isStored()) {
      saveState.value = 'saved'
      return
    }
    const body = contents()
    const text = JSON.stringify(body)
    saveState.value = 'saving'
    try {
      await api.patch(address(), body, { hideToast: true })
      stored = text
      saveState.value = isStored() ? 'saved' : 'unsaved'
    } catch (error) {
      saveState.value = 'failed'
      throw error
    }
  }
  const save = () => {
    clearTimeout(timer)
    return enqueue(send)
  }

  watch([name, description, steps], () => {
    if (!recipe.value) return
    if (!recipe.value.mine) {
      saveState.value = 'readonly'
      return
    }
    saveState.value = isStored() ? 'saved' : 'unsaved'
    clearTimeout(timer)
    timer = setTimeout(save, WAIT_MS)
  }, { deep: true })

  holdWindowWhile(computed(() => ['unsaved', 'saving'].includes(saveState.value)))
  useUnsaved(() => saveState.value === 'failed', { save })
  onBeforeRouteLeave(async () => { if (['unsaved', 'failed'].includes(saveState.value)) await save() })
  onBeforeUnmount(() => { if (saveState.value === 'unsaved') save() })

  const loaded = () => {
    stored = JSON.stringify(contents())
    saveState.value = recipe.value.mine ? 'saved' : 'readonly'
  }

  const keepPictures = (step, found) => {
    const kept = { ...pictures.value, [step.id]: found }
    if (!found?.length) delete kept[step.id]
    pictures.value = kept
    if (!recipe.value?.mine) return
    const [url, body] = [address(), { pictures: pictures.value }]
    enqueue(() => api.patch(url, body, { timeout: 0, hideToast: true }))
  }

  const saveCopy = async () => {
    try {
      const copy = { ...contents(), pictures: pictures.value, name: t('builder.copy_name', { name: name.value }).slice(0, 200) }
      const { data } = await api.post('analysis/recipes/', copy, { hideToast: true })
      showToast(t('builder.copied'), 'success')
      router.push(`/sessions/analysis/builder/${data.id}`)
    } catch (error) {
      reportApiError(error)
    }
  }

  return { saveState, loaded, keepPictures, saveCopy }
}
