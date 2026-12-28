<template>
  <div class="category-manager">
    <CrudHeader :title="$t('nav.stimuli')" @add="openNew">
      <button v-if="canEdit" type="button" class="btn-secondary" data-testid="stimulus-bulk-open" @click="bulk = true">
        <AppIcon name="layers" /> {{ $t('stimulus_bulk.open') }}
      </button>
      <button v-if="hasTimedMedia" type="button" class="btn-secondary" :disabled="isDetectingAll" :title="$t('views.stimulus.detect_all_info')"
              @click="detectAllDurations">
        <AppIcon name="refresh" /> {{ isDetectingAll ? $t('views.stimulus.detecting') : $t('views.stimulus.detect_all') }}
      </button>
      <MetadataHeaderActions :meta="records.meta" />
    </CrudHeader>

    <RecordTable :records="records" @edit="openItem">
      <template #columns>
        <SortHeader class="col-25" :list="list" column="name" :title="$t('common.name')" />
        <SortHeader v-if="list.has('category')" class="col-15" :list="list" column="category" :title="$t('master_data.category')" />
        <SortHeader class="col-10" :list="list" column="type" :title="$t('views.stimulus.type')" />
        <SortHeader v-if="list.has('trigger_code')" class="col-10" :list="list" column="trigger_code" :title="$t('views.stimulus.trigger_code')" />
        <SortHeader v-if="list.has('duration')" class="col-10" :list="list" column="duration" :title="$t('views.stimulus.duration')" />
        <SortHeader v-if="list.has('description')" class="col-15 col-extra" :list="list" column="description" :title="$t('common.description')" />
        <SortHeader v-if="showCreator" class="col-15" :list="list" column="creator" :title="$t('common.creator')" />
      </template>
      <template #cells="{ item }">
        <td>
          <span class="stimulus-name">
            <StimulusThumb :stimulus="item" />
            <span>
              <RowName :name="item.name" @open="openItem(item)" />
              <a v-if="item.type !== 'CUSTOM' && item.file" :href="item.file" target="_blank" class="file-link">{{ fileNameIn(item.file) }}</a>
            </span>
          </span>
        </td>
        <td v-if="list.has('category')"><CategoryBadge :name="categoryName(item)" /></td>
        <td>{{ typeName(item) }}</td>
        <td v-if="list.has('trigger_code')">
          <span v-if="item.trigger_code" class="badge">{{ item.trigger_code }}</span>
          <span v-else class="text-faint">-</span>
        </td>
        <td v-if="list.has('duration')" class="duration-cell">
          <span v-if="isGiven(item.duration)">{{ formatDuration(item.duration) }}</span>
          <span v-else class="text-faint" :title="$t('views.playlist.untimed')">-</span>
        </td>
        <td v-if="list.has('description')" class="col-extra">{{ item.description || '-' }}</td>
        <td v-if="showCreator">{{ item.creator || '-' }}</td>
      </template>
    </RecordTable>

    <RecordDialog :crud="crud" :busy="isUploading" :saveLabel="isUploading ? $t('common.saving') : ''" @save="save">
      <TextField v-model="form.name" :label="$t('common.name')" required :error="crud.fieldErrors.value.name" />
      <div class="form-group">
        <label for="stimulus-type">{{ $t('views.stimulus.type') }} *</label>
        <select id="stimulus-type" v-model="form.type" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.type }">
          <option value="" disabled>{{ $t('actions.select') }}</option>
          <option v-for="type in Object.keys(TYPES)" :key="type" :value="type">{{ typeName({ type }) }}</option>
        </select>
        <BaseInputError :message="crud.fieldErrors.value.type" />
      </div>
      <BaseSearchSelect v-model="form.category" category="stimulus" :options="categories" :label="$t('master_data.category')"
                        :nullLabel="$t('master_data.none')" :error="crud.fieldErrors.value.category" />

      <div v-if="needsFile" class="form-group">
        <label>{{ $t('views.stimulus.file') }} *</label>
        <div class="file-choice" :class="{ 'input-invalid': crud.fieldErrors.value.file }">
          <input ref="fileInput" type="file" class="hidden" :accept="TYPES[form.type].accept" @change="takeFile($event.target.files[0])" />
          <button type="button" class="btn-secondary choose-file" @click="fileInput.click()">
            {{ hasFile ? $t('views.stimulus.replace_file') : $t('views.stimulus.select_file') }}
          </button>
          <div class="file-name">
            <strong v-if="newFile">{{ newFile.name }}</strong>
            <a v-else-if="form.file" :href="form.file" target="_blank" class="stored-file">{{ fileNameIn(form.file) }}</a>
            <span v-else class="text-muted no-file">{{ $t('views.stimulus.no_file') }}</span>
          </div>
        </div>
        <BaseInputError :message="crud.fieldErrors.value.file" />
        <div v-if="sample && !hasFile" class="sample-line">
          <button type="button" class="btn-secondary btn-sm" data-testid="stimulus-sample" data-tour="stimulus-sample" @click="useSample">
            <AppIcon :name="sample.icon" /> {{ $t(sample.label) }}
          </button>
          <small class="hint-text">{{ $t('views.stimulus.sample_hint') }}</small>
        </div>
      </div>

      <div class="form-group mb-15">
        <label for="stimulus-duration">{{ $t('views.stimulus.duration') }} <span v-if="isTimed(form.type)">*</span></label>
        <input id="stimulus-duration" v-model="typedDuration" type="text" class="form-control"
               :class="{ 'input-invalid': crud.fieldErrors.value.duration }" :placeholder="$t('views.stimulus.duration_placeholder')"
               @blur="takeTypedDuration" @keydown.enter.prevent="takeTypedDuration" />
        <BaseInputError :message="crud.fieldErrors.value.duration" />
        <button v-if="isTimed(form.type) && hasFile" type="button" class="btn-secondary detect-button" :disabled="isDetecting"
                @click="detectDuration">
          <AppIcon name="refresh" /> {{ isDetecting ? $t('views.stimulus.detecting') : $t('views.stimulus.detect_from_file') }}
        </button>
        <small class="duration-info">{{ $t('views.stimulus.duration_info') }}</small>
      </div>

      <div class="form-group mb-15">
        <label for="stimulus-code">{{ $t('views.stimulus.trigger_code') }}</label>
        <input id="stimulus-code" v-model="form.trigger_code" type="text" class="form-control"
               :class="{ 'input-invalid': crud.fieldErrors.value.trigger_code }" :placeholder="$t('views.stimulus.trigger_code_placeholder')" />
        <BaseInputError :message="crud.fieldErrors.value.trigger_code" />
        <small class="hint-text">{{ $t('views.stimulus.trigger_code_info') }}</small>
      </div>
      <TextField v-model="form.description" rows="3" class="mb-15" :label="$t(isText ? 'views.stimulus.shown_text' : 'common.description')"
                 :placeholder="$t(isText ? 'views.stimulus.shown_text_placeholder' : 'modal.desc_placeholder')" />
    </RecordDialog>

    <StimulusBulkDialog v-if="bulk" :categories="categories" @close="bulk = false" @saved="bulk = false; loadData()" />
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import RecordDialog from '@/components/ui/RecordDialog.vue'
import TextField from '@/components/ui/TextField.vue'
import CategoryBadge from '@/components/table/CategoryBadge.vue'
import RecordTable from '@/components/table/RecordTable.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import StimulusThumb from '@/components/domain/stimuli/StimulusThumb.vue'
import MetadataHeaderActions from '@/components/domain/forms/MetadataHeaderActions.vue'
import StimulusBulkDialog from '@/components/domain/stimuli/StimulusBulkDialog.vue'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useCrud } from '@/composables/useCrud'
import { useFormatters } from '@/composables/useFormatters'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useRecords } from '@/composables/useRecords'
import { canOpenMedia, readMediaDuration } from '@/utils/files/media'
import { nameById } from '@/utils/ui/recordNames'
import { samplePictureFile, sampleToneFile } from '@/utils/files/sampleMedia'
import { isGiven } from '@/utils/values'

