<template>
  <div class="category-manager">
    <CrudHeader 
      :title="$t('nav.stimuli')" 
      @add="crud.openAddDialog(resetForm)" 
    >
      <button v-if="canEdit" type="button" class="btn-secondary" data-testid="stimulus-bulk-open" @click="bulk = true">
        <AppIcon name="layers" /> {{ $t('stimulus_bulk.open') }}
      </button>
      <button v-if="hasTimedMedia" type="button" class="btn-secondary" :disabled="isDetectingAll" @click="detectAllDurations"
              :title="$t('views.stimulus.detect_all_info')">
        <AppIcon name="refresh" /> {{ isDetectingAll ? $t('views.stimulus.detecting') : $t('views.stimulus.detect_all') }}
      </button>
      <MetadataHeaderActions :meta="meta" />
    </CrudHeader>

    <ListBar :list="list" />
    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <SortHeader class="col-25" :list="list" column="name" :title="$t('common.name')" />
            <SortHeader v-if="list.has('category')" class="col-15" :list="list" column="category" :title="$t('master_data.category')" />
            <SortHeader class="col-10" :list="list" column="type" :title="$t('views.stimulus.type')" />
            <SortHeader v-if="list.has('trigger_code')" class="col-10" :list="list" column="trigger_code"
                        :title="$t('views.stimulus.trigger_code')" />
            <SortHeader v-if="list.has('duration')" class="col-10" :list="list" column="duration" :title="$t('views.stimulus.duration')" />
            <SortHeader v-if="list.has('description')" class="col-15 col-extra" :list="list" column="description" :title="$t('common.description')" />
            <SortHeader v-if="showCreator" class="col-15" :list="list" column="creator" :title="$t('common.creator')" />
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in list.rows.value" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td>
              <span class="stimulus-name">
                <StimulusThumb :stimulus="item" />
                <span>
                  <RowName :name="item.name" @open="crud.openEditDialog(item.id, () => populateForm(item))" />
                  <a v-if="item.type !== 'CUSTOM' && item.file" :href="item.file" target="_blank"
                     class="file-link">{{ item.file.split('/').pop() }}</a>
                </span>
              </span>
            </td>
            <td v-if="list.has('category')"><span v-if="item.category" class="badge category-badge">{{ getCategoryName(item.category) }}</span>
            <span v-else class="text-faint">-</span></td>
            <td>{{ getTypeName(item.type) }}</td>
            <td v-if="list.has('trigger_code')"><span v-if="item.trigger_code" class="badge">{{ item.trigger_code }}</span>
            <span v-else class="text-faint">-</span></td>
            <td v-if="list.has('duration')" class="duration-cell">
              <span v-if="item.duration !== null && item.duration !== undefined && item.duration !== ''">{{ formatDuration(item.duration) }}</span>
              <span v-else class="text-faint" :title="$t('views.playlist.untimed')">-</span>
            </td>
            <td v-if="list.has('description')" class="col-extra">{{ item.description || '-' }}</td>
            <td v-if="showCreator">{{ item.creator || '-' }}</td>
            <td class="actions-cell">
              <TableActionButtons
                :table-supports-metadata="meta.tableSupportsMetadata.value"
                :has-metadata="!!meta.presence.value[item.id]"
                :missing-forms="meta.missing.value[item.id] || []"
                @view-metadata="meta.openView(item)"
                @edit-metadata="meta.openEdit(item)" @edit="crud.openEditDialog(item.id, () => populateForm(item))"
                @delete="confirmAndDelete(item.id)" />
            </td>
          </tr>
          <ListEnd :list="list" />
        </tbody>
      </table>
    </div>

    <BaseModal :isOpen="crud.isDialogOpen.value" :title="crud.dialogTitle.value" @close="crud.closeDialog">
      <form @submit.prevent="saveRecord">
        <div class="form-group">
          <label>{{ $t('common.name') }} *</label>
          <input type="text" v-model="formData.name" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.name }" />
          <BaseInputError :message="crud.fieldErrors.value.name" />
        </div>

        <div class="form-group">
          <label>{{ $t('views.stimulus.type') }} *</label>
          <select v-model="formData.type" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.type }">
            <option value="" disabled>{{ $t('actions.select') }}</option>
            <option v-for="opt in typeOptions" :key="opt.id" :value="opt.id">{{ opt.name }}</option>
          </select>
          <BaseInputError :message="crud.fieldErrors.value.type" />
        </div>

        <BaseSearchSelect 
          v-model="formData.category" category="stimulus"
          :options="categories"
          :label="$t('master_data.category')"
          :nullLabel="$t('master_data.none')"
          :error="crud.fieldErrors.value.category"
        />

        <template v-if="formData.type && formData.type !== 'CUSTOM'">
          <div class="form-group">
            <label>{{ $t('views.stimulus.file') }} *</label>
            <div class="file-choice" :class="{ 'input-invalid': crud.fieldErrors.value.file }">
              <input type="file" ref="fileInput" class="hidden" @change="handleFileUpload" :accept="acceptedFileTypes" />
              <button type="button" class="btn-secondary" style="padding: 5px 15px; font-size: var(--fs-sm);" @click="$refs.fileInput.click()">
                {{ (selectedFile || formData.file) ? $t('views.stimulus.replace_file') : $t('views.stimulus.select_file') }}
              </button>
              <div class="file-name">
                <strong v-if="selectedFile">{{ selectedFile.name }}</strong>
                <a v-else-if="formData.file" :href="formData.file" target="_blank" style="color: var(--accent-text); text-decoration: none;">
                  {{ formData.file.split('/').pop() }}
                </a>
                <span v-else class="text-muted" style="font-style: italic;">{{ $t('views.stimulus.no_file') }}</span>
              </div>
            </div>
            <BaseInputError :message="crud.fieldErrors.value.file" />
            <div v-if="SAMPLE_TYPES.includes(formData.type) && !selectedFile && !formData.file" class="sample-line">
              <button type="button" class="btn-secondary btn-sm" data-testid="stimulus-sample" data-tour="stimulus-sample" @click="useSample">
                <AppIcon :name="formData.type === 'IMAGE' ? 'image' : 'volume'" />
                {{ $t(formData.type === 'IMAGE' ? 'views.stimulus.sample_picture' : 'views.stimulus.sample_tone') }}
              </button>
              <small class="hint-text">{{ $t('views.stimulus.sample_hint') }}</small>
            </div>
          </div>
        </template>

        <div class="form-group mb-15">
          <label>
            {{ $t('views.stimulus.duration') }} 
            <span v-if="formData.type === 'AUDIO' || formData.type === 'VIDEO'">*</span>
          </label>
          <input type="text" v-model="durationDisplay" @blur="parseAndFormatDuration" @keydown.enter.prevent="parseAndFormatDuration"
                 class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.duration }"
                 :placeholder="$t('views.stimulus.duration_placeholder')" />
          <BaseInputError :message="crud.fieldErrors.value.duration" />
          <button
            v-if="(formData.type === 'AUDIO' || formData.type === 'VIDEO') && (selectedFile || formData.file)"
            type="button" class="btn-secondary detect-button" :disabled="isDetecting" @click="detectDuration"
          >
            <AppIcon name="refresh" /> {{ isDetecting ? $t('views.stimulus.detecting') : $t('views.stimulus.detect_from_file') }}
          </button>
          <small style="color: var(--text-muted); font-size: var(--fs-sm); display: block; margin-top: 5px;">
            {{ $t('views.stimulus.duration_info') }}
          </small>
        </div>

        <div class="form-group mb-15">
          <label>{{ $t('views.stimulus.trigger_code') }}</label>
          <input type="text" v-model="formData.trigger_code" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.trigger_code }"
                 :placeholder="$t('views.stimulus.trigger_code_placeholder')" />
          <BaseInputError :message="crud.fieldErrors.value.trigger_code" />
          <small class="hint-text">{{ $t('views.stimulus.trigger_code_info') }}</small>
        </div>

        <div class="form-group mb-15">
          <label>{{ $t('common.description') }}</label>
          <textarea v-model="formData.description" class="form-control" rows="3" :placeholder="$t('modal.desc_placeholder')"></textarea>
        </div>

        <div class="modal-actions">
          <button type="button" class="btn-secondary" @click="crud.closeDialog">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary" :disabled="isUploading">
            {{ isUploading ? $t('common.saving') : $t('actions.save') }}
          </button>
        </div>
      </form>
    </BaseModal>

    <StimulusBulkDialog v-if="bulk" :categories="categories" @close="bulk = false" @saved="bulk = false; loadData()" />
    <MetadataModals :meta="meta" />
  </div>
