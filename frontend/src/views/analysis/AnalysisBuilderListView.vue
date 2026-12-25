<template>
  <div class="builder-list-page">
    <div class="page-header">
      <h1>{{ $t('builder.title') }}</h1>
      <div class="header-actions">
        <router-link to="/sessions/analysis" class="btn-secondary no-underline"><AppIcon name="sigma" /> {{ $t('nav.study_analysis') }}</router-link>
        <button v-if="canBuild" type="button" class="btn-primary" data-tour="builder-new" data-testid="builder-new" @click="openTemplates">
          <AppIcon name="plus" /> {{ $t('builder.new') }}
        </button>
      </div>
    </div>
    <p class="page-lead">{{ $t('builder.intro') }}</p>

    <p v-if="loading" class="loading-state">{{ $t('common.loading') }}</p>
    <div v-else-if="!recipes.length" class="card empty-state" data-testid="builder-empty">{{ $t('builder.list_empty') }}</div>
    <div v-else class="builder-list" data-tour="builder-list">
      <article v-for="recipe in recipes" :key="recipe.id" class="card builder-card" :data-testid="`recipe-${recipe.id}`">
        <div class="builder-card-main">
          <router-link :to="`/sessions/analysis/builder/${recipe.id}`" class="builder-card-title">{{ recipe.name }}</router-link>
          <p class="builder-card-meta">
            {{ recipe.event_name || $t('builder.study_none') }} ·
            {{ $t('builder.blocks_count', blocksIn(recipe)) }} ·
            {{ $t('builder.by', { name: recipe.created_by_name || '-' }) }} ·
            {{ $t('builder.changed', { date: formatDate(recipe.changed_at) }) }}
          </p>
          <p v-if="recipe.description" class="builder-card-desc">{{ recipe.description }}</p>
        </div>
        <div class="builder-card-actions">
          <router-link :to="`/sessions/analysis/builder/${recipe.id}`" class="btn-secondary btn-sm no-underline">
            {{ $t('builder.open') }}
          </router-link>
          <button v-if="canBuild" type="button" class="btn-secondary btn-sm" @click="copy(recipe)">{{ $t('builder.copy') }}</button>
          <button v-if="recipe.mine" type="button" class="btn-icon" :title="$t('actions.delete')"
                  :aria-label="`${$t('actions.delete')}: ${recipe.name}`" @click="remove(recipe)">
            <AppIcon name="trash" />
          </button>
        </div>
      </article>
    </div>

    <section id="addons" class="addons-section" data-tour="builder-addons" data-testid="builder-addons">
      <div class="section-head">
        <h2><AppIcon name="puzzle" /> {{ $t('builder.addons.title') }}</h2>
        <div v-if="canAddons" class="header-actions">
          <button type="button" class="btn-primary" data-tour="addon-ai-open" data-testid="addon-ai-open" @click="assistant = true">
            <AppIcon name="sparkle" /> {{ $t('builder.assistant.open') }}
          </button>
          <label class="btn-secondary file-button">
            <AppIcon name="upload" /> {{ $t('builder.addons.upload') }}
            <input type="file" class="sr-only" accept=".html,.htm,text/html" data-testid="addon-upload" @change="upload" />
          </label>
          <button type="button" class="btn-secondary" data-testid="addon-template" @click="copyTemplate">
            <AppIcon name="copy" /> {{ $t('builder.addons.copy_template') }}
          </button>
        </div>
      </div>
      <p class="hint">{{ $t('builder.addons.intro') }}</p>
      <p v-if="uploadError" class="error-text" role="alert" data-testid="addon-error"><AppIcon name="alert" /> {{ uploadError }}</p>
      <ul v-if="uploadNotes.length" class="hint-text">
        <li v-for="item in uploadNotes" :key="item">{{ item }}</li>
      </ul>
      <div v-if="canAddons" class="examples">
        <span class="field-label">{{ $t('builder.addons.examples') }}</span>
        <button v-for="example in examples" :key="example.key" type="button" class="btn-secondary btn-sm"
                :disabled="example.installed && !example.outdated"
                :data-example="example.key" :data-outdated="example.outdated ? 'yes' : null"
                :title="example.outdated ? $t('builder.addons.example_update') : null"
                @click="example.outdated ? updateExample(example) : addExample(example)">
          <AppIcon :name="example.icon" :tone="example.icon === 'check' ? 'ok' : ''" :size="14" />
          {{ example.name }}{{ example.outdated ? ` (${$t('builder.addons.example_newer')})` : '' }}
        </button>
      </div>
      <details v-if="canAddons" class="pack" data-testid="python-details" :open="packOpen" @toggle="packOpen = $event.target.open">
        <summary>{{ $t('builder.python.summary') }}</summary>
        <PythonPackCard v-if="packOpen" />
      </details>
      <p v-if="!addons.length" class="hint-text">{{ $t('builder.addons.empty') }}</p>
      <div v-else class="builder-list" data-tour="addon-list">
        <article v-for="addon in addons" :key="addon.id" class="card builder-card" :data-testid="`addon-${addon.id}`">
          <div class="builder-card-main">
            <span class="builder-card-title">{{ addon.name }}</span>
            <span class="kind-badge" :class="{ 'reads-recordings': addon.kind === 'recording' }">{{ $t(`builder.addons.kinds.${addon.kind}`) }}</span>
            <span v-if="addon.manifest?.language === 'python'" class="kind-badge">Python</span>
            <p class="builder-card-meta">
              {{ $t('builder.by', { name: addon.created_by_name || '-' }) }} · {{ $t('builder.changed', { date: formatDate(addon.changed_at) }) }}
            </p>
            <p v-if="addon.description" class="builder-card-desc">{{ addon.description }}</p>
          </div>
          <div class="builder-card-actions">
            <button type="button" class="btn-secondary btn-sm" @click="downloadAddon(addon)">
              <AppIcon name="download" /> {{ $t('builder.addons.file') }}
            </button>
            <button v-if="addon.mine" type="button" class="btn-icon" :title="$t('actions.delete')"
                    :aria-label="`${$t('actions.delete')}: ${addon.name}`" @click="removeAddon(addon)">
              <AppIcon name="trash" />
            </button>
          </div>
        </article>
      </div>
    </section>

    <AddonAiAssistant :isOpen="assistant" @close="assistant = false" @saved="assistantSaved" />

    <BaseModal :isOpen="choosing" :title="$t('builder.choose_template')" :confirmDiscard="false" @close="choosing = false">
      <form class="template-form" data-tour="builder-templates" @submit.prevent="create">
        <div role="radiogroup" :aria-label="$t('builder.choose_template')">
          <section v-for="group in templateGroups" :key="group.id" class="template-group" :data-template-group="group.id">
            <h3 class="template-group-title">{{ $t(`builder.template_groups.${group.id}.title`) }}</h3>
            <p class="hint-text template-group-hint">{{ $t(`builder.template_groups.${group.id}.hint`) }}</p>
            <div class="template-grid">
              <label v-for="template in group.templates" :key="template.id" class="template-card" :class="{ chosen: chosen === template.id }"
                     :data-template="template.id">
                <input v-model="chosen" type="radio" name="builder-template" :value="template.id" class="sr-only" />
                <span class="template-icon" aria-hidden="true"><AppIcon :name="template.icon" :size="20" /></span>
                <span class="template-title">{{ $t(`builder.templates.${template.id}.title`) }}</span>
                <span class="template-desc">{{ $t(`builder.templates.${template.id}.desc`) }}</span>
              </label>
            </div>
          </section>
        </div>
        <div class="form-group">
          <label for="builder-name">{{ $t('builder.name_label') }}</label>
          <input id="builder-name" v-model="name" class="form-control" maxlength="200" :placeholder="templateName" data-testid="builder-name" />
        </div>
        <div class="modal-actions">
          <button type="button" class="btn-secondary" @click="choosing = false">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary" :disabled="creating" data-tour="builder-create" data-testid="builder-create">
            {{ $t('builder.create') }}
          </button>
        </div>
      </form>
    </BaseModal>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import BaseModal from '@/components/ui/BaseModal.vue'
