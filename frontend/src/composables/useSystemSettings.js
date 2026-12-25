import { computed, onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useToast } from '@/composables/useToast'
import { useDraft } from '@/composables/useUnsaved'
import { validateSettings } from '@/utils/system/systemSettings'

export function useSystemSettings (fields) {
  const { t } = useI18n()
  const auth = useAuth()
  const { showToast } = useToast()

  const canEdit = computed(() => auth.can('settings', 'edit'))
  const data = ref(null)
  const form = ref(null)
  const loading = ref(true)
  const saving = ref(false)
  const errors = reactive({})
  const clearErrors = () => Object.keys(errors).forEach(key => delete errors[key])

  const { dirty, reset: undo, sent, receive } = useDraft(() => form.value, { save: () => save(), apply: value => { form.value = value } })

  const take = (answer, before) => {
    data.value = answer
    receive(Object.fromEntries(fields.map(key => [key, answer[key]])), before)
  }

  const reset = () => {
    clearErrors()
    undo()
  }

  const load = async () => {
    loading.value = true
    try {
      take((await api.get('admin/settings/')).data)
    } catch (error) {
      reportApiError(error)
    } finally {
      loading.value = false
    }
  }

  const save = async () => {
    clearErrors()
    const problems = validateSettings(form.value, t)
    if (Object.keys(problems).length) {
      Object.assign(errors, problems)
      return
    }
    saving.value = true
    const before = sent()
    try {
      take((await api.put('admin/settings/', form.value, { hideToast: true })).data, before)
      showToast(t('settings.saved'), 'success')
      await auth.refresh()
    } catch (error) {
      const answer = error.response?.data
      if (error.response?.status === 400 && answer && typeof answer === 'object') {
        for (const [key, value] of Object.entries(answer)) {
          const first = value && typeof value === 'object' && !Array.isArray(value) ? Object.values(value)[0] : value
          errors[key] = Array.isArray(first) ? first[0] : String(first)
        }
      } else {
        reportApiError(error)
      }
    } finally {
      saving.value = false
    }
  }

  onMounted(load)
  return { data, form, errors, canEdit, loading, saving, dirty, save, reset, load }
}