</template>

<script setup>
import { hasSeveralCreators } from '@/utils/creators'
import { ref, computed, onMounted, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useDelete } from '@/composables/useDelete'
import { useFormatters } from '@/composables/useFormatters'
import { canOpenMedia, readMediaDuration } from '@/utils/media'
import { samplePictureFile, sampleToneFile } from '@/utils/sampleMedia'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import ListBar from '@/components/table/ListBar.vue'
import ListEnd from '@/components/table/ListEnd.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import { useList } from '@/composables/useList'
import MetadataHeaderActions from '@/components/domain/metadata/MetadataHeaderActions.vue'
import MetadataModals from '@/components/domain/metadata/MetadataModals.vue'
import StimulusBulkDialog from '@/components/domain/stimuli/StimulusBulkDialog.vue'
import StimulusThumb from '@/components/domain/StimulusThumb.vue'
import { useManualMetadata } from '@/composables/useManualMetadata'
import { nameById } from '@/utils/recordNames'

const { t } = useI18n()
const items = ref([])
const showCreator = computed(() => hasSeveralCreators(items.value))
const categories = ref([])
const crud = useCrud()
const { showWarning } = useGlobalModal()
const { formatDuration, parseDuration } = useFormatters()

const auth = useAuth()
const canEdit = computed(() => auth.can('stimuli', 'edit'))
const bulk = ref(false)
const hasTimedMedia = computed(() => canEdit.value && items.value.some(item => ['AUDIO', 'VIDEO'].includes(item.type)))

