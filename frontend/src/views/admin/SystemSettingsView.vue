<template>
  <div class="system-settings">
    <h1 class="page-title">{{ $t('nav.settings') }}</h1>
    <p class="page-lead">{{ $t('settings.page_hint') }}</p>

    <p v-if="loading" class="loading-state">{{ $t('common.loading') }}</p>

    <form v-else-if="form" class="settings-grid" novalidate @submit.prevent="save">
      <section class="card block" aria-labelledby="settings-login">
        <h2 id="settings-login" class="block-title">{{ $t('settings.login_title') }}</h2>
        <div v-for="field in LOGIN_FIELDS" :key="field" class="form-group">
          <label :for="`settings-${field}`">{{ $t(`settings.${field}`) }}</label>
          <input
            :id="`settings-${field}`" v-model.number="form[field]" type="number" class="form-control narrow"
            :min="RANGES[field][0]" :max="RANGES[field][1]" step="1" :disabled="!canEdit"
            :aria-invalid="errors[field] ? 'true' : null" :aria-describedby="`settings-${field}-hint`"
          />
          <small :id="`settings-${field}-hint`" class="hint-text">{{ $t(`settings.${field}_hint`, { min: RANGES[field][0], max: RANGES[field][1] }) }}</small>
          <BaseInputError :message="errors[field]" />
        </div>
      </section>

      <section class="card block" aria-labelledby="settings-security" data-testid="settings-security" data-tour="settings-security">
        <h2 id="settings-security" class="block-title">{{ $t('settings.security_title') }}</h2>
        <p class="hint-text security-intro">{{ $t('settings.security_hint') }}</p>
        <div v-for="field in RULE_NUMBERS" :key="field" class="form-group">
          <label :for="`settings-${field}`">{{ $t(`settings.${field}`) }}</label>
          <input
            :id="`settings-${field}`" v-model.number="form[field]" type="number" class="form-control narrow"
            :min="RANGES[field][0]" :max="RANGES[field][1]" step="1" :disabled="!canEdit"
            :aria-invalid="errors[field] ? 'true' : null" :aria-describedby="`settings-${field}-hint`"
          />
          <small :id="`settings-${field}-hint`" class="hint-text">{{ $t(`settings.${field}_hint`, { min: RANGES[field][0], max: RANGES[field][1] }) }}</small>
          <BaseInputError :message="errors[field]" />
        </div>
        <label v-for="field in RULE_SWITCHES" :key="field" class="checkbox-option" :for="`settings-${field}`">
          <input :id="`settings-${field}`" v-model="form[field]" type="checkbox" :disabled="!canEdit" />
          <span>{{ $t(`settings.${field}`) }}</span>
        </label>
        <p class="security-example" data-testid="security-example">
          {{ $t('settings.security_example') }} <code>{{ examplePassword }}</code>
        </p>
      </section>

      <section v-if="access" class="card block" aria-labelledby="settings-access" data-testid="settings-access">
        <h2 id="settings-access" class="block-title">{{ $t('settings.access_title') }}</h2>
        <p class="hint-text">{{ $t('settings.access_hint') }}</p>
        <div class="form-group">
          <label for="settings-lab-networks">{{ $t('settings.lab_networks') }}</label>
          <input
            id="settings-lab-networks" v-model="networksText" class="form-control" :disabled="!canEdit" spellcheck="false"
            :placeholder="access.suggested[0] || '192.168.1.0/24'" :aria-invalid="errors.lab_networks ? 'true' : null"
            aria-describedby="settings-lab-networks-hint"
          />
          <small id="settings-lab-networks-hint" class="hint-text">{{ $t('settings.lab_networks_hint') }}
            <button v-if="canEdit && access.suggested.length && !networksText.trim()" type="button" class="btn-link" @click="networksText = access.suggested.join(', ')">{{ $t('settings.lab_networks_use', { networks: access.suggested.join(', ') }) }}</button>
          </small>
          <BaseInputError :message="errors.lab_networks" />
        </div>
        <label class="checkbox-option" for="settings-entrance">
          <input id="settings-entrance" v-model="form.participant_entrance" type="checkbox" :disabled="!canEdit" />
          <span>
            {{ $t('settings.participant_entrance') }}
            <small class="hint-text">{{ $t('settings.participant_entrance_hint', { port: access.port }) }}</small>
            <small v-if="form.participant_entrance && !access.open" class="hint-text warning-text" data-testid="entrance-restart">{{ $t(access.lan ? 'settings.participant_entrance_restart' : 'settings.participant_entrance_lan') }}</small>
          </span>
        </label>
        <div class="form-group invitation-address">
          <label for="settings-invitation-address">{{ $t('settings.invitation_address') }}</label>
          <input
            id="settings-invitation-address" v-model.trim="form.invitation_address" class="form-control" :disabled="!canEdit" spellcheck="false"
            :placeholder="access.address_used || 'http://192.168.1.10:8002'" :aria-invalid="errors.invitation_address ? 'true' : null"
            aria-describedby="settings-invitation-address-hint"
          />
          <small id="settings-invitation-address-hint" class="hint-text">{{ access.address_used ? $t('settings.invitation_address_used', { address: access.address_used }) : $t('settings.invitation_address_none') }}</small>
          <BaseInputError :message="errors.invitation_address" />
        </div>
      </section>

      <section class="card block" aria-labelledby="settings-display" data-testid="settings-display">
        <h2 id="settings-display" class="block-title">{{ $t('settings.display_title') }}</h2>
        <p class="hint-text">{{ $t('settings.display_hint') }}</p>
        <div v-for="(values, key) in PREFERENCE_CHOICES" :key="key" class="form-group">
          <label :for="`settings-display-${key}`">{{ $t(`prefs.${key}`) }}</label>
          <select
            :id="`settings-display-${key}`" class="form-control narrow" :value="labValue(key)" :disabled="!canEdit"
            :data-testid="`display-${key}`" @change="setLabValue(key, $event.target.value)"
          >
            <option v-for="value in values" :key="value" :value="value">{{ $t(`prefs.${PREFERENCE_VALUE_LABELS[key]}.${value}`) }}</option>
          </select>
        </div>
        <BaseInputError :message="errors.display_defaults" />
      </section>

      <section id="bereiche" class="card block" aria-labelledby="settings-modules" data-testid="settings-modules-link">
        <h2 id="settings-modules" class="block-title">{{ $t('modules.title') }}</h2>
        <p class="hint-text">{{ $t('modules.settings_text', { n: hiddenCount }) }}</p>
        <router-link to="/admin/areas" class="btn-secondary"><AppIcon name="sliders" /> {{ $t('modules.open') }}</router-link>
      </section>

      <section class="card block" aria-labelledby="settings-data">
        <h2 id="settings-data" class="block-title">{{ $t('settings.data_title') }}</h2>
        <label class="checkbox-option" for="settings-categories">
          <input id="settings-categories" v-model="form.categories_required" type="checkbox" :disabled="!canEdit" />
          <span>
            {{ $t('settings.categories_required') }}
            <small class="hint-text">{{ $t('settings.categories_required_hint') }}</small>
          </span>
        </label>
        <label class="checkbox-option" for="settings-bands">
          <input id="settings-bands" v-model="form.bands_from_masterdata" type="checkbox" :disabled="!canEdit" data-testid="settings-bands" />
          <span>
            {{ $t('settings.bands_from_masterdata') }}
            <small class="hint-text"><IconText :text="$t('settings.bands_from_masterdata_hint')" />
              <router-link to="/masterdata/frequency-bands">{{ $t('nav.frequency_bands') }}</router-link>
            </small>
          </span>
        </label>
      </section>

      <section class="card block wide" aria-labelledby="settings-backup" data-tour="settings-backup">
        <h2 id="settings-backup" class="block-title">{{ $t('settings.backup_title') }}</h2>
        <p class="hint">{{ $t('settings.backup_hint') }}</p>
        <label class="checkbox-option" for="settings-auto-backup">
          <input id="settings-auto-backup" v-model="form.auto_backup" type="checkbox" :disabled="!canEdit" />
          <span>{{ $t('settings.auto_backup') }}</span>
        </label>
        <div v-if="form.auto_backup" class="retention-fields">
          <div v-for="field in BACKUP_FIELDS" :key="field" class="form-group">
            <label :for="`settings-${field}`">{{ $t(`settings.${field}`) }}</label>
            <input
              :id="`settings-${field}`" v-model.number="form[field]" type="number" class="form-control narrow"
              :min="RANGES[field][0]" :max="RANGES[field][1]" step="1" :disabled="!canEdit"
              :aria-invalid="errors[field] ? 'true' : null"
            />
            <BaseInputError :message="errors[field]" />
          </div>
          <label class="checkbox-option" for="settings-backup-media">
            <input id="settings-backup-media" v-model="form.auto_backup_media" type="checkbox" :disabled="!canEdit" />
            <span>
              {{ $t('settings.auto_backup_media') }}
              <small class="hint-text">{{ $t('settings.auto_backup_media_hint') }}</small>
            </span>
          </label>
        </div>
        <div v-if="backups" class="retention-preview" role="status">
          <p class="m-0">
            <template v-if="backups.last">{{ $t('settings.backup_last', { date: formatDate(backups.last.created_at), size: formatBytes(backups.last.size) }) }}</template>
            <template v-else>{{ $t('settings.backup_none') }}</template>
          </p>
          <p class="hint">
            {{ $t('settings.backup_count', { n: backups.count, auto: backups.auto_count }) }}
            · <code>{{ backups.folder }}</code>
          </p>
          <p class="hint">
            {{ $t('settings.backup_space', { total: formatBytes(backups.total_size), free: backups.free_space == null ? '?' : formatBytes(backups.free_space) }) }}
          </p>
          <p v-if="spaceLow" class="hint space-warning" role="alert">{{ $t('settings.backup_space_low') }}</p>
          <p class="hint m-0"><IconText :text="$t('settings.backup_restore_hint')" /> <router-link to="/admin/backups">{{ $t('nav.backups') }}</router-link></p>
        </div>
      </section>

      <section v-if="installation" class="card block wide" aria-labelledby="settings-installation" data-testid="installation">
        <h2 id="settings-installation" class="block-title">{{ $t('settings.installation_title') }}</h2>
        <p class="hint">{{ $t('settings.installation_hint') }}</p>
        <dl class="installation">
          <dt>{{ $t('settings.installation_version') }}</dt>
          <dd><strong data-testid="installation-version">{{ installation.version || '?' }}</strong></dd>
          <dt>{{ $t('settings.installation_kind') }}</dt>
          <dd>{{ $t(installation.installed ? 'settings.installation_kind_installed' : 'settings.installation_kind_project') }}</dd>
          <dt>{{ $t('settings.installation_program') }}</dt>
          <dd><code>{{ installation.program_folder }}</code></dd>
          <dt>{{ $t('settings.installation_data') }}</dt>
          <dd v-if="installation.data_folder"><code>{{ installation.data_folder }}</code></dd>
          <dd v-else>{{ $t('settings.installation_data_project', { database: installation.database }) }}</dd>
        </dl>
        <p class="hint m-0"><IconText :text="$t(installation.installed ? 'settings.installation_update_hint' : 'settings.installation_help_project')" /></p>
      </section>

      <SupportCard />

      <section class="card block wide" aria-labelledby="settings-retention">
        <h2 id="settings-retention" class="block-title">{{ $t('settings.retention_title') }}</h2>
        <p class="hint">{{ $t('settings.retention_hint') }}</p>
        <div class="retention-fields">
          <div v-for="field in RETENTION_FIELDS" :key="field" class="form-group">
            <label :for="`settings-${field}`">{{ $t(`settings.${field}`) }}</label>
            <input
              :id="`settings-${field}`" v-model.number="form[field]" type="number" class="form-control narrow"
              min="0" :max="RETENTION_MAX" step="1" :disabled="!canEdit"
              :aria-invalid="errors[field] ? 'true' : null" :aria-describedby="`settings-${field}-hint`"
            />
            <small :id="`settings-${field}-hint`" class="hint-text">{{ retentionText(form[field]) }}</small>
            <BaseInputError :message="errors[field]" />
          </div>
        </div>

        <div v-if="retention" class="retention-preview" role="status">
          <p class="m-0">{{ previewText }}</p>
          <p class="hint">
            {{ retention.last_cleanup_at ? $t('settings.last_cleanup', { date: formatDate(retention.last_cleanup_at) }) : $t('settings.never_cleaned') }}
            · {{ $t('settings.cleanup_auto') }}
          </p>
          <div class="retention-actions">
            <button type="button" class="btn-secondary btn-sm" :disabled="exporting" @click="exportAuditLog">
              <AppIcon name="download" /> {{ $t('settings.export_audit') }}
            </button>
            <button type="button" class="btn-danger btn-sm" :disabled="!canEdit || cleaning || !cleanupCount || dirtyRetention" @click="askCleanup">
              <AppIcon name="eraser" /> {{ $t('settings.cleanup_now') }}
            </button>
          </div>
          <p v-if="dirtyRetention" class="hint warning-text">{{ $t('settings.save_first') }}</p>
        </div>
      </section>

      <div class="form-footer">
        <span v-if="meta.changed_at" class="hint m-0">
          {{ $t('settings.changed', { date: formatDate(meta.changed_at), name: meta.changed_by_name || '–' }) }}
        </span>
        <button type="submit" class="btn-primary" :disabled="!canEdit || saving">{{ $t('actions.save') }}</button>
      </div>
    </form>
  </div>