const TYPES = {
  AUDIO: { label: 'views.stimulus.type_audio', accept: 'audio/*', timed: true },
  VIDEO: { label: 'views.stimulus.type_video', accept: 'video/*', timed: true },
  IMAGE: { label: 'views.stimulus.type_image', accept: 'image/*' },
  CUSTOM: { label: 'views.stimulus.type_custom', accept: '*' }
}
const SAMPLES = {
  IMAGE: { icon: 'image', label: 'views.stimulus.sample_picture' },
  AUDIO: { icon: 'volume', label: 'views.stimulus.sample_tone' }
}
const isTimed = (type) => Boolean(TYPES[type]?.timed)
const fileNameIn = (url) => url.split('/').pop()

const { t } = useI18n()
const { showWarning } = useGlobalModal()
const { formatDuration, parseDuration } = useFormatters()
const auth = useAuth()

const records = useRecords({
  endpoint: 'stimuli',
  related: { categories: 'category/stimulus' },
  metadata: 'stimulus',
  columns: {
    name: item => item.name,
    category: item => categoryName(item),
    type: item => typeName(item),
    trigger_code: item => item.trigger_code,
    duration: item => item.duration,
    description: item => item.description,
    creator: item => item.creator
  },
  facets: { category: 'master_data.category', type: 'views.stimulus.type' }
})
const { items, categories, list, showCreator, loadData } = records