const fileInput = ref(null)
const selectedFile = ref(null)
const isUploading = ref(false)


const typeOptions = computed(() => [
  { id: 'AUDIO', name: t('views.stimulus.type_audio') },
  { id: 'VIDEO', name: t('views.stimulus.type_video') },
  { id: 'IMAGE', name: t('views.stimulus.type_image') },
  { id: 'CUSTOM', name: t('views.stimulus.type_custom') }
])

const acceptedFileTypes = computed(() => {
  if (formData.value.type === 'AUDIO') return 'audio/*'
  if (formData.value.type === 'VIDEO') return 'video/*'
  if (formData.value.type === 'IMAGE') return 'image/*'
  return '*'
})

const getTypeName = (typeId) => {
  const tObj = typeOptions.value.find(o => o.id === typeId)
  return tObj ? tObj.name : typeId
}

const meta = useManualMetadata('stimulus', items)
const list = useList(computed(() => meta.applyFilter(items.value)), {
  columns: {
    name: item => item.name,
    category: item => item.category ? getCategoryName(item.category) : null,
    type: item => getTypeName(item.type),
    trigger_code: item => item.trigger_code,
    duration: item => item.duration,
    description: item => item.description,
    creator: item => item.creator
  },
  facets: { category: 'master_data.category', type: 'views.stimulus.type' },
  narrowed: () => meta.filterState.value.isActive || meta.onlyIncomplete.value
})

const formData = ref({ name: '', type: '', category: null, file: null, duration: null, description: '', trigger_code: '' })
const durationDisplay = ref('')

const SAMPLE_TYPES = ['IMAGE', 'AUDIO']
const useSample = async () => {
  try {
    const file = formData.value.type === 'IMAGE' ? await samplePictureFile(t('views.stimulus.sample_word')) : sampleToneFile()
    selectedFile.value = file
    crud.fieldErrors.value.file = null
    if (formData.value.type === 'AUDIO') extractDuration(file)
  } catch (error) {
    reportApiError(error)
  }
}

const checkFile = async () => {
  const [file, type] = [selectedFile.value, formData.value.type]
  const works = !file || !type || type === 'CUSTOM' || await canOpenMedia(file, type)
  if (!works && file === selectedFile.value) crud.fieldErrors.value.file = t('views.stimulus.file_unreadable')
  return works
}

const handleFileUpload = (event) => {
  const file = event.target.files[0]
  if (file) {
    selectedFile.value = file
    crud.fieldErrors.value.file = null
    checkFile()
    if (formData.value.type === 'AUDIO' || formData.value.type === 'VIDEO') {
      extractDuration(file)
    }
  }
}

const extractDuration = async (file) => {
  const seconds = await readMediaDuration(file, formData.value.type)
  if (seconds !== null) {
    formData.value.duration = seconds
    formatDurationDisplay(seconds)
  }
}

const isDetecting = ref(false)
const detectDuration = async () => {
  isDetecting.value = true
  try {
    const seconds = await readMediaDuration(selectedFile.value || formData.value.file, formData.value.type)
    if (seconds === null) {
      showWarning(t('views.stimulus.detect_failed'), t('common.error'))
      return
    }
    formData.value.duration = seconds
    formatDurationDisplay(seconds)
  } finally {
    isDetecting.value = false
  }
}

const isDetectingAll = ref(false)
const detectAllDurations = async () => {
  isDetectingAll.value = true
  let updated = 0
  const kept = []
  const failed = []
  try {
    for (const item of items.value) {
      if (!['AUDIO', 'VIDEO'].includes(item.type) || !item.file) continue
      const seconds = await readMediaDuration(item.file, item.type)
      if (seconds === null) { failed.push(item.name); continue }
      const stored = Number(item.duration)
      if (item.duration !== null && item.duration !== '' && Math.abs(seconds - stored) >= 1) { kept.push(item.name); continue }
      if (Math.abs(seconds - stored) < 0.0005) continue
      try {
        await api.patch(`stimuli/${item.id}/`, { duration: seconds }, { hideToast: true, silentErrors: true })
        updated++
      } catch (error) {
        console.error(error)
        failed.push(item.name)
      }
    }
  } finally {
    isDetectingAll.value = false
  }
  await loadData()
  let message = t('views.stimulus.detect_all_result', { updated })
  if (kept.length) message += ' ' + t('views.stimulus.detect_all_kept', { names: kept.join(', ') })
  if (failed.length) message += ' ' + t('views.stimulus.detect_all_failed', { names: failed.join(', ') })
  showWarning(message, t('views.stimulus.detect_all'))
}

