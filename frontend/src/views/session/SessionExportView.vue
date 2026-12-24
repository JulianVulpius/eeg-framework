<template>
  <div class="session-history">
    <div class="page-header">
      <h1>{{ $t('views.export.title') }}</h1>
      <router-link to="/sessions/list" class="btn-secondary no-underline"><AppIcon name="list" /> {{ $t('nav.sessions') }}</router-link>
    </div>

    <div class="export-layout">
      <section class="card export-card">
        <h3>{{ $t('views.export.filters') }}</h3>

        <div class="form-group">
          <BaseSearchSelect
            v-model="filters.event"
            :options="events"
            :label="$t('views.export.study')"
            :nullLabel="$t('views.export.all_studies')"
          />
        </div>

        <div v-if="filters.event" class="form-row form-columns">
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

        <div class="form-group">
          <BaseSearchSelect
            v-model="filters.subject"
            :options="subjectOptions"
            :label="$t('views.export.subject')"
            :nullLabel="$t('views.export.all_subjects')"
          />
        </div>

        <div class="form-row form-columns">
          <div class="form-group flex-1">
            <label>{{ $t('views.export.date_from') }}</label>
            <DateInput v-model="filters.dateFrom" />
          </div>
          <div class="form-group flex-1">
            <label>{{ $t('views.export.date_to') }}</label>
            <DateInput v-model="filters.dateTo" />
          </div>
        </div>

        <div class="form-row form-columns">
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
          <div v-if="isPreviewLoading" class="text-muted">{{ $t('common.loading') }}…</div>
          <template v-else-if="preview && format === 'bids'">
            <div class="preview-grid">
              <div><span class="preview-number">{{ preview.xdf_sessions ?? 0 }}</span>{{ $t('views.export.preview_bids_sessions', { n: preview.sessions }) }}</div>
              <div><span class="preview-number">{{ preview.subjects }}</span>{{ $t('views.export.preview_subjects') }}</div>
              <div><span class="preview-number">{{ preview.xdf_files ?? 0 }}</span>{{ $t('views.export.preview_bids_files', { size: formatBytes(preview.files_bytes) }) }}</div>
            </div>
            <p v-if="preview.sessions && !preview.xdf_sessions" class="hint-text">{{ $t('views.export.bids_none') }}</p>
            <p v-else-if="preview.sessions > (preview.xdf_sessions ?? 0)" class="hint-text">{{ $t('views.export.bids_partial') }}</p>
          </template>
          <template v-else-if="preview">
            <div class="preview-grid">
              <div><span class="preview-number">{{ preview.sessions }}</span>{{ $t('views.export.preview_sessions') }}</div>
              <div><span class="preview-number">{{ preview.subjects }}</span>{{ $t('views.export.preview_subjects') }}</div>
              <div><span class="preview-number">{{ preview.answer_columns }}</span>{{ $t('views.export.preview_columns') }}</div>
              <div><span class="preview-number">{{ preview.files }}</span>{{ $t('views.export.preview_files', { size: formatBytes(preview.files_bytes) }) }}</div>
              <div v-if="preview.biosignal_samples"><span class="preview-number">{{ preview.biosignal_samples }}</span>{{ $t('views.export.preview_biosignals') }}</div>
            </div>
            <p v-if="format !== 'zip' && preview.files" class="hint-text">{{ $t('views.export.files_only_zip') }}</p>
            <p v-if="format !== 'zip' && preview.biosignal_samples" class="hint-text">{{ $t('views.export.biosignals_only_zip') }}</p>
          </template>
        </div>

        <button class="btn-primary download-btn" :disabled="isDownloading || !preview || !preview.sessions || (format === 'bids' && !preview.xdf_sessions)" @click="download">
          {{ isDownloading ? $t('views.export.downloading') : $t('views.export.download') }}
        </button>
        <p v-if="lastFile" class="hint-text export-done" data-testid="export-done" role="status">{{ $t('views.export.saved_as', { name: lastFile }) }}</p>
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
          <label>{{ $t('views.export.delimiter') }}</label>
          <select v-model="delimiter" class="form-control">
            <option value="semicolon">{{ $t('views.export.delimiter_semicolon') }}</option>
            <option value="comma">{{ $t('views.export.delimiter_comma') }}</option>
          </select>
        </div>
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
import { useStudyMemory } from '@/composables/useStudyMemory'
import { localClock, localDay } from '@/utils/dates'
import { downloadBlob, formatBytes } from '@/utils/files'

const { t } = useI18n()
const route = useRoute()

const { recallStudy, rememberStudy } = useStudyMemory()
const events = ref([])
const groups = ref([])
const pageGroups = ref([])
const subjects = ref([])

const filters = ref({ event: null, groups: [], pageGroups: [], subject: null, dateFrom: '', dateTo: '', ageMin: '', ageMax: '' })
const format = ref('wide')
const delimiter = ref('semicolon')
const preview = ref(null)
const isPreviewLoading = ref(false)
const isDownloading = ref(false)

