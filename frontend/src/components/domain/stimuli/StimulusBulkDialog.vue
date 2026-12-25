<template>
  <BaseModal :isOpen="true" :title="$t('stimulus_bulk.title')" customClass="large-modal" @close="$emit('close')">
    <form data-testid="stimulus-bulk" @submit.prevent="save">
      <p v-if="!rows.length" class="hint-text">{{ $t('stimulus_bulk.intro') }}</p>
      <div class="pick" :class="{ over }" @dragover.prevent="over = true" @dragleave="over = false" @drop.prevent="onDrop">
        <button type="button" class="btn-secondary" data-testid="bulk-pick" @click="input.click()">
          <AppIcon name="upload" /> {{ $t(rows.length ? 'stimulus_bulk.more_files' : 'stimulus_bulk.pick') }}
        </button>
        <span class="hint-text m-0">{{ $t('stimulus_bulk.drop') }}</span>
        <input ref="input" type="file" multiple accept="image/*,audio/*,video/*" class="sr-only" tabindex="-1" aria-hidden="true"
               data-testid="bulk-files" @change="onPick" />
      </div>
      <p v-if="skipped.length" class="note note-warning" role="status">{{ $t('stimulus_bulk.skipped', { names: skipped.join(', ') }) }}</p>

      <template v-if="rows.length">
        <fieldset class="common">
          <legend>{{ $t('stimulus_bulk.common') }}</legend>
          <div class="form-row form-columns">
            <div class="form-group flex-1">
              <label>{{ $t('master_data.category') }}</label>
              <BaseSearchSelect v-model="common.category" category="stimulus" :options="categories" :nullLabel="$t('master_data.none')"
                                :error="categoryError" />
            </div>
            <div v-if="hasPictures" class="form-group">
              <label for="bulk-duration">{{ $t('stimulus_bulk.duration') }}</label>
              <input id="bulk-duration" v-model="common.duration" type="number" min="0" step="0.1" class="form-control narrow"
                     data-testid="bulk-duration" />
            </div>
          </div>
        </fieldset>
        <div class="table-scroll">
          <table class="report-table">
            <thead>
              <tr>
                <th></th>
                <th>{{ $t('common.name') }} *</th>
                <th>{{ $t('views.stimulus.trigger_code') }}</th>
                <th>{{ $t('stimulus_bulk.seconds') }}</th>
                <th><span class="sr-only">{{ $t('actions.actions') }}</span></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(row, i) in rows" :key="row.key" data-testid="bulk-row">
                <td class="thumb"><img v-if="row.type === 'IMAGE'" :src="row.url" alt="" />
                <AppIcon v-else :name="row.type === 'AUDIO' ? 'music' : 'film'" /></td>
                <td>
                  <input v-model="row.name" type="text" maxlength="255" class="form-control" :aria-label="`${$t('common.name')}: ${row.file.name}`" />
                  <BaseInputError :message="row.error" />
                </td>
                <td>
                  <input v-model="row.trigger_code" type="text" class="form-control code"
                         :aria-label="`${$t('views.stimulus.trigger_code')}: ${row.name}`" />
                </td>
                <td>
                  <input v-model="row.duration" type="number" min="0" step="0.001" class="form-control narrow"
                         :placeholder="row.type === 'IMAGE' ? String(common.duration ?? '') : ''"
                         :aria-label="`${$t('stimulus_bulk.seconds')}: ${row.name}`" />
                </td>
                <td>
                  <button type="button" class="btn-icon" :title="$t('stimulus_bulk.remove')"
                          :aria-label="`${$t('stimulus_bulk.remove')}: ${row.name}`" @click="drop(i)">
                    <AppIcon name="x" />
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <fieldset class="common">
          <legend>{{ $t('stimulus_bulk.playlist') }}</legend>
          <div class="form-row form-columns">
            <div class="form-group flex-1">
              <select v-model="playlist.choice" class="form-control" :aria-label="$t('stimulus_bulk.playlist')" data-testid="bulk-playlist">
                <option value="">{{ $t('stimulus_bulk.playlist_none') }}</option>
                <option value="new">{{ $t('stimulus_bulk.playlist_new') }}</option>
                <option v-for="entry in playlists" :key="entry.id" :value="entry.id">
                  {{ $t('stimulus_bulk.playlist_append', { name: entry.name }) }}
                </option>
              </select>
            </div>
            <div v-if="playlist.choice === 'new'" class="form-group flex-1">
              <input v-model="playlist.name" type="text" maxlength="150" class="form-control" :placeholder="$t('stimulus_bulk.playlist_name')"
                     :aria-label="$t('stimulus_bulk.playlist_name')" data-testid="bulk-playlist-name" />
            </div>
          </div>
        </fieldset>
      </template>
      <p v-if="problem" class="note note-danger" role="alert">{{ problem }}</p>
      <div class="modal-actions">
        <button type="button" class="btn-secondary" :disabled="saving" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
        <button type="submit" class="btn-primary" :disabled="saving || !rows.length" data-testid="bulk-save">
          {{ saving ? $t('stimulus_bulk.saving', { n: done + 1, total }) : $t('stimulus_bulk.save', { n: rows.length }, rows.length) }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import api, { apiErrorMessage, reportApiError } from '@/services/api'
import { useToast } from '@/composables/useToast'
import { canOpenMedia, readMediaDuration } from '@/utils/media'

defineProps({ categories: { type: Array, required: true } })
const emit = defineEmits(['close', 'saved'])

const TYPES = { image: 'IMAGE', audio: 'AUDIO', video: 'VIDEO' }
const QUIET = { hideToast: true, silentErrors: true }

const { t } = useI18n()
const { showToast } = useToast()
const input = ref(null)
const rows = ref([])
const skipped = ref([])
const over = ref(false)
const common = reactive({ category: null, duration: 2 })
const playlists = ref([])
const playlist = reactive({ choice: '', name: '' })
const saving = ref(false)
const done = ref(0)
const total = ref(0)
const problem = ref('')
const categoryError = ref('')
const made = []
let next = 0

const hasPictures = computed(() => rows.value.some(row => row.type === 'IMAGE'))
const nameOf = (file) => file.name.replace(/\.[^.]+$/, '').replace(/[_]+/g, ' ').trim() || file.name

const add = async (files) => {
  skipped.value = []
  const list = [...files].sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }))
  for (const file of list) {
    const type = TYPES[file.type.split('/')[0]]
    if (!type) {
      skipped.value.push(file.name)
      continue
    }
    rows.value.push({
      key: next++,
      file,
      type,
      name: nameOf(file),
      trigger_code: '',
      duration: '',
      error: '',
      broken: false,
      url: type === 'IMAGE' ? URL.createObjectURL(file) : ''
    })
    const row = rows.value[rows.value.length - 1]
    canOpenMedia(file, type).then(works => {
      if (works) return
      row.broken = true
      row.error = t('views.stimulus.file_unreadable')
    })
    if (type === 'IMAGE') continue
    const seconds = await readMediaDuration(file, type)
    if (seconds !== null && row.duration === '') row.duration = seconds
  }
}
const onPick = (event) => {
  add(event.target.files)
  event.target.value = ''
}
const onDrop = (event) => {
  over.value = false
  add(event.dataTransfer.files)
}
const drop = (at) => {
  const [row] = rows.value.splice(at, 1)
  if (row.url) URL.revokeObjectURL(row.url)
}