</template>

<script setup>
import IconText from '@/components/ui/IconText.vue'
import { computed, onMounted, reactive, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import api, { apiErrorMessage, reportApiError } from '@/services/api'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import SupportCard from '@/components/domain/admin/SupportCard.vue'
import { useAuth } from '@/composables/useAuth'
import { useFormatters } from '@/composables/useFormatters'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useToast } from '@/composables/useToast'
import { RANGES, RETENTION_MAX, RETENTION_MIN, backupSpaceLow, downloadBlob, formatBytes, validateSettings } from '@/utils/systemSettings'
import { DEFAULT_PREFERENCES, PREFERENCE_CHOICES, PREFERENCE_VALUE_LABELS, standardWith } from '@/utils/preferences'
import { cleanHidden } from '@/utils/modules'

const LOGIN_FIELDS = ['idle_logout_minutes', 'max_failed_logins', 'lock_minutes']
const RETENTION_FIELDS = ['audit_retention_days', 'mail_retention_days']
const BACKUP_FIELDS = ['auto_backup_days', 'auto_backup_keep']
const RULE_NUMBERS = ['password_min_length', 'username_min_length']
const RULE_SWITCHES = ['password_require_digit', 'password_require_mixed_case', 'password_require_special']
const EDITABLE = ['categories_required', ...LOGIN_FIELDS, ...RETENTION_FIELDS, 'auto_backup', 'auto_backup_media', ...BACKUP_FIELDS,
  ...RULE_NUMBERS, ...RULE_SWITCHES, 'display_defaults', 'bands_from_masterdata', 'hidden_modules', 'lab_networks', 'participant_entrance', 'invitation_address']

