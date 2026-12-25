<template>
  <div class="guides-view">
    <template v-if="form">
      <div class="guides-head">
        <button type="button" class="btn-link" data-testid="guide-back" @click="closeForm">
          <AppIcon name="arrowLeft" /> {{ $t('guides.back') }}
        </button>
      </div>
      <h1 class="page-title">{{ $t(form.id ? 'guides.lab.edit_title' : 'guides.lab.new_title') }}</h1>
      <p class="page-lead">{{ $t('guides.lab.form_hint') }}</p>
      <form class="card lab-form" novalidate data-testid="lab-guide-form" @submit.prevent="saveForm">
        <div class="form-group">
          <label for="lab-title">{{ $t('guides.lab.title_label') }}</label>
          <input id="lab-title" v-model="form.title" class="form-control" maxlength="200" data-testid="lab-guide-title" />
        </div>
        <div class="form-group">
          <label for="lab-summary">{{ $t('guides.lab.summary_label') }}</label>
          <input id="lab-summary" v-model="form.summary" class="form-control" maxlength="300" data-testid="lab-guide-summary" />
        </div>
        <div class="lab-columns">
          <div class="form-group lab-column">
            <label for="lab-text">{{ $t('guides.lab.text_label') }}</label>
            <textarea id="lab-text" v-model="form.text" class="form-control lab-text" rows="22" spellcheck="true"
                      data-testid="lab-guide-text"></textarea>
            <p class="hint-text m-0" :class="{ 'error-text': form.text.length > LAB_GUIDE_MAX }">
              {{ $t('guides.lab.length', { n: form.text.length, max: LAB_GUIDE_MAX }) }}
            </p>
            <details class="lab-help">
              <summary>{{ $t('guides.lab.help_title') }}</summary>
              <table class="report-table">
                <thead><tr><th scope="col">{{ $t('guides.lab.help_write') }}</th><th scope="col">{{ $t('guides.lab.help_get') }}</th></tr></thead>
                <tbody>
                  <tr v-for="row in HELP_ROWS" :key="row.key"><td><code>{{ row.code }}</code></td><td>{{ $t(`guides.lab.help.${row.key}`) }}</td></tr>
                </tbody>
              </table>
            </details>
          </div>
          <div class="lab-column">
            <p class="field-label">{{ $t('guides.lab.preview') }}</p>
            <article class="lab-preview" data-testid="lab-guide-preview">
              <section v-for="section in previewSections" :key="section.id" class="md" v-html="section.html"></section>
            </article>
          </div>
        </div>
        <label class="checkbox-line">
          <input v-model="form.published" type="checkbox" data-testid="lab-guide-published" />
          <span>{{ $t('guides.lab.published') }}</span>
        </label>
        <ul v-if="formProblems.length && triedToSave" class="error-text lab-problems" role="alert" data-testid="lab-guide-problems">
          <li v-for="problem in formProblems" :key="problem">{{ $t(`guides.lab.problems.${problem}`, { max: LAB_GUIDE_MAX }) }}</li>
        </ul>
        <div class="guide-actions row">
          <button type="submit" class="btn-primary" :disabled="saving" data-testid="lab-guide-save">{{ $t('actions.save') }}</button>
          <button type="button" class="btn-secondary" @click="closeForm">{{ $t('actions.cancel') }}</button>
          <button v-if="form.id && canDelete" type="button" class="btn-danger lab-delete" data-testid="lab-guide-delete" @click="removeGuide">
            {{ $t('actions.delete') }}
          </button>
        </div>
      </form>
    </template>

    <template v-else-if="!current">
      <h1 class="page-title">{{ $t('guides.title') }}</h1>
      <BaseTabs v-model="tab" :tabs="tabs" :label="$t('guides.title')" id-prefix="guides" />
      <div :id="panelIdFor('guides')" class="guides-panel" role="tabpanel" :aria-labelledby="tabIdFor('guides', tab)">
      <TourList v-if="tab === 'tours'" />
      <div v-else-if="tab === 'keys'" class="card keys-card">
        <table class="keys-table" data-testid="shortcut-table">
          <tbody>
            <tr v-for="shortcut in SHORTCUTS" :key="shortcut.id">
              <td class="keys-cell"><kbd v-for="key in shortcut.keys" :key="key"><IconText :text="key" /></kbd></td>
              <td>{{ $t(`shortcuts.${shortcut.id}`) }}</td>
            </tr>
          </tbody>
        </table>
        <p class="hint-text keys-more">
          {{ $t('shortcuts.glossary_hint') }}
          <button type="button" class="btn-link" data-testid="open-glossary" @click="openHelp('glossar')">{{ $t('help.glossary') }}</button>
        </p>
      </div>
      <template v-else>
      <div class="guides-head">
        <p class="view-hint">{{ $t('guides.hint') }}</p>
        <input v-model.trim="query" type="search" class="form-control guides-search" :placeholder="$t('guides.search')"
               :aria-label="$t('guides.search')" data-testid="guides-search" />
      </div>
      <p v-if="waitingForLab" class="loading-state">{{ $t('common.loading') }}</p>
      <p v-else-if="route.params.id" class="error-text" role="alert" data-testid="guides-unknown">{{ $t('guides.unknown') }}</p>
      <p v-if="query && !shown.length" class="empty-state" role="status">{{ $t('guides.no_hits', { q: query }) }}</p>
      <ul class="guide-list" data-testid="guides-list">
        <li v-for="guide in shownBuiltIn" :key="guide.id" class="card guide-card" :data-guide="guide.id">
          <div class="guide-body">
            <h2 class="guide-title">
              <router-link :to="`/guides/${guide.id}`">{{ guide.title }}</router-link>
            </h2>
            <p class="guide-text">{{ guide.text }}</p>
            <p class="hint-text m-0">{{ $t('guides.for', { who: guide.audience }) }} · {{ $t('guides.minutes', { n: guide.minutes }) }}</p>
          </div>
          <div class="guide-actions">
            <router-link :to="`/guides/${guide.id}`" class="btn-secondary btn-sm" data-testid="guide-open">{{ $t('guides.open') }}</router-link>
            <button type="button" class="btn-secondary btn-sm" data-testid="guide-download" @click="download(guide.id)">
              <AppIcon name="download" /> {{ $t('guides.download') }}
            </button>
          </div>
        </li>
      </ul>

      <section v-if="shownLab.length || canWrite" class="lab-section" data-testid="lab-guides">
        <div class="guides-head lab-head">
          <div>
            <h2 class="lab-heading">{{ $t('guides.lab.heading') }}</h2>
            <p class="view-hint m-0"><IconText :text="$t(canWrite ? 'guides.lab.hint_writer' : 'guides.lab.hint')" /></p>
          </div>
          <router-link v-if="canWrite" :to="`/guides/${LAB_GUIDE_NEW}`" class="btn-primary btn-sm" data-testid="lab-guide-new">
            <AppIcon name="plus" /> {{ $t('guides.lab.new') }}
          </router-link>
        </div>
        <p v-if="!shownLab.length && !query" class="empty-state" data-testid="lab-guides-empty">{{ $t('guides.lab.empty') }}</p>
        <ul class="guide-list" data-testid="lab-guides-list">
          <li v-for="guide in shownLab" :key="guide.id" class="card guide-card" :data-guide="guide.id">
            <div class="guide-body">
              <h3 class="guide-title">
                <router-link :to="`/guides/${guide.id}`">{{ guide.title }}</router-link>
                <span v-if="guide.draft" class="badge draft-badge" data-testid="lab-guide-draft">{{ $t('guides.lab.draft') }}</span>
              </h3>
              <p v-if="guide.text" class="guide-text">{{ guide.text }}</p>
              <p class="hint-text m-0">
                {{ $t('guides.minutes', { n: guide.minutes }) }}<template v-if="guide.changedAt"> · {{ changedLine(guide) }}</template>
              </p>
            </div>
            <div class="guide-actions">
              <router-link :to="`/guides/${guide.id}`" class="btn-secondary btn-sm" data-testid="guide-open">{{ $t('guides.open') }}</router-link>
              <button type="button" class="btn-secondary btn-sm" data-testid="guide-download" @click="download(guide.id)">
                <AppIcon name="download" /> {{ $t('guides.download') }}
              </button>
            </div>
          </li>
        </ul>
      </section>

      <p class="hint-text">
        {{ $t('guides.manual_hint') }}
        <router-link to="/help">{{ $t('tour.handbook') }}</router-link>
      </p>
      </template>
      </div>
    </template>

    <template v-else>
      <div class="guides-head">
        <router-link to="/guides" class="btn-link" data-testid="guide-back"><AppIcon name="arrowLeft" /> {{ $t('guides.back') }}</router-link>
        <div class="guide-actions row">
          <router-link v-if="current.route && canGo" :to="target" class="btn-secondary btn-sm" data-testid="guide-go">
            {{ $t('guides.go') }} <AppIcon name="arrowRight" />
          </router-link>
          <button v-if="current.lab && canWrite" type="button" class="btn-secondary btn-sm" data-testid="lab-guide-edit"
                  @click="openForm(current.id)">
            <AppIcon name="pencil" /> {{ $t('actions.edit') }}
          </button>
          <button type="button" class="btn-secondary btn-sm" data-testid="guide-download" @click="download(current.id)">
            <AppIcon name="download" /> {{ $t('guides.download') }}
          </button>
          <button type="button" class="btn-secondary btn-sm" data-testid="guide-print" @click="print(current.id)">
            <AppIcon name="printer" /> {{ $t('guides.print') }}
          </button>
        </div>
      </div>
      <p class="hint-text" data-testid="guide-pass-on">{{ $t('guides.pass_on') }}</p>
      <p v-if="current.lab" class="hint-text" data-testid="lab-guide-origin">
        {{ $t('guides.lab.origin') }}<template v-if="current.changedAt"> · {{ changedLine(current) }}</template>
        <span v-if="current.draft" class="badge draft-badge">{{ $t('guides.lab.draft') }}</span>
      </p>
      <article class="card guide-reader" data-testid="guide-text">
        <section v-for="section in sections" :key="section.id" class="md" v-html="section.html"></section>
      </article>
    </template>
  </div>