const categoryName = (item) => item.category && nameById(categories.value, item.category)
const typeName = ({ type }) => (TYPES[type] ? t(TYPES[type].label) : type)

const canEdit = computed(() => auth.can('stimuli', 'edit'))
const bulk = ref(false)
const hasTimedMedia = computed(() => canEdit.value && items.value.some(item => isTimed(item.type)))

const crud = useCrud()
const empty = () => ({ name: '', type: '', category: null, file: null, duration: null, description: '', trigger_code: '' })
const form = ref(empty())
crud.clearErrorsOnEdit(form)
const typedDuration = ref('')
const fileInput = ref(null)
const newFile = ref(null)
const isUploading = ref(false)

const fill = (values) => {
  form.value = values
  newFile.value = null
  if (fileInput.value) fileInput.value.value = ''
  showDuration()
}
const openNew = () => crud.openAddDialog(() => { fill(empty()) })
const openItem = (item) => crud.openEditDialog(item.id, () => {
  fill({ ...item, type: item.type || 'AUDIO', trigger_code: item.trigger_code || '' })
})
watch(() => form.value.type, () => { crud.clearErrors() })

const isText = computed(() => form.value.type === 'CUSTOM')
const needsFile = computed(() => Boolean(form.value.type) && !isText.value)
const hasFile = computed(() => Boolean(newFile.value || form.value.file))
const sample = computed(() => SAMPLES[form.value.type])

const checkFile = async () => {
  const [file, type] = [newFile.value, form.value.type]
  const opens = !file || !needsFile.value || await canOpenMedia(file, type)
  if (!opens && file === newFile.value) crud.fieldErrors.value.file = t('views.stimulus.file_unreadable')
  return opens
}
const useFile = (file) => {
  newFile.value = file
  crud.fieldErrors.value.file = null
}
const takeFile = (file) => {
  if (!file) return
  useFile(file)
  checkFile()
  if (isTimed(form.value.type)) readDuration(file)
}
const useSample = async () => {
  try {
    const isPicture = form.value.type === 'IMAGE'
    const file = isPicture ? await samplePictureFile(t('views.stimulus.sample_word')) : sampleToneFile()
    useFile(file)
    if (!isPicture) readDuration(file)
  } catch (error) { reportApiError(error) }
}

const readDuration = async (source) => {
  const filled = form.value
  const seconds = await readMediaDuration(source, filled.type)
  if (seconds !== null) filled.duration = seconds
  return seconds
}
const takeTypedDuration = () => {
  form.value.duration = parseDuration(typedDuration.value)
  showDuration()
}
const showDuration = () => {
  const { duration } = form.value
  typedDuration.value = isGiven(duration) ? formatDuration(Number(duration) || 0) : ''
}
watch(() => form.value.duration, showDuration)