import PythonPackCard from '@/components/domain/addons/PythonPackCard.vue'
import AddonAiAssistant from '@/components/domain/addons/AddonAiAssistant.vue'
import { useAuth } from '@/composables/useAuth'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useToast } from '@/composables/useToast'
import { useStudyMemory } from '@/composables/useStudyMemory'
import { withIds } from '@/utils/analysis'
import { DEMO_LABELS, TEMPLATE_GROUPS, TEMPLATES, templateSteps } from '@/utils/analysis/analysisExamples'
import { checkAnalysisAddon } from '@/utils/addons/analysisAddons'
import { ANALYSIS_ADDON_EXAMPLES } from '@/addons/analysis/index.js'
import { buildAnalysisTemplate } from '@/addons/analysisTemplate'
import { copyText } from '@/utils/files/clipboard'
import { downloadText } from '@/utils/files/files'
import { useFormatters } from '@/composables/useFormatters'
import { listOf } from '@/utils/values'

const { t, te, locale } = useI18n()
const router = useRouter()
const auth = useAuth()
const canBuild = computed(() => auth.can('analyses', 'edit'))
const canAddons = canBuild
const canRecordings = computed(() => auth.can('recording_addons', 'edit'))
const packOpen = ref(false)
const { requireConfirmation } = useGlobalModal()
const { showToast } = useToast()