</template>

<script setup>
import IconText from '@/components/ui/IconText.vue'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseTabs from '@/components/ui/BaseTabs.vue'
import TourList from '@/components/tour/TourList.vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useGuides } from '@/composables/useGuides'
import { useHelpDrawer } from '@/composables/useHelpDrawer'
import { useToast } from '@/composables/useToast'
import {
  LAB_GUIDE_MAX, LAB_GUIDE_NEW, LAB_GUIDE_START, checkLabGuide, guideFileName, guideLanguage, isLabGuide, labGuideId, labGuideSource, searchGuides
} from '@/utils/guides'
import { SHORTCUTS } from '@/utils/shortcuts'
import { downloadText } from '@/utils/files'
import { inlineImages } from '@/utils/docImages'
import { panelIdFor, tabIdFor } from '@/utils/tabs'
import { useFormatters } from '@/composables/useFormatters'

const route = useRoute()
const router = useRouter()
const auth = useAuth()
const { t, locale } = useI18n()
const { formatDay } = useFormatters()
const { showToast } = useToast()
const { requireConfirmation } = useGlobalModal()
const { guides, render, renderSource, fileOf, labState, loadLab, labRow } = useGuides()

const { openHelp } = useHelpDrawer()
const TABS = ['guides', 'tours', 'keys']
const tabs = computed(() => TABS.map(key => ({ key, label: t(`guides.tabs.${key}`) })))
const tab = computed({
  get: () => (TABS.includes(route.query.tab) ? route.query.tab : 'guides'),
  set: (key) => router.replace({ path: '/guides', query: key === 'guides' ? {} : { tab: key } })
})

