<template>
  <div>
    <div class="incoming-head">
      <small class="text-muted">{{ $t('lsl.incoming.folder') }}: <code>{{ folder || '–' }}</code></small>
      <button type="button" class="btn btn-secondary btn-sm" :disabled="loading" @click="load"><AppIcon name="refresh" /> {{ $t('lsl.incoming.refresh') }}</button>
    </div>
    <div class="form-group session-pick">
      <label for="lsl-import-session">{{ $t('lsl.incoming.session') }}</label>
      <select id="lsl-import-session" v-model="sessionId" class="form-control">
        <option :value="null">{{ $t('common.select') }}</option>
        <option v-for="s in sessionOptions" :key="s.id" :value="s.id">{{ s.name }}</option>
      </select>
    </div>
    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th>{{ $t('lsl.incoming.file') }}</th>
            <th>{{ $t('lsl.incoming.streams') }}</th>
            <th class="col-15">{{ $t('lsl.incoming.size') }}</th>
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!files.length"><td colspan="4" class="empty-state">{{ loading ? $t('common.loading') : $t('lsl.incoming.empty') }}</td></tr>
          <tr v-for="f in files" :key="f.name">
            <td>{{ f.name }}<small class="d-block text-muted">{{ formatDate(f.modified) }}<template v-if="f.duration_s"> · {{ formatElapsed(f.duration_s) }}</template></small></td>
            <td>
              <span v-if="f.in_use" class="badge badge-warning">{{ $t('lsl.incoming.in_use') }}</span>
              <span v-else-if="f.error" class="error-text">{{ f.error }}</span>
              <template v-else>
                <span v-for="s in f.streams" :key="s.name + s.type" class="stream-chip">{{ s.type }}: {{ s.name }}</span>
                <small v-if="f.warnings && f.warnings.length" class="d-block warning-text"><AppIcon name="alert" /> {{ f.warnings[0] }}</small>
              </template>
            </td>
            <td>{{ formatBytes(f.size) }}</td>
            <td class="actions-cell">
              <button type="button" class="btn btn-primary btn-sm" :disabled="!sessionId || f.in_use || !!f.error || busy === f.name || !canImport" @click="importFile(f)">
                {{ $t('lsl.incoming.import') }}
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-if="message" class="note" :class="messageClass">{{ message }}</p>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import api, { apiErrorMessage, reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useFormatters } from '@/composables/useFormatters'
import { formatElapsed } from '@/utils/biosignal'
import { formatBytes, triggerCheckState } from '@/utils/lsl'

const { t } = useI18n()
const auth = useAuth()
const { formatDate } = useFormatters()

const files = ref([])
const folder = ref('')
const loading = ref(false)
const sessions = ref([])
const sessionId = ref(null)
const busy = ref('')
const message = ref('')
const messageClass = ref('')
const canImport = computed(() => auth.canSomewhere('sessions', 'edit'))

const sessionOptions = computed(() => sessions.value.map(s => ({
  id: s.id,
  name: [s.subject_identifier, s.event_name, s.page_group_name, formatDate(s.start_datetime)].filter(Boolean).join(' · ')
})))

const load = async () => {
  loading.value = true
  try {
    const res = await api.get('lsl/incoming/')
    files.value = res.data.files
    folder.value = res.data.folder
  } catch (error) {
    reportApiError(error)
  } finally {
    loading.value = false
  }
}

const importFile = async (file) => {
  busy.value = file.name
  message.value = ''
  try {
    const res = await api.post('lsl/import/', { session: sessionId.value, file: file.name }, { hideToast: true })
    const check = res.data.recording.metadata?.trigger_check
    const state = triggerCheckState(check)
    message.value = t('lsl.incoming.imported', { file: file.name }) + ' ' + (state === 'ok'
      ? t('lsl.sync.ok', { n: check.matched, ms: check.max_deviation_ms ?? 0 })
      : state === 'warn' ? t('lsl.sync.warn', { matched: check.matched, total: check.triggers_in_file_window }) : '')
    messageClass.value = state === 'warn' ? 'note-warning' : 'note-success'
    await load()
  } catch (error) {
    message.value = apiErrorMessage(error, t('lsl.card.import_failed'))
    messageClass.value = 'note-danger'
  } finally {
    busy.value = ''
  }
}

onMounted(async () => {
  load()
  try {
    sessions.value = (await api.get('sessions/')).data
  } catch (error) { reportApiError(error) }
})

defineExpose({ load })
</script>

<style scoped>
.incoming-head { display: flex; justify-content: space-between; align-items: center; gap: var(--space-3); margin-bottom: var(--space-3); flex-wrap: wrap; }
.session-pick { max-width: 520px; }
.stream-chip { display: inline-block; font-size: var(--fs-xs); background: var(--surface-2); border-radius: var(--radius); padding: 1px 6px; margin: 0 4px 2px 0; }
.note { font-size: var(--fs-sm); padding: 6px 10px; border-radius: var(--radius); margin: var(--space-3) 0 0; }
.error-text { color: var(--danger-text); font-size: var(--fs-sm); }
.text-muted { color: var(--text-muted); }
</style>