const formatDurationDisplay = (totalSeconds) => {
  durationDisplay.value = formatDuration(totalSeconds)
}

const parseAndFormatDuration = () => {
  const totalSeconds = parseDuration(durationDisplay.value)
  if (totalSeconds === null) {
    durationDisplay.value = ''
    formData.value.duration = null
    return
  }
  formatDurationDisplay(totalSeconds)
  formData.value.duration = totalSeconds
}

watch(() => formData.value.duration, (newVal) => {
  if (newVal === null || newVal === undefined || newVal === '') {
    durationDisplay.value = ''
    return
  }
  formatDurationDisplay(Number(newVal) || 0)
}, { immediate: true })

watch(() => formData.value.type, () => {
  crud.clearErrors()
})

const resetForm = () => { 
  formData.value = { name: '', type: '', category: null, file: null, duration: null, description: '', trigger_code: '' } 
  durationDisplay.value = ''
  selectedFile.value = null
  if (fileInput.value) fileInput.value.value = ''
}

const populateForm = (item) => { 
  formData.value = { ...item, trigger_code: item.trigger_code || '' } 
  if (!formData.value.type) formData.value.type = 'AUDIO'
  selectedFile.value = null
  if (fileInput.value) fileInput.value.value = ''
}

const loadData = async () => {
  try {
    const [resItems, resCats] = await Promise.all([
      api.get('stimuli/'),
      api.get('category/stimulus/')
    ])
    items.value = resItems.data
    categories.value = resCats.data
  } catch (error) { reportApiError(error) }
}

const getCategoryName = (id) => nameById(categories.value, id)

const markMissing = () => {
  const { name, type, file: stored, duration } = formData.value
  const missing = {
    name: !name?.trim(),
    type: !type,
    file: Boolean(type) && type !== 'CUSTOM' && !selectedFile.value && (!stored || typeof stored !== 'string'),
    duration: ['AUDIO', 'VIDEO'].includes(type) && (duration === null || duration === '')
  }
  const fields = Object.keys(missing).filter(field => missing[field])
  fields.forEach(field => { crud.fieldErrors.value[field] = t('errors.required_field') })
  return fields.length > 0
}
const payloadOf = ({ name, type, category, description, trigger_code: code, duration }) => {
  const payload = new FormData()
  payload.append('name', name)
  payload.append('type', type)
  payload.append('category', category || '')
  payload.append('description', description || '')
  payload.append('trigger_code', (code || '').trim())
  payload.append('duration', duration === null || duration === '' ? '' : duration)
  if (type !== 'CUSTOM' && selectedFile.value) payload.append('file', selectedFile.value)
  return payload
}

const saveRecord = async () => {
  crud.clearErrors()
  parseAndFormatDuration()
  if (markMissing()) return
  isUploading.value = true
  if (!(await checkFile())) {
    isUploading.value = false
    return
  }
  const payload = payloadOf(formData.value)

  try {
    const config = { headers: { 'Content-Type': 'multipart/form-data' } }
    if (crud.isEditing.value) {
      await api.patch(`stimuli/${crud.editingId.value}/`, payload, config)
    } else {
      await api.post('stimuli/', payload, config)
    }
    crud.closeDialog()
    loadData()
  } catch (error) {
    crud.handleFormError(error, t)
  } finally {
    isUploading.value = false
  }
}

const { confirmAndDelete } = useDelete('stimuli', loadData)

onMounted(() => {
  loadData()
  meta.init()
})
</script>

<style scoped>
.file-choice { display: flex; align-items: center; gap: 10px; padding: 10px; border: 1px dashed var(--border-strong); border-radius: var(--radius-sm);
  background: var(--surface); }
.file-name { max-width: 250px; overflow: hidden; font-size: var(--fs-sm); color: var(--text); white-space: nowrap; text-overflow: ellipsis; }
.stimulus-name { display: flex; align-items: center; gap: var(--space-3); min-width: 190px; }
.file-link { display: block; font-size: var(--fs-xs); color: var(--text-muted); text-decoration: none; overflow-wrap: anywhere; }
.file-link:hover { color: var(--accent-text); text-decoration: underline; }
.sample-line { display: flex; align-items: center; gap: var(--space-2); flex-wrap: wrap; margin-top: var(--space-2); }
.duration-cell { font-family: monospace; white-space: nowrap; }
.detect-button { margin-top: 8px; padding: 4px 10px; font-size: var(--fs-sm); }
</style>
