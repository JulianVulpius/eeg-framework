<template>
  <div class="data-import">
    <div class="page-header">
      <h1>{{ $t('data_import.title') }}</h1>
      <router-link v-if="auth.offers('/sessions/export')" to="/sessions/export" class="btn-secondary no-underline"><AppIcon name="download" /> {{ $t('nav.session_export') }}</router-link>
    </div>
    <p class="page-lead">{{ $t('data_import.intro') }}</p>
    <p v-if="auth.offers('/sessions/take-home')" class="page-lead"><AppIcon name="mail" /> {{ $t('data_import.take_home_hint') }} <router-link to="/sessions/take-home">{{ $t('nav.take_home') }}</router-link></p>

    <div class="kind-tabs" role="tablist" :aria-label="$t('data_import.kind_label')">
      <button v-for="k in IMPORT_KINDS" :key="k.key" type="button" role="tab" class="kind-tab"
              :class="{ active: kind === k.key }" :aria-selected="kind === k.key ? 'true' : 'false'"
              :disabled="!allowed(k)" @click="selectKind(k.key)">
        <strong>{{ $t(`data_import.kind_${k.key}`) }}</strong>
        <small>{{ allowed(k) ? $t(`data_import.kind_${k.key}_desc`) : $t('data_import.no_right') }}</small>
      </button>
    </div>

    <section class="card import-card" role="tabpanel">
      <h2 class="block-title">1. {{ $t('data_import.step_options') }}</h2>
      <p class="hint m-0">{{ $t(`data_import.help_${kind}`) }}</p>

      <div class="form-row form-columns options-row">
        <template v-if="kind === 'table-forms'">
          <div class="form-group flex-1">
            <label for="import-table">{{ $t('data_import.table') }}</label>
            <select id="import-table" v-model="options.model" class="form-control" @change="onTableChange">
              <option value="">{{ $t('data_import.choose_table') }}</option>
              <option v-for="table in formTables" :key="table.model" :value="table.model">{{ tableLabel(table.model) }}</option>
            </select>
          </div>
          <div class="form-group flex-1">
            <label for="import-table-form">{{ $t('data_import.form') }}</label>
            <select id="import-table-form" v-model="options.group_id" class="form-control" :disabled="!options.model" @change="resetResult">
              <option value="">{{ $t('data_import.choose_form') }}</option>
              <option v-for="f in tableForms" :key="f.id" :value="String(f.id)">{{ f.name }}</option>
            </select>
            <p v-if="options.model && tableFormsLoaded && !tableForms.length" class="hint-text"><IconText :text="$t('data_import.no_table_forms')" /></p>
          </div>
        </template>
        <div v-if="kind === 'session-forms'" class="form-group flex-1">
          <label for="import-form">{{ $t('data_import.form') }}</label>
          <select id="import-form" v-model="options.group_id" class="form-control" @change="resetResult">
            <option value="">{{ $t('data_import.choose_form') }}</option>
            <option v-for="f in sessionForms" :key="f.id" :value="String(f.id)">{{ f.name }}</option>
          </select>
          <p v-if="formsLoaded && !sessionForms.length" class="hint-text"><IconText :text="$t('data_import.no_session_forms')" /></p>
        </div>
        <div v-if="kind !== 'table-forms'" class="form-group flex-1">
          <label for="import-event">{{ kind === 'subjects' ? $t('data_import.default_study') : $t('data_import.study_filter') }}</label>
          <select id="import-event" v-model="options.event" class="form-control" @change="onEventChange">
            <option value="">{{ kind === 'subjects' ? $t('data_import.no_assignment') : $t('data_import.all_studies') }}</option>
            <option v-for="e in events" :key="e.id" :value="String(e.id)">{{ e.name }}</option>
          </select>
        </div>
        <div v-if="!['session-forms', 'table-forms'].includes(kind) && options.event" class="form-group flex-1">
          <label for="import-group">{{ kind === 'subjects' ? $t('data_import.default_group') : $t('data_import.template_group') }}</label>
          <select id="import-group" v-model="options.group" class="form-control" @change="resetResult">
            <option value="">{{ kind === 'subjects' ? $t('data_import.pool') : $t('data_import.all_groups') }}</option>
            <option v-for="g in groupOptions" :key="g.id" :value="String(g.id)">{{ g.name }}</option>
          </select>
        </div>
        <div class="form-group flex-1">
          <label for="import-mode">{{ $t('data_import.mode') }}</label>
          <select id="import-mode" v-model="options.mode" class="form-control" @change="resetResult">
            <option value="fill">{{ $t('data_import.mode_fill') }}</option>
            <option value="overwrite">{{ $t('data_import.mode_overwrite') }}</option>
          </select>
        </div>
      </div>
      <label v-if="kind === 'answers'" class="checkbox-line">
        <input v-model="options.create_sessions" type="checkbox" @change="resetResult" />
        {{ $t('data_import.create_sessions') }}
      </label>
      <p v-if="kind === 'answers' && options.create_sessions" class="hint-text">{{ $t('data_import.create_sessions_hint') }}</p>

      <div class="template-line">
        <button type="button" class="btn-secondary btn-sm" :disabled="!templateReady || busy" @click="downloadTemplate">
          <AppIcon name="download" /> {{ $t('data_import.template') }}
        </button>
        <small class="hint m-0">{{ templateHint }}</small>
      </div>
    </section>

    <section class="card import-card">
      <h2 class="block-title">2. {{ $t('data_import.step_file') }}</h2>
      <div class="file-line">
        <label for="import-file" class="sr-only">{{ $t('data_import.file_label') }}</label>
        <FileField ref="fileInput" input-id="import-file" accept=".csv,.txt,.tsv,.xlsx,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" @change="onFile" />
        <button type="button" class="btn-primary" :disabled="!file || busy || (['session-forms', 'table-forms'].includes(kind) && !options.group_id)" @click="run(true)">
          {{ busy && checking ? $t('data_import.checking') : $t('data_import.check') }}
        </button>
      </div>
      <p class="hint-text">{{ $t('data_import.file_hint') }}</p>
      <p v-if="problem" class="note note-danger" role="alert"><IconText :text="problem" /></p>
    </section>

    <section v-if="result" class="card import-card" aria-live="polite">
      <h2 class="block-title">3. {{ result.dry_run ? $t('data_import.step_check') : $t('data_import.step_done') }}</h2>
      <div class="summary-chips">
        <span class="chip">{{ $t('data_import.rows', { n: result.summary.rows }, result.summary.rows) }}</span>
        <span class="chip chip-ok"><AppIcon name="check" /> {{ $t(result.dry_run ? 'data_import.would_save' : 'data_import.saved', { n: result.summary.ok }) }}</span>
        <span v-if="result.summary.create" class="chip">{{ $t('data_import.new_entries', { n: result.summary.create }) }}</span>
        <span v-if="result.summary.update" class="chip">{{ $t('data_import.updated_entries', { n: result.summary.update }) }}</span>
        <span class="chip">{{ $t('data_import.changes', { n: result.summary.changes }, result.summary.changes) }}</span>
        <span v-if="result.summary.unchanged" class="chip">= {{ $t('data_import.unchanged', { n: result.summary.unchanged }) }}</span>
        <span v-if="result.summary.error" class="chip chip-error"><AppIcon name="alert" /> {{ $t('data_import.with_errors', { n: result.summary.error }) }}</span>
      </div>
      <p v-for="w in result.warnings" :key="w" class="note note-warning">{{ $t(`data_import.warning_${w}`) }}</p>
      <p v-if="result.ignored_columns.length" class="hint">
        {{ $t('data_import.ignored_columns', { n: result.ignored_columns.length }, result.ignored_columns.length) }}
        <code v-for="c in result.ignored_columns.slice(0, 12)" :key="c" class="ignored">{{ c }}</code>
        <span v-if="result.ignored_columns.length > 12">…</span>
      </p>
      <div class="result-actions">
        <label v-if="result.summary.error" class="checkbox-line m-0">
          <input v-model="onlyProblems" type="checkbox" /> {{ $t('data_import.only_problems') }}
        </label>
        <button v-if="canApply(result)" type="button" class="btn-primary" :disabled="busy" @click="run(false)">
          {{ $t('data_import.apply', { n: result.summary.ok }, result.summary.ok) }}
        </button>
        <button v-if="!result.dry_run" type="button" class="btn-secondary" @click="startOver">{{ $t('data_import.next_file') }}</button>
      </div>
      <p v-if="result.dry_run && result.summary.error && result.summary.ok" class="hint-text">{{ $t('data_import.errors_skipped') }}</p>

      <div class="table-wrap">
        <table class="report-table">
          <thead>
            <tr>
              <th>{{ $t('data_import.line') }}</th>
              <th>{{ $t('data_import.status') }}</th>
              <th>{{ $t('data_import.target') }}</th>
              <th class="num">{{ $t('data_import.change_count') }}</th>
              <th>{{ $t('data_import.issues') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in visibleRows(result, onlyProblems)" :key="row.line" :class="rowClass(row.status)">
              <td class="mono">{{ row.line }}</td>
              <td>{{ $t(`data_import.state_${row.status}`) }}<small v-if="row.action && row.status !== 'error'" class="d-block text-muted">{{ $t(`data_import.action_${row.action}`) }}</small></td>
              <td><IconText :text="row.target || '-'" /></td>
              <td class="num mono">{{ row.status === 'ok' ? row.changes : '' }}</td>
              <td>
                <ul v-if="row.errors.length || row.notes.length" class="issue-list">
                  <li v-for="(e, i) in row.errors" :key="`e${i}`" class="error-text">{{ issueText(e, t, te) }}</li>
                  <li v-for="(n, i) in row.notes" :key="`n${i}`" class="text-muted">{{ issueText(n, t, te) }}</li>
                </ul>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-if="result.rows_truncated" class="hint-text">{{ $t('data_import.rows_truncated') }}</p>
    </section>
  </div>
</template>

<script setup>
import IconText from '@/components/ui/IconText.vue'
import { computed, onMounted, reactive, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useStudyMemory } from '@/composables/useStudyMemory'
import { useMetadataRegistry } from '@/composables/useMetadataRegistry'
import { downloadBlob } from '@/utils/systemSettings'
import FileField from '@/components/ui/FileField.vue'
import {
  FORM_TABLES, IMPORT_KINDS, canApply, importAllowed, importFormData, issueText, problemText, rowClass, visibleRows
} from '@/utils/dataImport'

const { t, te } = useI18n()
const auth = useAuth()
const { recallStudy } = useStudyMemory()
const { getAvailableGroupsForTable } = useMetadataRegistry()

const allowed = (k) => auth.can('import', 'edit') && importAllowed(k, auth.canSomewhere)
const kind = ref((IMPORT_KINDS.find(allowed) || IMPORT_KINDS[1]).key)
const options = reactive({ event: '', group: '', mode: 'fill', create_sessions: false, group_id: '', model: '' })
const contentTypes = ref([])
const tableForms = ref([])
const tableFormsLoaded = ref(false)
const formTables = computed(() => contentTypes.value
  .filter(ct => FORM_TABLES[ct.model] && auth.canSomewhere(FORM_TABLES[ct.model], 'edit')))
const tableLabel = (model) => (te(`views.registry.tables.${model}`) ? t(`views.registry.tables.${model}`) : model)
const onTableChange = async () => {
  options.group_id = ''
  tableForms.value = []
  tableFormsLoaded.value = false
  resetResult()
  const ct = contentTypes.value.find(c => c.model === options.model)
  if (ct) tableForms.value = await getAvailableGroupsForTable(ct.id)
  tableFormsLoaded.value = true
}
const events = ref([])
const groups = ref([])
const sessionForms = ref([])
const formsLoaded = ref(false)
const file = ref(null)
const fileInput = ref(null)
const result = ref(null)
const problem = ref('')
const busy = ref(false)
const checking = ref(false)
const onlyProblems = ref(false)

const groupOptions = computed(() => groups.value.filter(g => String(g.event) === String(options.event)))
const templateReady = computed(() => {
  if (kind.value === 'answers') return Boolean(options.event)
  if (kind.value === 'session-forms' || kind.value === 'table-forms') return Boolean(options.group_id)
  return true
})
const templateHint = computed(() => t(`data_import.template_hint_${kind.value}`))

const resetResult = () => {
  result.value = null
  problem.value = ''
}

const startOver = () => {
  resetResult()
  file.value = null
  fileInput.value?.clear()
}

const selectKind = (key) => {
  kind.value = key
  options.group = ''
  options.group_id = ''
  options.model = ''
  tableForms.value = []
  startOver()
}

const onEventChange = () => {
  options.group = ''
  resetResult()
}

const onFile = (event) => {
  file.value = event.target.files?.[0] || null
  resetResult()
}

const requestOptions = () => {
  const base = { mode: options.mode, event: options.event }
  if (kind.value === 'subjects') return { ...base, group: options.group }
  if (kind.value === 'answers') return { ...base, create_sessions: options.create_sessions }
  if (kind.value === 'table-forms') return { mode: options.mode, model: options.model, group_id: options.group_id }
  return { ...base, group_id: options.group_id }
}

const run = async (dryRun) => {
  if (!file.value) return
  busy.value = true
  checking.value = dryRun
  problem.value = ''
  try {
    const res = await api.post(`import/${kind.value}/`, importFormData(file.value, requestOptions(), dryRun), {
      timeout: 0, headers: { 'Content-Type': 'multipart/form-data' }
    })
    result.value = res.data
    onlyProblems.value = false
  } catch (err) {
    const data = err.response?.data
    if (err.response?.status === 400 && data?.error_code) {
      result.value = null
      problem.value = problemText(data, t, te)
    } else {
      reportApiError(err)
    }
  } finally {
    busy.value = false
    checking.value = false
  }
}

const downloadTemplate = async () => {
  const params = {
    answers: { event: options.event, group: options.group || undefined },
    'session-forms': { group_id: options.group_id, event: options.event || undefined },
    'table-forms': { model: options.model, group_id: options.group_id }
  }[kind.value] || {}
  try {
    const res = await api.get(`import/${kind.value}/template/`, { params, responseType: 'blob' })
    const disposition = res.headers?.['content-disposition'] || ''
    const match = disposition.match(/filename="([^"]+)"/)
    downloadBlob(res.data, match ? match[1] : `import_${kind.value}.csv`)
  } catch (err) {
    reportApiError(err)
  }
}

onMounted(async () => {
  try {
    const [evRes, grpRes] = await Promise.all([api.get('events/'), api.get('event-management/groups/')])
    events.value = evRes.data
    groups.value = grpRes.data
    if (['answers', 'recordings'].includes(kind.value)) options.event = String(recallStudy(events.value) ?? '')
  } catch (err) {
    reportApiError(err)
  }
  try {
    contentTypes.value = (await api.get('content-types/')).data
  } catch (err) {
    reportApiError(err)
  }
  if (auth.canSomewhere('sessions', 'edit')) {
    const sessionCt = contentTypes.value.find(c => c.model === 'session')
    if (sessionCt) sessionForms.value = await getAvailableGroupsForTable(sessionCt.id)
  }
  formsLoaded.value = true
})
</script>

<style scoped>
.kind-tabs { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: var(--space-3); margin: var(--space-3) 0; }
.kind-tab { display: flex; flex-direction: column; align-items: flex-start; gap: 4px; text-align: left; padding: var(--space-3); border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface); cursor: pointer; color: var(--text); }
.kind-tab small { color: var(--text-muted); font-size: var(--fs-xs); }
.kind-tab.active { border-color: var(--accent); box-shadow: 0 0 0 1px var(--accent) inset; }
.kind-tab:disabled { opacity: 0.55; cursor: not-allowed; }
.import-card { margin-bottom: var(--space-4); }
.options-row { margin-top: var(--space-3); }
.checkbox-line { display: flex; align-items: center; gap: var(--space-2); font-weight: normal; }
.template-line, .file-line, .result-actions { display: flex; align-items: center; gap: var(--space-3); flex-wrap: wrap; margin-top: var(--space-2); }
.summary-chips { display: flex; flex-wrap: wrap; gap: var(--space-2); margin-bottom: var(--space-2); }
.chip { padding: 2px 10px; border-radius: 999px; border: 1px solid var(--border); background: var(--surface-2); font-size: var(--fs-sm); }
.chip-ok { border-color: var(--success, #16a34a); }
.chip-error { border-color: var(--danger, #dc2626); }
.ignored { margin: 0 4px; }
.table-wrap { max-height: 55vh; overflow: auto; margin-top: var(--space-3); }
.issue-list { margin: 0; padding-left: 1.1em; font-size: var(--fs-sm); }
tr.is-error td { background: color-mix(in srgb, var(--danger, #dc2626) 8%, transparent); }
tr.is-unchanged td { color: var(--text-muted); }
.mono { font-variant-numeric: tabular-nums; }
.num { text-align: right; }
</style>