const query = ref('')
const shown = computed(() => searchGuides(guides.value, query.value))
const shownBuiltIn = computed(() => shown.value.filter(guide => !guide.lab))
const shownLab = computed(() => shown.value.filter(guide => guide.lab))
const current = computed(() => guides.value.find(guide => guide.id === route.params.id) || null)
const sections = computed(() => (current.value ? render(current.value.id) : []))
const waitingForLab = computed(() => isLabGuide(route.params.id) && !current.value && ['idle', 'loading'].includes(labState.value))

const target = computed(() => {
  const [path, hash] = String(current.value?.route || '').split('#')
  return { path, hash: hash ? `#${hash}` : '' }
})
const canGo = computed(() => auth.canOpen(target.value.path))

const canWrite = computed(() => auth.can('guides', 'edit'))
const canDelete = computed(() => auth.can('guides', 'delete'))
const changedLine = (guide) => t('guides.lab.changed', {
  date: formatDay(guide.changedAt), name: guide.changedBy || '-'
})

const form = ref(null)
const saving = ref(false)
const triedToSave = ref(false)
const formProblems = computed(() => (form.value ? checkLabGuide(form.value) : []))
const previewSections = computed(() => (form.value ? renderSource(labGuideSource(form.value)) : []))
const HELP_ROWS = [
  { key: 'heading', code: '## …' }, { key: 'list', code: '- …' }, { key: 'steps', code: '1. …' }, { key: 'bold', code: '**…**' },
  { key: 'note', code: '> …' }, { key: 'table', code: '| A | B |\n|---|---|\n| 1 | 2 |' }, { key: 'link', code: '[…](https://…)' }
]

