<template>
  <form v-if="form" class="card" aria-labelledby="settings-backup" data-tour="settings-backup" data-testid="backup-settings" novalidate
        @submit.prevent="save">
    <h2 id="settings-backup" class="block-title">{{ $t('settings.backup_title') }}</h2>
    <p class="hint">{{ $t('settings.backup_hint') }}</p>
    <label class="checkbox-option" for="settings-auto-backup">
      <input id="settings-auto-backup" v-model="form.auto_backup" type="checkbox" :disabled="!canEdit" />
      <span>{{ $t('settings.auto_backup') }}</span>
    </label>
    <div v-if="form.auto_backup" class="fields">
      <div v-for="field in NUMBERS" :key="field" class="form-group">
        <label :for="`settings-${field}`">{{ $t(`settings.${field}`) }}</label>
        <input
          :id="`settings-${field}`" v-model.number="form[field]" type="number" class="form-control narrow"
          :min="RANGES[field][0]" :max="RANGES[field][1]" step="1" :disabled="!canEdit" :aria-invalid="errors[field] ? 'true' : null"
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
    <p v-if="last" class="hint m-0">{{ last }}</p>
    <SaveBar :dirty="dirty" :saving="saving" @save="save" @reset="reset" />
  </form>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import SaveBar from '@/components/ui/SaveBar.vue'
import { useFormatters } from '@/composables/useFormatters'
import { useSystemSettings } from '@/composables/useSystemSettings'
import { formatBytes } from '@/utils/files'
import { RANGES } from '@/utils/systemSettings'

const NUMBERS = ['auto_backup_days', 'auto_backup_keep']

const { t } = useI18n()
const { formatDate } = useFormatters()
const { data, form, errors, canEdit, saving, dirty, save, reset } = useSystemSettings(['auto_backup', 'auto_backup_media', ...NUMBERS])

const last = computed(() => {
  const backups = data.value?.backups
  if (!backups) return ''
  return backups.last
    ? t('settings.backup_last', { date: formatDate(backups.last.created_at), size: formatBytes(backups.last.size) })
    : t('settings.backup_none')
})
</script>

<style scoped>
.fields { display: flex; flex-wrap: wrap; gap: var(--space-5); margin-top: var(--space-3); }
.fields .form-group { min-width: 200px; }
.narrow { max-width: 160px; }
.checkbox-option input { margin-top: 4px; }
</style>
