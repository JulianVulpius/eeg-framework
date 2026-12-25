<template>
  <div class="audit-log">
    <h1 class="page-title">{{ $t('nav.audit_log') }}</h1>
    <p class="page-lead">{{ $t('audit.hint') }}</p>

    <template v-if="mayRead">
    <form class="filters card" @submit.prevent="search(1)">
      <div class="form-group">
        <label for="audit-action">{{ $t('audit.action') }}</label>
        <select id="audit-action" v-model="filters.action" class="form-control">
          <option value="">{{ $t('audit.all_actions') }}</option>
          <option v-for="action in actions" :key="action" :value="action">{{ actionLabel(action) }}</option>
        </select>
      </div>
      <div class="form-group">
        <label for="audit-q">{{ $t('audit.search') }}</label>
        <input id="audit-q" v-model="filters.q" class="form-control" :placeholder="$t('audit.search_placeholder')" />
      </div>
      <div class="form-group">
        <label for="audit-from">{{ $t('audit.date_from') }}</label>
        <DateInput id="audit-from" v-model="filters.date_from" />
      </div>
      <div class="form-group">
        <label for="audit-to">{{ $t('audit.date_to') }}</label>
        <DateInput id="audit-to" v-model="filters.date_to" />
      </div>
      <div class="filter-actions">
        <button type="submit" class="btn-primary">{{ $t('audit.apply') }}</button>
        <button type="button" class="btn-secondary" @click="resetFilters">{{ $t('audit.reset') }}</button>
        <button type="button" class="btn-secondary" :disabled="exporting" @click="exportCsv">
          <AppIcon name="download" /> {{ $t('audit.export_csv') }}
        </button>
      </div>
    </form>

    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th class="col-15">{{ $t('audit.when') }}</th>
            <th class="col-15">{{ $t('audit.who') }}</th>
            <th class="col-20">{{ $t('audit.action') }}</th>
            <th class="col-25">{{ $t('audit.target') }}</th>
            <th>{{ $t('audit.details') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading"><td colspan="5" class="empty-state">{{ $t('common.loading') }}</td></tr>
          <tr v-else-if="!entries.length"><td colspan="5" class="empty-state">{{ $t('common.no_data') }}</td></tr>
          <template v-else>
          <tr v-for="entry in entries" :key="entry.id">
            <td class="nowrap">{{ formatDate(entry.created_at) }}</td>
            <td>{{ entry.username || '-' }}<small v-if="entry.ip_address" class="text-muted d-block">{{ entry.ip_address }}</small></td>
            <td><span class="badge" :class="actionClass(entry.action)">{{ actionLabel(entry.action) }}</span></td>
            <td>
              <span v-if="entry.target_type" class="text-muted">{{ entry.target_type }}{{ entry.target_id ? ` #${entry.target_id}` : '' }}:</span>
              {{ entryLabel(entry.target_label) }}
            </td>
            <td class="details">{{ detailText(entry.details) }}</td>
          </tr>
          </template>
        </tbody>
      </table>
    </div>

    <div v-if="count > pageSize" class="pager">
      <button type="button" class="btn-secondary btn-sm" :disabled="page <= 1" @click="search(page - 1)">
        <AppIcon name="arrowLeft" /> {{ $t('audit.newer') }}
      </button>
      <span>{{ $t('audit.page_of', { page, pages }) }}</span>
      <button type="button" class="btn-secondary btn-sm" :disabled="page >= pages" @click="search(page + 1)">
        {{ $t('audit.older') }} <AppIcon name="arrowRight" />
      </button>
    </div>
    </template>
    <RetentionCard v-if="auth.can('settings', 'view')" @cleaned="mayRead && search(1)" />
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import DateInput from '@/components/ui/DateInput.vue'
import RetentionCard from '@/components/domain/admin/RetentionCard.vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useFormatters } from '@/composables/useFormatters'
import { downloadBlob } from '@/utils/files'
import { localDay } from '@/utils/dates'
import { latestOnly } from '@/utils/latest'

const { t, te } = useI18n()
const { formatDate } = useFormatters()

const auth = useAuth()
const mayRead = computed(() => auth.can('audit', 'view'))
const pageSize = 50
const entries = ref([])
const actions = ref([])
const count = ref(0)
const page = ref(1)
const loading = ref(true)
const filters = reactive({ action: '', q: '', date_from: '', date_to: '' })

const pages = computed(() => Math.max(1, Math.ceil(count.value / pageSize)))

const actionLabel = (action) => (te(`audit.actions.${action}`) ? t(`audit.actions.${action}`) : action)
const actionClass = (action) => {
  if (['login_failed', 'account_locked', 'deleted'].includes(action)) return 'badge-danger'
  if (['password_reset', 'user_changed', 'role_changed', 'view_as_started', 'export'].includes(action)) return 'badge-warning'
  return 'badge-neutral'
}

const entryLabel = (label) =>
  String(label || '-').replace(/\(([\w-]+)\)/, (all, word) => (te(`audit.values.${word}`) ? `(${t(`audit.values.${word}`)})` : all))
const labelOf = (key) => (te(`audit.keys.${key}`) ? t(`audit.keys.${key}`) : key)
const linesOf = (details, separator) => Object.entries(details).map(([key, value]) => `${labelOf(key)}: ${valueText(value)}`).join(separator)
const valueText = (value) => {
  if (Array.isArray(value)) return value.join(', ') || '-'
  if (value && typeof value === 'object') return linesOf(value, '; ')
  if (typeof value === 'boolean') return t(value ? 'common.yes' : 'common.no')
  return te(`audit.values.${value}`) ? t(`audit.values.${value}`) : String(value)
}
const detailText = (details) => linesOf(details || {}, ' · ')

const ask = latestOnly()
const search = async (target = 1) => {
  const isLatest = ask()
  loading.value = true
  try {
    const params = { page: target, page_size: pageSize }
    for (const [key, value] of Object.entries(filters)) if (value) params[key] = value
    const response = await api.get('audit-log/', { params })
    if (!isLatest()) return
    entries.value = response.data.results
    count.value = response.data.count
    actions.value = response.data.actions || actions.value
    page.value = target
  } catch (error) {
    if (error.response?.status === 404 && target > 1) return search(1)
    reportApiError(error)
  } finally {
    if (isLatest()) loading.value = false
  }
}

const exporting = ref(false)
const exportCsv = async () => {
  exporting.value = true
  try {
    const params = {}
    for (const [key, value] of Object.entries(filters)) if (value) params[key] = value
    const response = await api.get('audit-log/export/', { params, responseType: 'blob', timeout: 120000 })
    downloadBlob(response.data, `audit_log_${localDay()}.csv`)
  } catch (error) {
    reportApiError(error)
  } finally {
    exporting.value = false
  }
}

const resetFilters = () => {
  Object.assign(filters, { action: '', q: '', date_from: '', date_to: '' })
  search(1)
}

onMounted(() => { if (mayRead.value) search(1) })
</script>

<style scoped>
.filters { display: flex; flex-wrap: wrap; gap: var(--space-3); align-items: flex-end; padding: var(--space-4); margin-bottom: var(--space-4); }
.filters .form-group { margin: 0; min-width: 160px; flex: 1; }
.filter-actions { display: flex; gap: var(--space-2); flex-wrap: wrap; }
.nowrap { white-space: nowrap; }
.details { font-size: var(--fs-xs); color: var(--text-2); word-break: break-word; }
.pager { display: flex; justify-content: center; align-items: center; gap: var(--space-4); margin-top: var(--space-4); font-size: var(--fs-sm); }
</style>