const recipes = ref([])
const loading = ref(true)
const blocksIn = (recipe) => Math.max(0, (recipe.steps || []).length - 1)
const choosing = ref(false)
const chosen = ref('questions')
const templateGroups = TEMPLATE_GROUPS.map(id => ({ id, templates: TEMPLATES.filter(template => template.group === id) }))
const name = ref('')
const creating = ref(false)

const addons = ref([])
const assistant = ref(false)
const assistantSaved = (addon) => {
  assistant.value = false
  addons.value = [...addons.value, addon].sort((a, b) => a.name.localeCompare(b.name))
  showToast(t('builder.addons.added', { name: addon.name }), 'success')
}
const uploadError = ref('')
const uploadNotes = ref([])
const versionOf = (manifest) => String(manifest?.version || '')
const withState = (example) => {
  const { manifest } = checkAnalysisAddon(example.code)
  const name = manifest?.name || example.key
  const found = addons.value.find(addon => addon.name === name)
  const outdated = Boolean(found?.mine) && versionOf(found.manifest) !== versionOf(manifest)
  const icon = found ? 'check' : 'plus'
  return { ...example, name, installed: Boolean(found), outdated, icon: outdated ? 'refresh' : icon, id: found?.id }
}
const examples = computed(() => ANALYSIS_ADDON_EXAMPLES.filter(example => !example.recording || canRecordings.value).map(withState))
const checkText = (code, params = {}) => {
  const key = [`builder.addon_check.${code}`, `addons.error.${code}`].find(candidate => te(candidate))
  return key ? t(key, params) : code
}
const send = async (html) => {
  uploadError.value = ''
  uploadNotes.value = []
  const checked = checkAnalysisAddon(html)
  if (!checked.ok) {
    uploadError.value = checkText(checked.error.code, checked.error.params)
    return
  }
  try {
    const response = await api.post('analysis/addons/', { html: checked.code })
    addons.value = [...addons.value, response.data].sort((a, b) => a.name.localeCompare(b.name))
    uploadNotes.value = (response.data.notes || []).map(item => checkText(item.code, item.params))
    showToast(t('builder.addons.added', { name: response.data.name }), 'success')
  } catch (error) {
    reportApiError(error)
  }
}
const upload = async (event) => {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (file) await send(await file.text())
}
const addExample = (example) => send(example.code)
const updateExample = async (example) => {
  try {
    const response = await api.patch(`analysis/addons/${example.id}/`, { html: checkAnalysisAddon(example.code).code })
    addons.value = addons.value.map(addon => (addon.id === response.data.id ? response.data : addon))
    showToast(t('builder.addons.example_updated', { name: response.data.name }), 'success')
  } catch (error) {
    reportApiError(error)
  }
}
const copyTemplate = async () => {
  await copyText(buildAnalysisTemplate('', locale.value))
  showToast(t('builder.addons.template_copied'), 'success')
}
const downloadAddon = (addon) => {
  const stem = addon.name.replace(/[^\p{L}\p{N}_-]+/gu, '_').slice(0, 60) || 'addon'
  downloadText(addon.html, `${stem}.html`, 'text/html')
}
const removeAddon = (addon) => {
  requireConfirmation(async () => {
    try {
      await api.delete(`analysis/addons/${addon.id}/`)
      addons.value = addons.value.filter(item => item.id !== addon.id)
      showToast(t('toast.deleted'), 'deleted')
    } catch (error) {
      reportApiError(error)
    }
  }, { previewUrl: `analysis/addons/${addon.id}/delete-preview/` })
}

const load = async () => {
  loading.value = true
  try {
    const [recipeRes, addonRes] = await Promise.all([api.get('analysis/recipes/'), api.get('analysis/addons/')])
    recipes.value = listOf(recipeRes.data)
    addons.value = listOf(addonRes.data)
  } catch (error) {
    reportApiError(error)
  } finally {
    loading.value = false
  }
}

const { formatDay: formatDate } = useFormatters()

const templateName = computed(() => t(`builder.templates.${chosen.value}.title`))
const openTemplates = () => {
  chosen.value = 'questions'
  name.value = ''
  choosing.value = true
}

const { recallStudy } = useStudyMemory()
const knownStudy = async () => {
  try {
    return recallStudy((await api.get('events/', { silentErrors: true })).data)
  } catch {
    return null
  }
}