const openForm = (id) => {
  const row = id ? labRow(id) : null
  triedToSave.value = false
  form.value = row
    ? { id: row.id, title: row.title, summary: row.summary || '', text: row.text || '', published: Boolean(row.published) }
    : { id: null, title: '', summary: '', text: LAB_GUIDE_START[guideLanguage(locale.value)], published: true }
}
const closeForm = () => {
  const wasNew = form.value && !form.value.id
  form.value = null
  if (wasNew || route.params.id === LAB_GUIDE_NEW) router.push('/guides')
}
const saveForm = async () => {
  triedToSave.value = true
  if (formProblems.value.length || saving.value) return
  saving.value = true
  const body = { title: form.value.title.trim(), summary: form.value.summary.trim(), text: form.value.text, published: form.value.published }
  try {
    const response = form.value.id ? await api.patch(`lab-guides/${form.value.id}/`, body) : await api.post('lab-guides/', body)
    await loadLab()
    form.value = null
    router.push(`/guides/${labGuideId(response.data.id)}`)
  } catch (error) {
    reportApiError(error)
  } finally {
    saving.value = false
  }
}
const removeGuide = () => {
  const id = form.value?.id
  if (!id) return
  requireConfirmation(async () => {
    try {
      await api.delete(`lab-guides/${id}/`)
      showToast(t('toast.deleted'), 'deleted')
      form.value = null
      await loadLab()
      router.push('/guides')
    } catch (error) {
      reportApiError(error)
    }
  }, { previewUrl: `lab-guides/${id}/delete-preview/` })
}
watch(() => [route.params.id, canWrite.value], ([id, allowed]) => {
  if (id === LAB_GUIDE_NEW && allowed) { if (!form.value) openForm(null) } else if (form.value && !form.value.id) form.value = null
}, { immediate: true })
onMounted(loadLab)

const download = async (id) => {
  const { title, html } = fileOf(id, auth.version.value)
  downloadText(await inlineImages(html), guideFileName(title), 'text/html')
}

let frame = null
const dropFrame = () => { frame?.remove(); frame = null }
const print = (id) => {
  dropFrame()
  frame = document.createElement('iframe')
  frame.setAttribute('aria-hidden', 'true')
  frame.setAttribute('tabindex', '-1')
  frame.setAttribute('data-testid', 'guide-print-frame')
  frame.style.cssText = 'position:fixed;width:0;height:0;border:0;visibility:hidden'
  frame.addEventListener('load', () => {
    frame?.contentWindow?.focus()
    frame?.contentWindow?.print()
  }, { once: true })
  frame.srcdoc = fileOf(id, auth.version.value).html
  document.body.appendChild(frame)
}
onBeforeUnmount(dropFrame)
</script>

<style scoped>
.guides-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start; gap: var(--space-3);
  margin-bottom: var(--space-3); }
