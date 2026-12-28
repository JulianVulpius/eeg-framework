<template>
  <div class="session-history">
    <div class="page-header">
      <h1>{{ $t('views.export.title') }}</h1>
      <router-link to="/sessions/list" class="btn-secondary no-underline"><AppIcon name="list" /> {{ $t('nav.sessions') }}</router-link>
    </div>

    <div class="export-layout">
      <section class="card export-card">
        <h3>{{ $t('views.export.filters') }}</h3>
        <p v-if="listed.length" class="note listed" data-testid="export-listed">
          {{ $t('views.export.from_list', listed.length) }}
          <button type="button" class="btn-link" @click="listed = []">{{ $t('views.export.from_list_off') }}</button>
        </p>

        <div class="form-group">
          <BaseSearchSelect
            v-model="filters.event"
            :options="events"
            :label="$t('views.export.study')"
            :nullLabel="$t('views.export.all_studies')"
          />
        </div>

        <div v-if="filters.event" class="form-row">
          <div class="form-group flex-1">
            <label>{{ $t('views.export.groups') }}</label>
            <SearchableCheckboxGroup v-model="filters.groups" :options="groupOptions" :searchPlaceholder="$t('common.search')" />
            <p class="hint-text">{{ $t('views.export.none_means_all') }}</p>
          </div>
          <div class="form-group flex-1">
            <label>{{ $t('views.export.page_groups') }}</label>
            <SearchableCheckboxGroup v-model="filters.pageGroups" :options="pageGroupOptions" :searchPlaceholder="$t('common.search')" />
            <p class="hint-text">{{ $t('views.export.none_means_all') }}</p>
          </div>
        </div>

        <div v-if="filters.event && format !== 'bids' && formOptions.length > 1" class="form-group" data-testid="export-forms">
          <label>{{ $t('views.export.forms') }}</label>
          <SearchableCheckboxGroup v-model="filters.forms" :options="formOptions" :searchPlaceholder="$t('common.search')" />
          <p class="hint-text">{{ $t('views.export.none_means_all') }}</p>
        </div>

        <label class="export-check">
          <input v-model="filters.complete" type="checkbox" data-testid="export-complete" /> {{ $t('views.export.only_complete') }}
        </label>

        <div class="form-group">
          <BaseSearchSelect
            v-model="filters.subject"
            :options="subjectOptions"
            :label="$t('views.export.subject')"
            :nullLabel="$t('views.export.all_subjects')"
          />
        </div>

        <div class="form-row">
          <div class="form-group flex-1">
            <label>{{ $t('views.export.date_from') }}</label>
            <DateInput v-model="filters.dateFrom" />
          </div>
          <div class="form-group flex-1">
            <label>{{ $t('views.export.date_to') }}</label>
            <DateInput v-model="filters.dateTo" />
          </div>
        </div>

        <div class="form-row">
          <div class="form-group flex-1">
            <label>{{ $t('views.export.age_min') }}</label>
            <input type="number" min="0" v-model="filters.ageMin" class="form-control" />
          </div>
          <div class="form-group flex-1">
            <label>{{ $t('views.export.age_max') }}</label>
            <input type="number" min="0" v-model="filters.ageMax" class="form-control" />
          </div>
        </div>
        <p class="hint-text">{{ $t('views.export.age_hint') }}</p>

        <div class="export-result">
        <div class="preview-box">
          <div v-if="isPreviewLoading" class="text-muted">{{ $t('common.loading') }}</div>
          <template v-else-if="preview && format === 'bids'">
            <div class="preview-grid">
              <div>
                <span class="preview-number">{{ preview.xdf_sessions ?? 0 }}</span>{{ $t('views.export.preview_bids_sessions',
                  { n: preview.sessions }) }}
              </div>
              <div><span class="preview-number">{{ preview.subjects }}</span>{{ $t('views.export.preview_subjects', preview.subjects) }}</div>
              <div>
                <span class="preview-number">{{ preview.xdf_files ?? 0 }}</span>{{ $t('views.export.preview_bids_files',
                  { size: formatBytes(preview.files_bytes) }) }}
              </div>
            </div>
            <p v-if="preview.sessions && !preview.xdf_sessions" class="hint-text">{{ $t('views.export.bids_none') }}</p>
            <p v-else-if="preview.sessions > (preview.xdf_sessions ?? 0)" class="hint-text">{{ $t('views.export.bids_partial') }}</p>
          </template>
          <template v-else-if="preview">
            <div class="preview-grid">
              <div><span class="preview-number">{{ preview.sessions }}</span>{{ $t('views.export.preview_sessions', preview.sessions) }}</div>
              <div><span class="preview-number">{{ preview.subjects }}</span>{{ $t('views.export.preview_subjects', preview.subjects) }}</div>
              <div>
                <span class="preview-number">{{ answerColumns }}</span>{{ $t('views.export.preview_columns', answerColumns) }}
              </div>
              <div>
                <span class="preview-number">{{ preview.files }}</span>{{ $t('views.export.preview_files',
                  { size: formatBytes(preview.files_bytes) }, preview.files) }}
              </div>
              <div v-if="preview.biosignal_samples">
                <span class="preview-number">{{ preview.biosignal_samples }}</span>{{ $t('views.export.preview_biosignals') }}
              </div>
            </div>
            <p v-if="format === 'subject' && preview.subject_rows > preview.subjects" class="hint-text">
              {{ $t('views.export.subject_rows', { n: preview.subject_rows }) }}
            </p>
            <p v-if="format !== 'zip' && preview.files" class="hint-text">{{ $t('views.export.files_only_zip') }}</p>
            <p v-if="format !== 'zip' && preview.biosignal_samples" class="hint-text">{{ $t('views.export.biosignals_only_zip') }}</p>
          </template>
        </div>

        <p v-if="last" class="hint-text" data-testid="export-last">
          {{ $t('views.export.last', { date: formatDay(last.at), what: lastText }) }}
          <button type="button" class="btn-link" @click="repeat">{{ $t('views.export.last_again') }}</button>
        </p>
        <button class="btn-primary download-btn"
                :disabled="!canDownload" @click="download">
          {{ isDownloading ? $t('views.export.downloading') : $t('views.export.download') }}
        </button>
        <p v-if="lastFile" class="hint-text export-done" data-testid="export-done" role="status">
          {{ $t('views.export.saved_as', { name: lastFile }) }}
        </p>
        <button v-if="isTable" type="button" class="btn-link codebook-link" data-testid="export-codebook"
                :disabled="!canDownload" @click="downloadCodebook">
          {{ $t('views.export.codebook') }}
        </button>
        </div>
      </section>

      <section class="card export-card">
        <h3>{{ $t('views.export.format') }}</h3>
        <label v-for="option in formatOptions" :key="option.value" class="format-option" :class="{ 'is-selected': format === option.value }">
          <input type="radio" name="export-format" :value="option.value" v-model="format" />
          <span>
            <strong>{{ option.label }}</strong>
            <small>{{ option.desc }}</small>
          </span>
        </label>

        <div v-if="format !== 'bids'" class="form-group mt-15">
          <label for="export-file-type">{{ $t('views.export.file_type') }}</label>
          <select id="export-file-type" v-model="fileType" class="form-control">
            <option v-for="type in FILE_TYPES" :key="type" :value="type">{{ $t(`views.export.file_${type}`) }}</option>
          </select>
          <p class="hint-text" data-testid="export-file-hint">{{ $t(fileHint) }}</p>
        </div>
        <template v-else>
          <label class="export-check mt-15">
            <input v-model="leaveOut" type="checkbox" data-testid="export-leave-out" /> {{ $t('views.export.leave_out') }}
          </label>
          <p class="hint-text">{{ $t(leaveOut ? 'views.export.leave_out_done' : 'views.export.leave_out_hint') }}</p>
        </template>
      </section>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, nextTick } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import DateInput from '@/components/ui/DateInput.vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import SearchableCheckboxGroup from '@/components/ui/SearchableCheckboxGroup.vue'
