<template>
  <form v-if="form" class="card retention" aria-labelledby="settings-retention" data-testid="retention" novalidate @submit.prevent="save">
    <h2 id="settings-retention" class="block-title">{{ $t('settings.retention_title') }}</h2>
    <p class="hint">{{ $t('settings.retention_hint') }}</p>
    <div class="fields">
      <div v-for="field in FIELDS" :key="field" class="form-group">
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
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import SaveBar from '@/components/ui/SaveBar.vue'
import api, { apiErrorMessage } from '@/services/api'
import { useFormatters } from '@/composables/useFormatters'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useSystemSettings } from '@/composables/useSystemSettings'
import { useToast } from '@/composables/useToast'
import { RETENTION_MAX, RETENTION_MIN } from '@/utils/systemSettings'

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
  const r = retention.value
  if (!r) return ''
  if (!r.audit_retention_days && !r.mail_retention_days) return t('settings.preview_off')
  return t('settings.preview', {
    audit: r.audit_entries, audit_total: r.audit_total, mail: r.mail_entries, mail_total: r.mail_total, eml: r.eml_files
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
.narrow { max-width: 160px; }
.preview { margin-top: var(--space-3); padding: var(--space-3) var(--space-4); border-radius: var(--radius); background: var(--surface-2); }
</style>
