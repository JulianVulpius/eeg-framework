<template>
  <div class="backup-page">
    <div class="page-header">
      <h1>{{ $t('backups.title') }}</h1>
    </div>
    <p class="page-lead">{{ $t('backups.intro') }}</p>
    <p v-if="overview?.shared" class="note note-info" data-testid="backup-shared">{{ $t('backups.server_hint') }}</p>

    <p v-if="loading" class="loading-state">{{ $t('common.loading') }}</p>
    <p v-else-if="loadFailed" class="note note-danger" role="alert">{{ $t('backups.load_failed') }}</p>

    <template v-if="overview">
      <p v-if="lastState === 'ok'" class="note note-success" role="status" data-testid="restore-done">
        {{ $t('backups.restored',
          { name: overview.last_restore.name, date: formatDate(overview.last_restore.restored_at), by: overview.last_restore.requested_by || '?' }) }}
        <template v-if="overview.last_restore.previous_database">
          {{ $t('backups.previous_kept', { file: overview.last_restore.previous_database }) }}
        </template>
      </p>
      <p v-else-if="lastState === 'failed'" class="note note-danger" role="alert" data-testid="restore-failed">
        {{ restoreProblem(overview.last_restore, t, te) }}
      </p>

      <section v-if="overview.pending" class="card pending-card" role="status" data-testid="restore-pending">
        <h2 class="block-title">{{ $t('backups.pending_title') }}</h2>
        <p>
          {{ $t('backups.pending_text',
            { name: overview.pending.name, by: overview.pending.requested_by || '?', date: formatDate(overview.pending.requested_at) }) }}
        </p>
        <p class="hint">{{ $t('backups.pending_how') }}</p>
        <button v-if="mayDelete" type="button" class="btn-secondary" :disabled="!!busy" @click="cancelRestore">
          {{ $t('backups.cancel_restore') }}
        </button>
      </section>

      <section v-if="mayEdit" class="card" aria-labelledby="backup-now-title">
        <h2 id="backup-now-title" class="block-title">{{ $t('backups.now_title') }}</h2>
        <label class="checkbox-line">
          <input v-model="withMedia" type="checkbox" data-testid="backup-media" />
          {{ $t('backups.with_media', { size: formatBytes(overview.media_size) }) }}
        </label>
        <div class="row-actions">
          <button type="button" class="btn-primary" :disabled="!!busy" data-testid="backup-now" @click="createBackup">
            {{ busy === 'create' ? $t('backups.creating') : $t('backups.create') }}
          </button>
          <span class="hint m-0">
            {{ $t('backups.space', { total: formatBytes(overview.total_size), free: overview.free_space == null ? '?'
              : formatBytes(overview.free_space) }) }}
          </span>
        </div>
        <p v-if="low" class="note note-warning" role="alert">{{ $t('backups.space_low') }}</p>
        <p v-if="problem" class="note note-danger" role="alert" data-testid="backup-problem">{{ problem }}</p>
      </section>

      <section class="card" aria-labelledby="backup-list-title">
        <h2 id="backup-list-title" class="block-title">{{ $t('backups.list_title') }}</h2>
        <p class="hint m-0">{{ $t('backups.folder') }} <code>{{ overview.folder }}</code></p>
        <div v-if="overview.backups.length" class="table-scroll">
          <table class="data-table" data-testid="backup-list">
            <thead>
              <tr>
                <th>{{ $t('common.name') }}</th>
                <th>{{ $t('backups.created') }}</th>
                <th>{{ $t('backups.kind') }}</th>
                <th class="num">{{ $t('backups.size') }}</th>
                <th>{{ $t('actions.actions') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="backup in overview.backups" :key="backup.name">
                <td class="mono">{{ backup.name }}</td>
                <td>{{ formatDate(backup.created_at) }}</td>
                <td>
                  <span class="badge" :class="backup.kind === 'manual' ? 'badge-accent' : 'badge-neutral'">
                    {{ $t(`backups.kind_${backup.kind}`) }}
                  </span>
                  <small v-if="!backup.with_media" class="d-block text-muted">{{ $t('backups.database_only') }}</small>
                </td>
                <td class="num">{{ formatBytes(backup.size) }}</td>
                <td class="actions-cell">
                  <a v-if="mayEdit" :href="downloadUrl(backup.name)" class="btn-link" :download="backup.name">{{ $t('backups.download') }}</a>
                  <button v-if="mayDelete" type="button" class="btn-link" :disabled="!!busy || !!overview.pending" @click="openRestore(backup)">
                    {{ $t('backups.restore') }}
                  </button>
                  <button v-if="mayDelete && canDelete(backup, overview.pending)" type="button" class="btn-link link-danger" :disabled="!!busy"
                          @click="remove(backup)">
                    {{ $t('actions.delete') }}
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="empty-state">{{ $t('backups.none') }}</p>
      </section>
    </template>

    <BackupSettingsCard v-if="auth.can('settings', 'view')" />

    <BaseModal :isOpen="!!restoring" :title="$t('backups.restore_title')" @close="restoring = null">
      <form v-if="restoring" @submit.prevent="orderRestore">
        <p>{{ $t('backups.restore_text', { name: restoring.name, date: formatDate(restoring.created_at) }) }}</p>
        <ul class="restore-points">
          <li>{{ $t('backups.restore_point_start') }}</li>
          <li>{{ $t('backups.restore_point_kept') }}</li>
          <li>{{ $t('backups.restore_point_lost') }}</li>
          <li v-if="!restoring.with_media">{{ $t('backups.restore_point_files') }}</li>
        </ul>
        <div class="form-group">
          <label for="backup-confirm">{{ $t('backups.confirm_label') }}</label>
          <input id="backup-confirm" v-model="typed" class="form-control mono" autocomplete="off" spellcheck="false" :placeholder="restoring.name"
                 data-testid="backup-confirm" />
        </div>
        <p v-if="problem" class="note note-danger" role="alert">{{ problem }}</p>
      </form>
      <template #actions>
        <button type="button" class="btn-secondary" @click="restoring = null">{{ $t('actions.cancel') }}</button>
        <button type="button" class="btn-danger" :disabled="!confirmMatches(typed, restoring) || !!busy" data-testid="backup-order-restore"
                @click="orderRestore">
          {{ $t('backups.order_restore') }}
        </button>
      </template>
    </BaseModal>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import api from '@/services/api'
import BaseModal from '@/components/ui/BaseModal.vue'
import BackupSettingsCard from '@/components/domain/admin/BackupSettingsCard.vue'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useAuth } from '@/composables/useAuth'
import { useToast } from '@/composables/useToast'
import { formatBytes } from '@/utils/files/files'
import { canDelete, confirmMatches, downloadUrl, lastRestoreState, problemText, restoreProblem, spaceLow } from '@/utils/system/backups'
import { useFormatters } from '@/composables/useFormatters'

const { t, te } = useI18n()
const auth = useAuth()
const mayEdit = computed(() => auth.can('backups', 'edit'))
const mayDelete = computed(() => auth.can('backups', 'delete'))
const { requireConfirmation } = useGlobalModal()
const { showToast } = useToast()
const QUIET = { hideToast: true, silentErrors: true }

const overview = ref(null)
const loading = ref(true)
const loadFailed = ref(false)
const withMedia = ref(true)
const busy = ref('')
const problem = ref('')
const restoring = ref(null)
const typed = ref('')

const low = computed(() => spaceLow(overview.value))
const lastState = computed(() => lastRestoreState(overview.value))
const { formatDate } = useFormatters()

const load = async () => {
  if (!auth.can('backups', 'view')) {
    loading.value = false
    return
  }
  try {
    overview.value = (await api.get('admin/backups/', QUIET)).data
  } catch {
    loadFailed.value = true
  } finally {
    loading.value = false
  }
}

const run = async (kind, request, done) => {
  busy.value = kind
  problem.value = ''
  try {
    const response = await request()
    overview.value = response.data
    if (done) showToast(done(response.data), 'success')
    return true
  } catch (error) {
    problem.value = problemText(error?.response?.data, t, te) || t('errors.save_failed')
    return false
  } finally {
    busy.value = ''
  }
}

const createBackup = () => run('create', () => api.post('admin/backups/', { media: withMedia.value }, { ...QUIET, timeout: 0 }),
  (data) => t('backups.created_toast', { name: data.backup.name }))

const remove = (backup) => {
  requireConfirmation(() => run('delete', () => api.delete(`admin/backups/${encodeURIComponent(backup.name)}/`, QUIET),
    () => t('backups.deleted_toast', { name: backup.name })), { message: t('backups.delete_question', { name: backup.name }) })
}

const openRestore = (backup) => {
  problem.value = ''
  typed.value = ''
  restoring.value = backup
}
const orderRestore = async () => {
  if (!confirmMatches(typed.value, restoring.value)) return
  const name = restoring.value.name
  const ok = await run('restore', () => api.post(`admin/backups/${encodeURIComponent(name)}/restore/`, { confirm: name }, QUIET),
    () => t('backups.ordered_toast'))
  if (ok) restoring.value = null
}
const cancelRestore = () => run('cancel', () => api.delete('admin/backups/restore/', QUIET), () => t('backups.cancelled_toast'))

onMounted(load)
</script>

<style scoped>
.backup-page .card { margin-bottom: var(--space-4); }
.row-actions { display: flex; align-items: center; gap: var(--space-3); flex-wrap: wrap; margin-top: var(--space-3); }
.checkbox-line { display: flex; align-items: center; gap: var(--space-2); font-weight: normal; }
.pending-card { border-color: var(--warning); background: var(--warning-subtle); color: var(--warning-text); }
.table-scroll { overflow-x: auto; margin-top: var(--space-3); }
.mono { font-family: var(--font-mono, ui-monospace, monospace); font-size: var(--fs-sm); overflow-wrap: anywhere; }
.num { text-align: right; white-space: nowrap; }
.actions-cell { text-align: left; white-space: normal; }
.actions-cell > * { margin-right: var(--space-3); }
.link-danger { color: var(--danger-text); }
.restore-points { margin: var(--space-2) 0 var(--space-3); padding-left: 1.2em; }
</style>