import { useExportMemory } from '@/composables/useExportMemory'
import { useFormatters } from '@/composables/useFormatters'
import { useStudyMemory } from '@/composables/useStudyMemory'
import { useDownload } from '@/composables/useDownload'
import { formatBytes } from '@/utils/files/files'
import { latestOnly } from '@/utils/latest'
import { isGiven } from '@/utils/values'

const FILE_TYPES = ['xlsx', 'semicolon', 'comma']
const NO_FILTERS = {
  event: null, groups: [], pageGroups: [], forms: [], complete: false, subject: null, dateFrom: '', dateTo: '', ageMin: '',
  ageMax: ''
}

const { t } = useI18n()
const route = useRoute()

const { recallStudy, rememberStudy } = useStudyMemory()
const { recallExport, rememberExport } = useExportMemory()
const { formatDay } = useFormatters()
const events = ref([])
const groups = ref([])
const pageGroups = ref([])
const subjects = ref([])

const filters = ref({ ...NO_FILTERS })
const formOptions = ref([])
const listed = ref([])
const format = ref('wide')
const fileType = ref('xlsx')
const leaveOut = ref(false)
const preview = ref(null)
const answerColumns = computed(() => (format.value === 'subject' ? preview.value.subject_columns : preview.value.answer_columns))
const isPreviewLoading = ref(false)
const { busy: isDownloading, download: saveFile } = useDownload()
const lastFile = ref('')
const remembered = ref(0)

