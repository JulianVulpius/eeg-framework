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
      <SettingNumber v-for="field in NUMBERS" :key="field" v-model="form[field]" :field="field" :range="RANGES[field]" :error="errors[field]"
                     :disabled="!canEdit" />
      <label class="checkbox-option" for="settings-backup-media">
        <input id="settings-backup-media" v-model="form.auto_backup_media" type="checkbox" :disabled="!canEdit" />
        <span>
          {{ $t('settings.auto_backup_media') }}
          <small class="hint-text">{{ $t('settings.auto_backup_media_hint') }}</small>
        </span>
      </label>
    </div>
    <SaveBar :dirty="dirty" :saving="saving" @save="save" @reset="reset" />
  </form>
</template>

<script setup>
import SettingNumber from '@/components/domain/admin/SettingNumber.vue'
import SaveBar from '@/components/ui/SaveBar.vue'
import { useSystemSettings } from '@/composables/useSystemSettings'
import { RANGES } from '@/utils/system/systemSettings'

const NUMBERS = ['auto_backup_days', 'auto_backup_keep']

const { form, errors, canEdit, saving, dirty, save, reset } = useSystemSettings(['auto_backup', 'auto_backup_media', ...NUMBERS])
</script>

<style scoped>
.fields { display: flex; flex-wrap: wrap; gap: var(--space-5); margin-top: var(--space-3); }
.fields .form-group { min-width: 200px; }
.checkbox-option input { margin-top: 4px; }
</style>