const formatOptions = computed(() => [
  { value: 'wide', label: t('views.export.format_wide'), desc: t('views.export.format_wide_desc') },
  { value: 'long', label: t('views.export.format_long'), desc: t('views.export.format_long_desc') },
  { value: 'zip', label: t('views.export.format_zip'), desc: t('views.export.format_zip_desc') },
  { value: 'bids', label: t('views.export.format_bids'), desc: t('views.export.format_bids_desc') }
])

const selectedEvent = computed(() => events.value.find(e => e.id === filters.value.event))
const groupOptions = computed(() => groups.value.filter(g => g.event === filters.value.event))
const pageGroupOptions = computed(() => {
  const ids = selectedEvent.value?.page_groups || []
  return pageGroups.value.filter(pg => ids.includes(pg.id))
})
const subjectOptions = computed(() => subjects.value.map(s => ({ id: s.id, name: s.identifier })))

const params = computed(() => {
  const f = filters.value
  const result = { layout: format.value, delimiter: delimiter.value }
  if (f.event) result.event = f.event
  if (f.groups.length) result.group = f.groups.join(',')
  if (f.pageGroups.length) result.page_group = f.pageGroups.join(',')
  if (f.subject) result.subject = f.subject
  if (f.dateFrom) result.date_from = f.dateFrom
  if (f.dateTo) result.date_to = f.dateTo
  if (f.ageMin !== '' && f.ageMin !== null) result.age_min = f.ageMin
  if (f.ageMax !== '' && f.ageMax !== null) result.age_max = f.ageMax
  return result
})


let previewTimer = null
let previewRequest = 0
const loadPreview = () => {
  clearTimeout(previewTimer)
  previewTimer = setTimeout(async () => {
    const requestId = ++previewRequest
    isPreviewLoading.value = true
    try {
      const res = await api.get('export/sessions/', { params: { ...params.value, preview: 1 }, timeout: 0 })
      if (requestId === previewRequest) preview.value = res.data
    } catch (error) {
      reportApiError(error)
    } finally {
      if (requestId === previewRequest) isPreviewLoading.value = false
    }
  }, 300)
}

watch(params, loadPreview, { deep: true })
watch(() => filters.value.event, (id) => {
  filters.value.groups = []
  filters.value.pageGroups = []
  if (id) rememberStudy(id)
})

const lastFile = ref('')
const download = async () => {
  isDownloading.value = true
  try {
    const res = await api.get('export/sessions/', { params: params.value, responseType: 'blob', timeout: 0 })
    const stamp = `${localDay()}${localClock()}`.replace(/[-:]/g, '')
    const name = format.value === 'bids' ? `bids_${stamp}.zip`
      : (format.value === 'zip' ? `sessions_${stamp}.zip` : `sessions_${format.value}_${stamp}.csv`)
    downloadBlob(res.data, name)
    lastFile.value = name
  } catch (error) {
    reportApiError(error)
  } finally {
    isDownloading.value = false
  }
}

const ids = (value) => String(value || '').split(',').map(Number).filter(n => Number.isInteger(n) && n > 0)
const applyQueryFilters = async () => {
  const q = route.query
  const study = q.subject && !q.event ? null : recallStudy(events.value, q.event)
  if (study) {
    filters.value.event = study
    await nextTick()
  }
  if (q.group) filters.value.groups = ids(q.group)
  if (q.page_group) filters.value.pageGroups = ids(q.page_group)
  if (q.subject) filters.value.subject = Number(q.subject)
  if (q.date_from) filters.value.dateFrom = String(q.date_from)
  if (q.date_to) filters.value.dateTo = String(q.date_to)
}

onMounted(async () => {
  try {
    const [evRes, grpRes, pgRes, subRes] = await Promise.all([
      api.get('events/'), api.get('event-management/groups/'), api.get('page-groups/'), api.get('subjects/')
    ])
    events.value = evRes.data.filter(e => !e.is_practice)
    groups.value = grpRes.data
    pageGroups.value = pgRes.data
    subjects.value = subRes.data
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
.export-result { position: sticky; bottom: 0; z-index: 2; margin: var(--space-4) calc(-1 * var(--space-5)) calc(-1 * var(--space-5)); padding: var(--space-3) var(--space-5) var(--space-4); background: var(--surface); border-top: 1px solid var(--border); border-radius: 0 0 var(--radius-lg) var(--radius-lg); }
.preview-box { margin: 0 0 var(--space-3); padding: var(--space-3); background: var(--surface-2); border-radius: var(--radius); min-height: 60px; }
.preview-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: var(--space-2); font-size: var(--fs-sm); color: var(--text-2); }
.preview-number { display: block; font-size: var(--fs-xl); font-weight: var(--fw-semibold); color: var(--text); }
.download-btn { width: 100%; }
.mt-15 { margin-top: 15px; }
</style>