const formatOptions = computed(() => [
  { value: 'wide', label: t('views.export.format_wide'), desc: t('views.export.format_wide_desc') },
  { value: 'subject', label: t('views.export.format_subject'), desc: t('views.export.format_subject_desc') },
  { value: 'long', label: t('views.export.format_long'), desc: t('views.export.format_long_desc') },
  { value: 'zip', label: t('views.export.format_zip'), desc: t('views.export.format_zip_desc') },
  { value: 'bids', label: t('views.export.format_bids'), desc: t('views.export.format_bids_desc') }
])

const fileHint = computed(() => {
  if (fileType.value !== 'xlsx') return 'views.export.file_csv_hint'
  return format.value === 'zip' ? 'views.export.file_xlsx_zip' : 'views.export.file_xlsx_hint'
})
const isTable = computed(() => ['wide', 'subject', 'long'].includes(format.value))
const canDownload = computed(() => {
  if (isDownloading.value || !preview.value?.sessions) return false
  return format.value !== 'bids' || Boolean(preview.value.xdf_sessions)
})
const selectedEvent = computed(() => events.value.find(study => study.id === filters.value.event))
const groupOptions = computed(() => groups.value.filter(group => group.event === filters.value.event))
const pageGroupOptions = computed(() => {
  const ids = selectedEvent.value?.page_groups || []
  return pageGroups.value.filter(group => ids.includes(group.id))
})
const subjectOptions = computed(() => subjects.value.map(subject => ({ id: subject.id, name: subject.identifier })))

const params = computed(() => {
  const chosen = filters.value
  const result = { layout: format.value }
  if (format.value !== 'bids') result.file_type = fileType.value
  else if (leaveOut.value) result.originals = 0
  if (listed.value.length) result.sessions = listed.value.join(',')
  if (chosen.event) result.event = chosen.event
  if (chosen.groups.length) result.group = chosen.groups.join(',')
  if (chosen.pageGroups.length) result.page_group = chosen.pageGroups.join(',')
  if (chosen.forms.length && format.value !== 'bids') result.forms = chosen.forms.join(',')
  if (chosen.complete) result.complete = 1
  if (chosen.subject) result.subject = chosen.subject
  if (chosen.dateFrom) result.date_from = chosen.dateFrom
  if (chosen.dateTo) result.date_to = chosen.dateTo
  if (isGiven(chosen.ageMin)) result.age_min = chosen.ageMin
  if (isGiven(chosen.ageMax)) result.age_max = chosen.ageMax
  return result
})

let previewTimer = null
const askPreview = latestOnly()
const loadPreview = () => {
  clearTimeout(previewTimer)
  const isLatest = askPreview()
  previewTimer = setTimeout(async () => {
    isPreviewLoading.value = true
    try {
      const response = await api.get('export/sessions/', { params: { ...params.value, preview: 1 }, timeout: 0 })
      if (!isLatest()) return
      preview.value = response.data
      const known = new Set(formOptions.value.map(form => form.id))
      formOptions.value = [...formOptions.value, ...(response.data.forms || []).filter(form => !known.has(form.id))]
        .sort((a, b) => a.name.localeCompare(b.name))
    } catch (error) {
      reportApiError(error)
    } finally {
      if (isLatest()) isPreviewLoading.value = false
    }
  }, 300)
}

watch(params, () => {
  lastFile.value = ''
  loadPreview()
}, { deep: true })
watch(() => filters.value.event, (id) => {
  filters.value.groups = []
  filters.value.pageGroups = []
  filters.value.forms = []
  formOptions.value = []
  if (id) rememberStudy(id)
})

const settings = computed(() => ({ format: format.value, fileType: fileType.value, leaveOut: leaveOut.value, ...filters.value, event: undefined }))
const last = computed(() => {
  const found = remembered.value >= 0 && !listed.value.length ? recallExport(filters.value.event) : null
  return found && JSON.stringify(found.settings) !== JSON.stringify(settings.value) ? found : null
})
const namesOf = (options, chosen) => options.filter(option => (chosen || []).includes(option.id)).map(option => option.name)
const lastText = computed(() => {
  const used = last.value?.settings || {}
  const isFiltered = ['subject', 'dateFrom', 'dateTo', 'ageMin', 'ageMax'].some(field => used[field])
  return [
    formatOptions.value.find((option) => option.value === used.format)?.label,
    used.format !== 'bids' && FILE_TYPES.includes(used.fileType) && t(`views.export.file_${used.fileType}`),
    ...namesOf(groupOptions.value, used.groups),
    ...namesOf(pageGroupOptions.value, used.pageGroups),
    ...namesOf(formOptions.value, used.forms),
    used.complete && t('views.export.only_complete'),
    isFiltered && t('views.export.last_filtered'),
    t('views.export.last_sessions', last.value?.sessions ?? 0)
  ].filter(Boolean).join(', ')
})
const repeat = () => {
  const { format: layout, fileType: type, leaveOut: lean, ...chosen } = last.value.settings
  format.value = formatOptions.value.some(option => option.value === layout) ? layout : 'wide'
  fileType.value = FILE_TYPES.includes(type) ? type : 'xlsx'
  leaveOut.value = Boolean(lean)
  filters.value = { ...NO_FILTERS, ...chosen, event: filters.value.event }
}