const secondsOf = (row) => {
  if (row.duration !== '' && row.duration !== null) return row.duration
  return row.type === 'IMAGE' ? common.duration : ''
}

const check = () => {
  let ok = true
  for (const row of rows.value) {
    row.error = ''
    if (row.broken) row.error = t('views.stimulus.file_unreadable')
    else if (!row.name.trim()) row.error = t('errors.required_field')
    else if (row.type !== 'IMAGE' && secondsOf(row) === '') row.error = t('stimulus_bulk.needs_seconds')
    if (row.error) ok = false
  }
  return ok
}

const save = async () => {
  problem.value = ''
  categoryError.value = ''
  if (!check()) return
  if (playlist.choice === 'new' && !playlist.name.trim()) {
    problem.value = t('stimulus_bulk.needs_playlist_name')
    return
  }
  saving.value = true
  done.value = 0
  total.value = rows.value.length
  for (const row of [...rows.value]) {
    const form = new FormData()
    const seconds = secondsOf(row)
    const values = {
      name: row.name.trim(), type: row.type, category: common.category || '', description: '',
      trigger_code: row.trigger_code.trim(), duration: seconds ?? '', file: row.file
    }
    Object.entries(values).forEach(([key, value]) => form.append(key, value))
    try {
      const { data } = await api.post('stimuli/', form, { ...QUIET, headers: { 'Content-Type': 'multipart/form-data' }, timeout: 0 })
      made.push({ at: row.key, id: data.id })
      drop(rows.value.indexOf(row))
      done.value++
    } catch (error) {
      if (error.response?.data?.category) categoryError.value = t('errors.category_required')
      row.error = apiErrorMessage(error, t('errors.save_failed'))
    }
  }
  if (rows.value.length) {
    saving.value = false
    problem.value = t('stimulus_bulk.partly', { n: rows.value.length }, rows.value.length)
    return
  }
  const ids = made.sort((a, b) => a.at - b.at).map(entry => entry.id)
  try {
    if (playlist.choice === 'new') await api.post('playlists/', { name: playlist.name.trim(), category: null, description: '', stimuli: ids }, QUIET)
    else if (playlist.choice) {
      const chosen = (await api.get(`playlists/${playlist.choice}/`, QUIET)).data
      await api.patch(`playlists/${chosen.id}/`, { stimuli: [...chosen.stimuli, ...ids] }, QUIET)
    }
    showToast(t('stimulus_bulk.saved', { n: ids.length }, ids.length), 'success')
  } catch (error) {
    showToast(`${t('stimulus_bulk.playlist_failed')} ${apiErrorMessage(error, '')}`.trim(), 'warning')
  }
  saving.value = false
  emit('saved')
}

onMounted(async () => {
  try {
    playlists.value = (await api.get('playlists/')).data
  } catch (error) { reportApiError(error) }
})
onBeforeUnmount(() => {
  rows.value.forEach(row => { if (row.url) URL.revokeObjectURL(row.url) })
  if (made.length) emit('saved')
})
</script>

<style scoped>
.pick { display: flex; align-items: center; gap: var(--space-3); flex-wrap: wrap; padding: var(--space-4); margin-bottom: var(--space-4);
  border: 1px dashed var(--border-strong); border-radius: var(--radius); }
.pick.over { border-color: var(--accent); background: var(--accent-subtle); }
.common { border: none; padding: 0; margin: var(--space-4) 0; }
.common legend { font-weight: var(--fw-semibold); margin-bottom: var(--space-2); }
.narrow { width: 110px; }
.code { width: 90px; }
.thumb { width: 60px; color: var(--text-muted); }
.thumb img { width: 48px; height: 36px; object-fit: cover; border-radius: var(--radius-sm); background: var(--surface-3); }
</style>
