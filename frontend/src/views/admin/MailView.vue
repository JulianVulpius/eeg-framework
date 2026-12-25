<template>
  <div class="mail-view">
    <h1 class="page-title">{{ $t('nav.mail') }}</h1>
    <p class="page-lead">{{ $t('mail.page_hint') }}</p>

    <div v-if="status && canSee" class="mail-grid">
      <section class="card block">
        <h2 class="block-title">{{ $t('mail.settings_title') }}</h2>
        <dl class="facts">
          <dt>{{ $t('mail.mode') }}</dt>
          <dd>
            <span class="badge" :class="modeClass">{{ $t(`mail.modes.${status.mode}`) }}</span>
            <small class="d-block text-muted">{{ $t(`mail.mode_desc.${status.mode}`) }}</small>
          </dd>
          <template v-if="status.folder">
            <dt>{{ $t('mail.folder') }}</dt>
            <dd><code>{{ status.folder }}</code></dd>
          </template>
          <template v-if="status.smtp_host">
            <dt>{{ $t('mail.smtp_server') }}</dt>
            <dd><code>{{ status.smtp_host }}</code><span v-if="status.smtp_user"> · {{ status.smtp_user }}</span></dd>
          </template>
          <dt>{{ $t('mail.sender') }}</dt>
          <dd>{{ status.from_address }}</dd>
          <dt>{{ $t('mail.app_address') }}</dt>
          <dd>
            <code>{{ status.app_url }}</code>
            <small v-if="status.app_url_is_local" class="d-block warning-text"><AppIcon name="alert" /> {{ $t('mail.app_address_local') }}</small>
          </dd>
          <dt>{{ $t('mail.lab_network') }}</dt>
          <dd>
            {{ status.lan ? $t('mail.lan_on', { addresses: status.lan_addresses.join(', ') || '-' }) : $t('mail.lan_off') }}
          </dd>
        </dl>
        <p class="hint">{{ $t('mail.settings_hint') }}</p>
      </section>

      <section class="card block">
        <h2 class="block-title">{{ $t('mail.test_title') }}</h2>
        <form @submit.prevent="sendTest">
          <div class="form-group">
            <label for="mail-test-to">{{ $t('mail.address') }}</label>
            <input id="mail-test-to" v-model="testTo" type="email" class="form-control" :placeholder="$t('mail.test_placeholder')" />
          </div>
          <BaseInputError :message="testError" />
          <button type="submit" class="btn-primary" :disabled="testing || !canEdit"><AppIcon name="mail" /> {{ $t('mail.test_send') }}</button>
          <p v-if="testResult" class="hint result">{{ testResult }}</p>
        </form>
      </section>
    </div>

    <template v-if="canLog">
    <h2 class="section-title">{{ $t('mail.log_title') }}</h2>
    <div class="filters">
      <select v-model="filters.status" class="form-control" :aria-label="$t('admin.status')" @change="load(1)">
        <option value="">{{ $t('mail.all_statuses') }}</option>
        <option v-for="entry in MAIL_STATUSES" :key="entry" :value="entry">{{ $t(`mail.status.${entry}`) }}</option>
      </select>
      <select v-model="filters.template" class="form-control" :aria-label="$t('mail.template')" @change="load(1)">
        <option value="">{{ $t('mail.all_templates') }}</option>
        <option v-for="tpl in templates" :key="tpl" :value="tpl">{{ $t(`mail.templates.${tpl}`) }}</option>
      </select>
    </div>
    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th class="col-15">{{ $t('audit.when') }}</th>
            <th class="col-20">{{ $t('mail.recipient') }}</th>
            <th class="col-15">{{ $t('mail.template') }}</th>
            <th>{{ $t('mail.subject') }}</th>
            <th class="col-15">{{ $t('admin.status') }}</th>
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!entries.length"><td colspan="6" class="empty-state">{{ loading ? $t('common.loading') : $t('common.no_data') }}</td></tr>
          <tr v-for="entry in entries" :key="entry.id">
            <td class="nowrap">{{ formatDate(entry.created_at) }}</td>
            <td>{{ entry.recipient_name || '-' }}<small class="d-block text-muted">{{ entry.to_address || $t('mail.no_address') }}</small></td>
            <td>{{ $t(`mail.templates.${entry.template}`) }}</td>
            <td>{{ entry.subject }}</td>
            <td>
              <span class="badge" :class="statusClass(entry.status)">{{ $t(`mail.status.${entry.status}`) }}</span>
              <small v-if="entry.error" class="d-block error-text">{{ entry.error }}</small>
            </td>
            <td class="actions-cell">
              <div class="row-actions">
                <button type="button" class="btn-icon" :title="$t('mail.show_text')" :aria-label="`${$t('mail.show_text')}: ${entry.subject}`"
                        @click="shown = entry">
                  <AppIcon name="eye" />
                </button>
                <a class="btn-icon no-underline" :href="emlUrl(entry)" :title="$t('mail.download_eml')"
                   :aria-label="`${$t('mail.download_eml')}: ${entry.subject}`">
                  <AppIcon name="download" />
                </a>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <div v-if="count > pageSize" class="pager">
      <button type="button" class="btn-secondary btn-sm" :disabled="page <= 1" @click="load(page - 1)">
        <AppIcon name="arrowLeft" /> {{ $t('audit.newer') }}
      </button>
      <span>{{ $t('audit.page_of', { page, pages }) }}</span>
      <button type="button" class="btn-secondary btn-sm" :disabled="page >= pages" @click="load(page + 1)">
        {{ $t('audit.older') }} <AppIcon name="arrowRight" />
      </button>
    </div>
    </template>

    <BaseModal :isOpen="!!shown" :title="shown?.subject || ''" @close="shown = null">
      <template v-if="shown">
        <p class="hint">{{ $t('mail.recipient') }}: {{ shown.to_address || $t('mail.no_address') }} · {{ formatDate(shown.created_at) }}</p>
        <pre class="mail-body">{{ shown.body }}</pre>
      </template>
      <div class="modal-actions">
        <a v-if="shown" class="btn-secondary no-underline" :href="emlUrl(shown)"><AppIcon name="download" /> {{ $t('mail.download_eml') }}</a>
        <button type="button" class="btn-primary" @click="shown = null">{{ $t('actions.close') }}</button>
      </div>
    </BaseModal>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import api, { apiErrorMessage, reportApiError } from '@/services/api'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import { useAuth } from '@/composables/useAuth'
