import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useToast } from '@/composables/useToast'
import { addonIn } from '@/addons/inLanguage'
import { ADDON_TASKS } from '@/addons/tasks/index.js'
import { checkAddon } from '@/utils/addons/addons'
import { taskAdded, taskComponentName } from '@/utils/studies/templates'

const QUIET = { hideToast: true, silentErrors: true }

export function useTemplates () {
  const { t, locale } = useI18n()
  const { showToast } = useToast()
  const auth = useAuth()
  const language = () => (locale.value === 'en' ? 'en' : 'de')

  const packs = ref([])
  const experiments = ref([])
  const components = ref([])
  const addonType = ref(null)
  const loading = ref(false)
  const loadFailed = ref(false)
  const busy = ref(false)

  const taskTitle = (key, lang) => t(`templates.tasks.${key}.title`, {}, { locale: lang })
  const canAddTasks = computed(() => auth.can('studies', 'edit'))
  const tasks = computed(() => ADDON_TASKS.map(task => ({
    ...task,
    title: t(`templates.tasks.${task.key}.title`),
    codes: (checkAddon(task.code).manifest?.triggers || []).map(trigger => trigger.code).join(', '),
    added: taskAdded({ de: taskTitle(task.key, 'de'), en: taskTitle(task.key, 'en') }, components.value)
  })))
  const shownExperiments = computed(() => experiments.value.map(experiment => ({
    ...experiment,
    taskTitles: (experiment.tasks || []).map(key => t(`templates.tasks.${key}.title`)).join(', ')
  })))

  const loadPacks = async () => {
    loading.value = true
    loadFailed.value = false
    try {
      packs.value = (await api.get('templates/', QUIET)).data
    } catch {
      loadFailed.value = true
    } finally {
      loading.value = false
    }
  }
  const loadTasks = async () => {
    try {
      const [componentRes, typeRes] = await Promise.all([api.get('components/', QUIET), api.get('component-types/', QUIET)])
      components.value = componentRes.data
      addonType.value = typeRes.data.find(type => type.identifier === 'ADDON') || null
    } catch {}
  }
  const loadExperiments = async () => {
    try {
      experiments.value = (await api.get('templates/experiments/', QUIET)).data
    } catch {}
  }

  const addPacks = async (ids) => {
    if (!ids.length) return false
    busy.value = true
    try {
      const response = await api.post('templates/', { packs: ids }, { hideToast: true })
      packs.value = response.data.templates
      const names = Object.values(response.data.created).flat()
      showToast(names.length ? t('templates.done', names.length) : t('templates.nothing'), names.length ? 'success' : 'info')
      return names.length > 0
    } catch {
      showToast(t('errors.save_failed'), 'error')
      return false
    } finally {
      busy.value = false
    }
  }

  const addTask = async (task) => {
    if (!addonType.value) return false
    busy.value = true
    try {
      const name = taskComponentName(task.title, language())
      const response = await api.post('components/', {
        name, component_type: addonType.value.id, description: t(`templates.tasks.${task.key}.text`).slice(0, 500),
        parameter: { html: addonIn(task.code, language()), settings: {}, media_asset_ids: [], require_complete: true }
      }, { hideToast: true })
      components.value = [...components.value, response.data]
      showToast(t(task.media ? 'templates.task_done_media' : 'templates.task_done', { name }), 'success')
      return true
    } catch (error) {
      reportApiError(error)
      return false
    } finally {
      busy.value = false
    }
  }

  const addExperiment = async (experiment) => {
    busy.value = true
    try {
      const lang = language()
      const taskCodes = Object.fromEntries((experiment.tasks || []).map(key => {
        const task = ADDON_TASKS.find(item => item.key === key)
        return [key, { name: taskComponentName(taskTitle(key, lang), lang), html: addonIn(task.code, lang) }]
      }))
      const response = await api.post('templates/experiments/', { experiment: experiment.id, tasks: taskCodes }, { hideToast: true })
      experiments.value = response.data.templates
      const made = response.data.created || []
      if (made.length) showToast(t('templates.experiment_done', { name: made[made.length - 1] }), 'success')
      return experiments.value.find(item => item.id === experiment.id) || null
    } catch (error) {
      reportApiError(error)
      return null
    } finally {
      busy.value = false
    }
  }

  return {
    packs, tasks, experiments: shownExperiments, loading, loadFailed, busy, canAddTasks,
    loadPacks, loadTasks, loadExperiments, addPacks, addTask, addExperiment
  }
}
