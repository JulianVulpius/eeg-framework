<template>
  <form v-if="form" class="card retention" aria-labelledby="settings-retention" data-testid="retention" novalidate @submit.prevent="save">
    <h2 id="settings-retention" class="block-title">{{ $t('settings.retention_title') }}</h2>
    <p class="hint">{{ $t('settings.retention_hint') }}</p>
    <div class="fields">
      <SettingNumber v-for="field in FIELDS" :key="field" v-model="form[field]" :field="field" :range="[0, RETENTION_MAX]"
                     :hint="retentionText(form[field])" :error="errors[field]" :disabled="!canEdit" />
    </div>
    <div v-if="retention" class="preview" role="status">
      <p class="m-0">{{ previewText }}</p>
      <p class="hint">
        {{ retention.last_cleanup_at ? $t('settings.last_cleanup', { date: formatDate(retention.last_cleanup_at) }) : $t('settings.never_cleaned') }}
        · {{ $t('settings.cleanup_auto') }}
      </p>
      <button type="button" class="btn-danger btn-sm" :disabled="!canEdit || cleaning || !cleanupCount || dirty" @click="askCleanup">
        <AppIcon name="eraser" /> {{ $t('settings.cleanup_now') }}
      </button>
    </div>
    <SaveBar :dirty="dirty" :saving="saving" @save="save" @reset="reset" />
  </form>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import SettingNumber from '@/components/domain/admin/SettingNumber.vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import SaveBar from '@/components/ui/SaveBar.vue'
import api, { apiErrorMessage } from '@/services/api'
import { useFormatters } from '@/composables/useFormatters'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useSystemSettings } from '@/composables/useSystemSettings'
import { useToast } from '@/composables/useToast'
import { RETENTION_MAX, RETENTION_MIN } from '@/utils/system/systemSettings'

const FIELDS = ['audit_retention_days', 'mail_retention_days']
const emit = defineEmits(['cleaned'])

const { t } = useI18n()
const { formatDate } = useFormatters()
const { requireConfirmation } = useGlobalModal()
const { showToast } = useToast()
const { data, form, errors, canEdit, saving, dirty, save, reset, load } = useSystemSettings(FIELDS)

const cleaning = ref(false)
const retention = computed(() => data.value?.retention || null)
const cleanupCount = computed(() => (retention.value ? retention.value.audit_entries + retention.value.mail_entries : 0))
const retentionText = (days) => (Number(days) > 0
  ? t('settings.keep_days', { days })
  : t('settings.keep_forever', { min: RETENTION_MIN, max: RETENTION_MAX }))
const previewText = computed(() => {
  if (!retention.value) return ''
  const { audit_retention_days: auditDays, mail_retention_days: mailDays, ...counts } = retention.value
  if (!auditDays && !mailDays) return t('settings.preview_off')
  return t('settings.preview', {
    audit: counts.audit_entries, audit_total: counts.audit_total, mail: counts.mail_entries, mail_total: counts.mail_total, eml: counts.eml_files
  })
})

const askCleanup = () => {
  requireConfirmation(async () => {
    cleaning.value = true
    try {
      const { result } = (await api.post('admin/retention/', null, { hideToast: true })).data
      showToast(t('settings.cleaned', { audit: result.audit_entries, mail: result.mail_entries, eml: result.eml_files }), 'success')
      if (result.eml_errors) showToast(t('settings.eml_errors', { n: result.eml_errors }), 'warning')
      await load()
      emit('cleaned')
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
</script>

<style scoped>
.retention { margin-top: var(--space-5); }
.fields { display: flex; flex-wrap: wrap; gap: var(--space-5); }
.fields .form-group { min-width: 260px; }
.preview { margin-top: var(--space-3); padding: var(--space-3) var(--space-4); border-radius: var(--radius); background: var(--surface-2); }
</style>
