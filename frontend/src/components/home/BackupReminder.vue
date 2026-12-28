<template>
  <section v-if="shown" class="card backup-reminder" role="status" data-testid="backup-reminder">
    <svg class="reminder-icon" viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"
         stroke-linejoin="round" aria-hidden="true">
      <path d="M12 3v12" /><path d="m7 10 5 5 5-5" /><path d="M5 21h14" />
    </svg>
    <div class="reminder-text">
      <h2 class="reminder-title">{{ $t('backup_reminder.title') }}</h2>
      <p class="m-0">{{ info.state === 'none' ? $t('backup_reminder.none') : $t('backup_reminder.old', { days: info.days }) }}</p>
    </div>
    <div class="reminder-actions">
      <router-link to="/admin/backups" class="btn-primary btn-sm" data-testid="backup-reminder-open">{{ $t('backup_reminder.open') }}</router-link>
      <button type="button" class="btn-link" @click="later">{{ $t('backup_reminder.later') }}</button>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import api from '@/services/api'
import { backupState } from '@/utils/system/backupReminder'

const KEY = 'eeg-backup-reminder-later'
const info = ref({ state: 'ok', days: null })
const hidden = ref(false)
try { hidden.value = sessionStorage.getItem(KEY) === '1' } catch {}
const shown = computed(() => !hidden.value && info.value.state !== 'ok')

const later = () => {
  hidden.value = true
  try { sessionStorage.setItem(KEY, '1') } catch {}
}

onMounted(async () => {
  if (hidden.value) return
  try {
    const { data } = await api.get('admin/backups/', { hideToast: true })
    if (data.has_studies) info.value = backupState(data.backups, Date.now(), data.reminder_days || undefined)
  } catch {
    info.value = { state: 'ok', days: null }
  }
})
</script>

<style scoped>
.backup-reminder {
  display: flex; align-items: center; gap: var(--space-4); margin-bottom: var(--space-5);
  border-left: 4px solid var(--warning); background: var(--surface);
}
.reminder-icon { flex: 0 0 auto; color: var(--warning-text); }
.reminder-text { flex: 1 1 auto; min-width: 0; }
.reminder-title { font-size: var(--fs-md); margin: 0 0 var(--space-1); }
.reminder-actions { display: flex; align-items: center; gap: var(--space-3); flex-wrap: wrap; }
@media (max-width: 640px) { .backup-reminder { flex-wrap: wrap; } }
</style>