.guides-search { width: min(320px, 100%); }
.guides-panel { margin-top: var(--space-4); }
.keys-card { padding: var(--space-4); max-width: 720px; }
.keys-table { width: 100%; border-collapse: collapse; }
.keys-table td { padding: 8px 6px; border-bottom: 1px solid var(--border); }
.keys-cell { white-space: nowrap; width: 1%; padding-right: var(--space-4) !important; }
.keys-cell kbd + kbd { margin-left: 4px; }
.keys-more { margin: var(--space-3) 0 0; }
.guide-list { list-style: none; margin: 0 0 var(--space-4); padding: 0; display: flex; flex-direction: column; gap: var(--space-3); max-width: 980px;
  }
.guide-card { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-3); padding: var(--space-4); }
.guide-body { flex: 1 1 320px; min-width: 0; }
.guide-title { font-size: var(--fs-md); margin: 0 0 var(--space-1); }
.guide-title a { color: var(--text); text-decoration: none; }
.guide-title a:hover, .guide-title a:focus-visible { text-decoration: underline; }
.guide-text { margin: 0 0 var(--space-1); }
.guide-actions { display: flex; flex-direction: column; gap: var(--space-2); }
.guide-actions.row { flex-direction: row; flex-wrap: wrap; }
.guide-reader { padding: var(--space-5); max-width: 980px; }
.m-0 { margin: 0; }

.lab-section { max-width: 980px; margin-bottom: var(--space-4); }
.lab-head { align-items: center; }
.lab-heading { font-size: var(--fs-lg); margin: 0 0 var(--space-1); }
.draft-badge { margin-left: var(--space-2); font-size: var(--fs-sm); font-weight: var(--fw-medium); padding: 1px 8px;
  border-radius: var(--radius-full);
  background: var(--warning-subtle, var(--surface-2)); color: var(--warning-text, var(--text-muted)); border: 1px solid var(--border); }
.lab-form { padding: var(--space-4); max-width: 1200px; display: flex; flex-direction: column; gap: var(--space-3); }
.lab-form .form-group { margin: 0; }
.lab-columns { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 24rem), 1fr)); gap: var(--space-4); align-items: start; }
.lab-column { min-width: 0; }
.lab-text { font-family: var(--font-mono); font-size: var(--fs-sm); line-height: 1.5; resize: vertical; }
.lab-preview { border: 1px dashed var(--border); border-radius: var(--radius); padding: var(--space-3) var(--space-4); max-height: 34rem;
  overflow: auto; background: var(--surface); }
.field-label { margin: 0 0 var(--space-1); font-weight: var(--fw-medium); }
.lab-help { margin-top: var(--space-2); }
.lab-help summary { cursor: pointer; color: var(--text-muted); }
.lab-help code { white-space: pre; }
.lab-problems { margin: 0; padding-left: var(--space-4); }
.lab-delete { margin-left: auto; }
.checkbox-line { display: flex; gap: var(--space-2); align-items: center; }
.error-text { color: var(--danger-text); }

.md :deep(h1) { font-size: var(--fs-xl); margin: 0 0 var(--space-3); }
.md :deep(h2) { font-size: var(--fs-lg); margin: var(--space-5) 0 var(--space-2); padding-top: var(--space-2); }
.md :deep(h3) { font-size: var(--fs-md); margin: var(--space-4) 0 var(--space-2); }
.md :deep(p), .md :deep(li) { line-height: 1.55; max-width: 80ch; }
.md :deep(ul), .md :deep(ol) { padding-left: 1.4em; }
.md :deep(li) { margin-bottom: 4px; }
.md :deep(code), .md :deep(.md-file) { font-family: var(--font-mono); font-size: 0.92em; background: var(--surface-2); padding: 1px 4px;
  border-radius: 4px; }
.md :deep(.md-file) { cursor: help; border-bottom: 1px dotted var(--text-muted); }
.md :deep(.md-file code) { background: none; padding: 0; }
.md :deep(.md-image) { display: block; max-width: 100%; height: auto; margin: 0.6rem 0; border: 1px solid var(--border); border-radius: 8px; }
.md :deep(blockquote) { margin: var(--space-3) 0; padding: var(--space-2) var(--space-3); border-left: 3px solid var(--accent);
  background: var(--accent-subtle); border-radius: var(--radius); }
.md :deep(blockquote p) { margin: 0; }
.md :deep(.table-container) { margin: var(--space-2) 0 var(--space-3); }
</style>