const create = async () => {
  if (creating.value) return
  creating.value = true
  try {
    const study = await knownStudy()
    const withStudy = (step) =>
      study && ['source', 'join'].includes(step.type) && step.kind === 'answers' && !step.event ? { ...step, event: String(study) } : step
    const names = { eyes: [t('builder.practice.eyes.open'), t('builder.practice.eyes.closed')], eyesWord: t('builder.practice.eyes.word'),
      rest: t('builder.practice.rest'), delta: t('builder.practice.delta'),
      demoGroups: ['a', 'b', 'c'].map(key => t(`builder.practice.demo_groups.${key}`)),
      conditions: ['rest', 'task', 'recovery'].map(key => t(`builder.practice.conditions.${key}`)),
      yesNo: [t('builder.practice.yes'), t('builder.practice.no')],
      demoLabels: Object.fromEntries(DEMO_LABELS.map(key => [key, t(`builder.demo_labels.${key}`)])) }
    const response = await api.post('analysis/recipes/', {
      name: (name.value.trim() || templateName.value).slice(0, 200),
      steps: templateSteps(chosen.value, names).map(withStudy)
    })
    choosing.value = false
    router.push(`/sessions/analysis/builder/${response.data.id}`)
  } catch (error) {
    reportApiError(error)
  } finally {
    creating.value = false
  }
}

const copy = async (listed) => {
  try {
    const recipe = (await api.get(`analysis/recipes/${listed.id}/`)).data
    const response = await api.post('analysis/recipes/', {
      name: t('builder.copy_name', { name: recipe.name }).slice(0, 200), description: recipe.description,
      event: recipe.event, steps: withIds(recipe.steps).map(step => ({ ...step })), pictures: recipe.pictures || {}
    })
    showToast(t('builder.copied'), 'success')
    router.push(`/sessions/analysis/builder/${response.data.id}`)
  } catch (error) {
    reportApiError(error)
  }
}

const remove = (recipe) => {
  requireConfirmation(async () => {
    try {
      await api.delete(`analysis/recipes/${recipe.id}/`)
      showToast(t('toast.deleted'), 'deleted')
      await load()
    } catch (error) {
      reportApiError(error)
    }
  }, { previewUrl: `analysis/recipes/${recipe.id}/delete-preview/` })
}

onMounted(load)
</script>

<style scoped>
.header-actions { display: flex; gap: var(--space-2); flex-wrap: wrap; }
.builder-list { display: grid; gap: var(--space-3); }
.builder-card { display: flex; gap: var(--space-4); align-items: center; justify-content: space-between; flex-wrap: wrap; }
.builder-card-main { min-width: 0; flex: 1 1 18rem; }
.builder-card-title { font-weight: var(--fw-semibold); font-size: var(--fs-lg); }
.builder-card-meta { margin: var(--space-1) 0 0; color: var(--text-muted); font-size: var(--fs-sm); }
.builder-card-desc { margin: var(--space-2) 0 0; }
.builder-card-actions { display: flex; gap: var(--space-2); flex-wrap: wrap; }
.template-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr)); gap: var(--space-3); margin-bottom: var(--space-4); }
.template-group-title { font-size: var(--fs-md); margin: var(--space-2) 0 var(--space-1); }
.template-group-hint { margin: 0 0 var(--space-2); }
.template-card { display: flex; flex-direction: column; gap: var(--space-1); padding: var(--space-3); border: 2px solid var(--border);
  border-radius: var(--radius); cursor: pointer; background: var(--surface); }
.template-card:focus-within { box-shadow: var(--focus-ring); }
.template-card.chosen { border-color: var(--accent); background: var(--accent-subtle); }
.template-icon { display: inline-flex; color: var(--accent-text); }
.template-title { font-weight: var(--fw-semibold); }
.template-desc { font-size: var(--fs-sm); color: var(--text-muted); }
.modal-actions { display: flex; justify-content: flex-end; gap: var(--space-2); }
.addons-section { margin-top: var(--space-6); }
.section-head { display: flex; justify-content: space-between; align-items: center; gap: var(--space-3); flex-wrap: wrap; }
.section-head h2 { margin: 0; font-size: var(--fs-xl); }
.file-button { cursor: pointer; display: inline-flex; align-items: center; gap: var(--space-1); }
.file-button:focus-within { box-shadow: var(--focus-ring); }
.examples { display: flex; gap: var(--space-2); align-items: center; flex-wrap: wrap; margin-bottom: var(--space-3); }
.field-label { font-weight: var(--fw-medium); }
.pack { margin-bottom: var(--space-4); }
.pack summary { cursor: pointer; color: var(--text-muted); margin-bottom: var(--space-2); }
.kind-badge { margin-left: var(--space-2); font-size: var(--fs-xs); padding: 0.1rem 0.5rem; border-radius: var(--radius-full);
  background: var(--surface-3); color: var(--text-2); }
.kind-badge.reads-recordings { background: var(--accent-subtle); color: var(--accent-text); }
.error-text { color: var(--danger-text); }
</style>