const { t } = useI18n()
const auth = useAuth()
const { formatDate } = useFormatters()
const { requireConfirmation } = useGlobalModal()
const { showToast } = useToast()

const canEdit = computed(() => auth.can('settings', 'edit'))
const loading = ref(true)
const saving = ref(false)
const cleaning = ref(false)
const exporting = ref(false)
const form = ref(null)
const saved = ref({})
const meta = ref({})
const retention = ref(null)
const backups = ref(null)
const installation = ref(null)
const access = ref(null)
const networksText = ref('')
const errors = reactive({})

const apply = (data) => {
  form.value = Object.fromEntries(EDITABLE.map(key => [key, data[key]]))
  form.value.hidden_modules = cleanHidden(data.hidden_modules)
  saved.value = { ...form.value }
  meta.value = { changed_at: data.changed_at, changed_by_name: data.changed_by_name }
  retention.value = data.retention || null
  backups.value = data.backups || null
  installation.value = data.installation || null
  access.value = data.access || null
  networksText.value = (data.lab_networks || []).join(', ')
}

const hiddenCount = computed(() => (form.value.hidden_modules || []).length)

const labValue = (key) => (form.value?.display_defaults || {})[key] || DEFAULT_PREFERENCES[key]
const setLabValue = (key, value) => { form.value.display_defaults = standardWith(form.value.display_defaults, key, value) }