const saveExport = async (query) => {
  const tableEnding = fileType.value === 'xlsx' ? 'xlsx' : 'csv'
  const name = await saveFile('export/sessions/', `export.${isTable.value ? tableEnding : 'zip'}`, query)
  if (name) lastFile.value = name
  return name
}
const downloadCodebook = () => saveExport({ ...params.value, codebook: 1 })
const download = async () => {
  const name = await saveExport(params.value)
  if (!name || listed.value.length) return
  rememberExport(filters.value.event, settings.value, preview.value?.sessions ?? 0)
  remembered.value++
}

const idsIn = (value) => String(value || '').split(',').map(Number).filter(id => Number.isInteger(id) && id > 0)
const applyQueryFilters = async () => {
  const query = route.query
  listed.value = idsIn(query.sessions)
  const study = (query.subject || query.sessions) && !query.event ? null : recallStudy(events.value, query.event)
  if (study) {
    filters.value.event = study
    await nextTick()
  }
  if (query.group) filters.value.groups = idsIn(query.group)
  if (query.page_group) filters.value.pageGroups = idsIn(query.page_group)
  if (query.subject) filters.value.subject = Number(query.subject)
  if (query.date_from) filters.value.dateFrom = String(query.date_from)
  if (query.date_to) filters.value.dateTo = String(query.date_to)
}

onMounted(async () => {
  try {
    const [studies, allGroups, allPageGroups, allSubjects] = await Promise.all([
      api.get('events/'), api.get('event-management/groups/'), api.get('page-groups/'), api.get('subjects/')
    ])
    events.value = studies.data.filter(entry => !entry.is_practice || String(entry.id) === route.query.event)
    groups.value = allGroups.data
    pageGroups.value = allPageGroups.data
    subjects.value = allSubjects.data
    await applyQueryFilters()
  } catch (error) {
    reportApiError(error)
  }
  loadPreview()
})
</script>

<style scoped>
.export-layout { display: grid; grid-template-columns: minmax(0, 3fr) minmax(0, 2fr); gap: var(--space-5); align-items: start; }
@media (max-width: 1000px) { .export-layout { grid-template-columns: 1fr; } }
.export-card h3 { margin-top: 0; }
.format-option {
  display: flex; gap: var(--space-3); align-items: flex-start; cursor: pointer;
  padding: var(--space-3); border: 1px solid var(--border); border-radius: var(--radius); margin-bottom: var(--space-2);
  font-weight: normal;
}
.format-option.is-selected { border-color: var(--accent); background: var(--accent-subtle); }
.format-option span { display: flex; flex-direction: column; gap: 2px; }
.format-option small { color: var(--text-muted); }
.export-result { position: sticky; bottom: calc(-1 * var(--space-6)); z-index: 2;
  margin: var(--space-4) calc(-1 * var(--space-5)) calc(-1 * var(--space-5)); padding: var(--space-3) var(--space-5) var(--space-4);
  background: var(--surface); border-top: 1px solid var(--border); border-radius: 0 0 var(--radius-lg) var(--radius-lg); }
.preview-box { margin: 0 0 var(--space-3); padding: var(--space-3); background: var(--surface-2); border-radius: var(--radius); min-height: 60px; }
.preview-box p { margin-bottom: 0; }
.preview-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: var(--space-2); font-size: var(--fs-sm);
  color: var(--text-2); }
.preview-number { display: block; font-size: var(--fs-xl); font-weight: var(--fw-semibold); color: var(--text); }
.download-btn { width: 100%; }
.export-result > .hint-text { margin: 0 0 var(--space-2); }
.export-result > .export-done { margin: var(--space-2) 0 0; }
.codebook-link { margin-top: var(--space-2); }
.export-check { display: flex; align-items: center; gap: var(--space-2); font-weight: normal; margin: 0 0 var(--space-4); }
.export-check.mt-15 { margin-bottom: 0; }
</style>