const isDetecting = ref(false)
const detectDuration = async () => {
  isDetecting.value = true
  try {
    const seconds = await readDuration(newFile.value || form.value.file)
    if (seconds === null) showWarning(t('views.stimulus.detect_failed'), t('common.error'))
  } finally {
    isDetecting.value = false
  }
}

const detectFor = async (item) => {
  const seconds = await readMediaDuration(item.file, item.type)
  if (seconds === null) return 'failed'
  const difference = Math.abs(seconds - Number(item.duration))
  if (isGiven(item.duration) && difference >= 1) return 'kept'
  if (difference < 0.0005) return 'same'
  try {
    await api.patch(`stimuli/${item.id}/`, { duration: seconds }, { hideToast: true, silentErrors: true })
    return 'updated'
  } catch (error) {
    console.error(error)
    return 'failed'
  }
}
const isDetectingAll = ref(false)
const detectAllDurations = async () => {
  const names = { updated: [], kept: [], same: [], failed: [] }
  isDetectingAll.value = true
  try {
    for (const item of items.value.filter(entry => isTimed(entry.type) && entry.file)) names[await detectFor(item)].push(item.name)
  } finally {
    isDetectingAll.value = false
  }
  await loadData()
  showWarning([
    t('views.stimulus.detect_all_result', { updated: names.updated.length }),
    names.kept.length && t('views.stimulus.detect_all_kept', { names: names.kept.join(', ') }),
    names.failed.length && t('views.stimulus.detect_all_failed', { names: names.failed.join(', ') })
  ].filter(Boolean).join(' '), t('views.stimulus.detect_all'))
}

const findMissing = () => {
  const { name, type, duration } = form.value
  const missing = {
    name: !name?.trim(),
    type: !type,
    file: needsFile.value && !hasFile.value,
    duration: isTimed(type) && !isGiven(duration)
  }
  const fields = Object.keys(missing).filter(field => missing[field])
  fields.forEach(field => { crud.fieldErrors.value[field] = t('errors.required_field') })
  return fields.length > 0
}

const payload = () => {
  const { name, type, category, description, trigger_code: code, duration } = form.value
  const data = new FormData()
  data.append('name', name)
  data.append('type', type)
  data.append('category', category || '')
  data.append('description', description || '')
  data.append('trigger_code', (code || '').trim())
  data.append('duration', isGiven(duration) ? duration : '')
  if (needsFile.value && newFile.value) data.append('file', newFile.value)
  return data
}

const save = async () => {
  crud.clearErrors()
  takeTypedDuration()
  if (findMissing()) return
  isUploading.value = true
  try {
    if (!(await checkFile())) return
    const config = { headers: { 'Content-Type': 'multipart/form-data' } }
    if (crud.isEditing.value) await api.patch(`stimuli/${crud.editingId.value}/`, payload(), config)
    else await api.post('stimuli/', payload(), config)
    crud.closeDialog()
    loadData()
  } catch (error) {
    crud.handleFormError(error)
  } finally {
    isUploading.value = false
  }
}
</script>

<style scoped>
.file-choice { display: flex; align-items: center; gap: 10px; padding: 10px; border: 1px dashed var(--border-strong); border-radius: var(--radius-sm);
  background: var(--surface); }
.file-name { max-width: 250px; overflow: hidden; font-size: var(--fs-sm); color: var(--text); white-space: nowrap; text-overflow: ellipsis; }
.stimulus-name { display: flex; align-items: center; gap: var(--space-3); min-width: 190px; }
.file-link { display: block; font-size: var(--fs-xs); color: var(--text-muted); text-decoration: none; overflow-wrap: anywhere; }
.file-link:hover { color: var(--accent-text); text-decoration: underline; }
.choose-file { padding: 5px 15px; font-size: var(--fs-sm); }
.stored-file { color: var(--accent-text); text-decoration: none; }
.no-file { font-style: italic; }
.sample-line { display: flex; align-items: center; gap: var(--space-2); flex-wrap: wrap; margin-top: var(--space-2); }
.duration-cell { font-family: monospace; white-space: nowrap; }
.duration-info { display: block; margin-top: 5px; font-size: var(--fs-sm); color: var(--text-muted); }
.detect-button { margin-top: 8px; padding: 4px 10px; font-size: var(--fs-sm); }
</style>