const examplePassword = computed(() => {
  const f = form.value || {}
  let text = 'laborEEG'
  if (f.password_require_mixed_case) text = 'LaborEEG'
  if (f.password_require_digit) text += '24'
  if (f.password_require_special) text += '!'
  while (text.length < (Number(f.password_min_length) || 8)) text += 'x'
  return text
})

const spaceLow = computed(() => backupSpaceLow(backups.value))

const retentionText = (days) => (Number(days) > 0
  ? t('settings.keep_days', { days })
  : t('settings.keep_forever', { min: RETENTION_MIN, max: RETENTION_MAX }))

const dirtyRetention = computed(() => RETENTION_FIELDS.some(key => form.value?.[key] !== saved.value[key]))
const cleanupCount = computed(() => (retention.value ? retention.value.audit_entries + retention.value.mail_entries : 0))
const previewText = computed(() => {
  const r = retention.value
  if (!r) return ''
  if (!r.audit_retention_days && !r.mail_retention_days) return t('settings.preview_off')
  return t('settings.preview', {
    audit: r.audit_entries, audit_total: r.audit_total, mail: r.mail_entries, mail_total: r.mail_total, eml: r.eml_files
  })
})

const load = async () => {
  loading.value = true
  try {
    apply((await api.get('admin/settings/')).data)
  } catch (error) {
    reportApiError(error)
  } finally {
    loading.value = false
  }
}