import { useFormatters } from '@/composables/useFormatters'
import { latestOnly } from '@/utils/latest'
import { MAIL_STATUSES, mailStatusText } from '@/utils/system/mail'

const { t } = useI18n()
const auth = useAuth()
const { formatDate } = useFormatters()
const canEdit = computed(() => auth.can('settings', 'edit'))
const canSee = computed(() => auth.can('settings', 'view'))
const canLog = computed(() => auth.can('audit', 'view'))

const status = ref(null)
const templates = ref([])
const entries = ref([])
const count = ref(0)
const page = ref(1)
const pageSize = 50
const loading = ref(true)
const filters = reactive({ status: '', template: '' })
const shown = ref(null)
const testTo = ref(auth.user.value?.email || '')
const testing = ref(false)
const testError = ref('')
const testResult = ref('')

const pages = computed(() => Math.max(1, Math.ceil(count.value / pageSize)))
const modeClass = computed(
  () => ({ off: 'badge-neutral', file: 'badge-accent', console: 'badge-warning', smtp: 'badge-success' })[status.value?.mode] || 'badge-neutral'
)
const statusClass = (s) => ({
  saved: 'badge-accent', sent: 'badge-success', printed: 'badge-accent', disabled: 'badge-neutral',
  no_address: 'badge-warning', failed: 'badge-danger'
}[s] || 'badge-neutral')
const emlUrl = (entry) => `${String(api.defaults.baseURL || '/api/').replace(/\/?$/, '/')}mail-log/${entry.id}/eml/`

const loadStatus = async () => {
  try {
    const response = await api.get('mail/status/')
    status.value = response.data
    templates.value = response.data.templates || []
  } catch (error) { reportApiError(error) }
}

const ask = latestOnly()
const load = async (target = 1) => {
  const isLatest = ask()
  loading.value = true
  try {
    const params = { page: target, page_size: pageSize }
    if (filters.status) params.status = filters.status
    if (filters.template) params.template = filters.template
    const response = await api.get('mail-log/', { params })
    if (!isLatest()) return
    entries.value = response.data.results
    count.value = response.data.count
    if (!canSee.value) templates.value = [...new Set([...templates.value, ...entries.value.map(entry => entry.template)])].sort()
    page.value = target
  } catch (error) {
    if (error.response?.status === 404 && target > 1) return load(1)
    reportApiError(error)
  } finally {
    if (isLatest()) loading.value = false
  }
}

const sendTest = async () => {
  testError.value = ''
  testResult.value = ''
  testing.value = true
  try {
    const response = await api.post('mail/test/', { to: testTo.value.trim() }, { hideToast: true })
    testResult.value = mailStatusText(response.data.mail, t)
    load(1)
  } catch (error) {
    const data = error.response?.data || {}
    testError.value = data.to ? [].concat(data.to).join(' ') : apiErrorMessage(error, t('errors.save_failed'))
  } finally {
    testing.value = false
  }
}

onMounted(() => {
  if (canSee.value) loadStatus()
  if (canLog.value) load(1)
})
</script>

<style scoped>
.mail-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: var(--space-5); margin-bottom: var(--space-5); }
.block { padding: var(--space-5); }
.block-title { font-size: var(--fs-lg); margin: 0 0 var(--space-3); }
.section-title { font-size: var(--fs-lg); margin: 0 0 var(--space-3); }
.facts { display: grid; grid-template-columns: max-content 1fr; gap: 8px var(--space-4); margin: 0; }
.facts dt { color: var(--text-2); font-size: var(--fs-sm); }
.facts dd { margin: 0; word-break: break-word; }
.hint { font-size: var(--fs-xs); color: var(--text-muted); margin: var(--space-3) 0 0; }
.result { font-size: var(--fs-sm); color: var(--text-2); }
.error-text { color: var(--danger-text); }
.filters { display: flex; gap: var(--space-3); margin-bottom: var(--space-3); flex-wrap: wrap; }
.filters .form-control { max-width: 240px; }
.nowrap { white-space: nowrap; }
.row-actions { display: flex; gap: 2px; justify-content: flex-end; }
.pager { display: flex; justify-content: center; align-items: center; gap: var(--space-4); margin-top: var(--space-4); font-size: var(--fs-sm); }
.mail-body { white-space: pre-wrap; font-family: inherit; background: var(--surface-2); padding: var(--space-3); border-radius: var(--radius);
  font-size: var(--fs-sm); max-height: 50vh; overflow: auto; }
</style>