const save = async () => {
  Object.keys(errors).forEach(key => delete errors[key])
  form.value.lab_networks = networksText.value.split(/[\s,;]+/).filter(Boolean)
  const problems = validateSettings(form.value, t)
  if (Object.keys(problems).length) {
    Object.assign(errors, problems)
    return
  }
  saving.value = true
  try {
    apply((await api.put('admin/settings/', form.value, { hideToast: true })).data)
    showToast(t('toast.updated'), 'success')
    await auth.refresh()
  } catch (error) {
    const data = error.response?.data
    if (error.response?.status === 400 && data && typeof data === 'object') {
      for (const [key, value] of Object.entries(data)) {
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

const exportAuditLog = async () => {
  exporting.value = true
  try {
    const res = await api.get('audit-log/export/', { responseType: 'blob', timeout: 120000 })
    downloadBlob(res.data, `audit_log_${new Date().toISOString().slice(0, 10)}.csv`)
  } catch (error) {
    reportApiError(error)
  } finally {
    exporting.value = false
  }
}

const askCleanup = () => {
  requireConfirmation(async () => {
    cleaning.value = true
    try {
      const res = await api.post('admin/retention/', null, { hideToast: true })
      retention.value = res.data.retention
      const r = res.data.result
      showToast(t('settings.cleaned', { audit: r.audit_entries, mail: r.mail_entries, eml: r.eml_files }), 'success')
      if (r.eml_errors) showToast(t('settings.eml_errors', { n: r.eml_errors }), 'warning')
    } catch (error) {
      showToast(apiErrorMessage(error, t('errors.save_failed')), 'error')
    } finally {
      cleaning.value = false
    }
  }, {
    title: t('settings.cleanup_confirm_title'),
    message: previewText.value,
    hint: t('settings.cleanup_confirm_hint'),
    confirmLabel: t('settings.cleanup_now')
  })
}

onMounted(load)
</script>

<style scoped>
.module-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: var(--space-2); margin: var(--space-3) 0; }
.module-option {
  display: flex; align-items: flex-start; gap: var(--space-2); padding: var(--space-2) var(--space-3); cursor: pointer;
  border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface);
}
.module-option input { margin-top: 3px; }
.module-option.is-off { background: var(--surface-2); color: var(--text-muted); }
.module-icon { display: inline-flex; margin-top: 1px; color: var(--accent-text); }
.module-option.is-off .module-icon { color: var(--text-muted); }
.module-text { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.module-text small { color: var(--text-muted); font-size: var(--fs-xs); line-height: 1.4; }
.settings-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: var(--space-5); }
.block { padding: var(--space-5); margin: 0; }
.security-intro { margin: 0 0 var(--space-3); }
.security-example { margin: var(--space-3) 0 0; font-size: var(--fs-sm); color: var(--text-muted); }
.block.wide { grid-column: 1 / -1; }
.block-title { font-size: var(--fs-lg); margin: 0 0 var(--space-3); }
.narrow { max-width: 160px; }
.retention-fields { display: flex; flex-wrap: wrap; gap: var(--space-5); }
.retention-fields .form-group { min-width: 260px; }
.retention-preview { margin-top: var(--space-3); padding: var(--space-3) var(--space-4); border-radius: var(--radius); background: var(--surface-2); }
.retention-actions { display: flex; flex-wrap: wrap; gap: var(--space-2); }
.space-warning { color: var(--warning-text); background: var(--warning-subtle); border: 1px solid var(--warning-border); border-radius: var(--radius); padding: var(--space-2) var(--space-3); }
.form-footer { grid-column: 1 / -1; display: flex; align-items: center; justify-content: flex-end; gap: var(--space-4); flex-wrap: wrap; }
.checkbox-option input { margin-top: 4px; }
.invitation-address { margin-top: var(--space-4); }
.installation { display: grid; grid-template-columns: max-content 1fr; gap: var(--space-1) var(--space-4); margin: var(--space-3) 0; }
.installation dt { color: var(--text-muted); }
.installation dd { margin: 0; overflow-wrap: anywhere; }
</style>
