<template>
  <div class="component-manager">
    <CrudHeader :title="$t('nav.components')" @add="crud.openAddDialog(resetForm)">
      <TemplatePicker place="components" @added="loadData" />
    </CrudHeader>

    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <th class="col-15">
              <ColumnHeaderFilter :title="$t('common.name')" v-model="columnFilters.name" :placeholder="$t('common.search')" />
            </th>
            <th class="col-15">
              <ColumnHeaderFilter :title="$t('master_data.category')" v-model="columnFilters.category" :placeholder="$t('common.search')" />
            </th>
            <th class="col-15">
              <ColumnHeaderFilter :title="$t('views.components.type')" v-model="columnFilters.type" :placeholder="$t('common.search')" />
            </th>
            <th class="col-25">
              <ColumnHeaderFilter :title="$t('common.description')" v-model="columnFilters.description" :placeholder="$t('common.search')" />
            </th>
            <th v-if="showCreator" class="col-15">
              <ColumnHeaderFilter :title="$t('common.creator')" v-model="columnFilters.creator" :placeholder="$t('common.search')" />
            </th>
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="filteredItems.length === 0">
            <td :colspan="(crud.showIdColumn.value ? 7 : 6) - (showCreator ? 0 : 1)" class="empty-state">{{ $t('common.no_data') }}</td>
          </tr>
          <tr v-for="item in filteredItems" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><strong>{{ item.name }}</strong></td>
            <td><span v-if="item.category" class="badge category-badge">{{ getCategoryName(item.category) }}</span><span v-else class="text-faint">-</span></td>
            <td><span class="badge secondary-badge">{{ getTypeName(item.component_type) }}</span></td>
            <td>{{ item.description || '-' }}</td>
            <td v-if="showCreator">{{ item.creator || '-' }}</td>
            <td class="actions-cell">
              <TableActionButtons :item="item" show-copy show-preview @preview="previewTarget = { kind: 'component', id: item.id, name: item.name }" @edit="crud.openEditDialog(item.id, () => populateForm(item))" @copy="copyRecord(item)" @delete="confirmAndDelete(item.id)" />
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <BaseModal :isOpen="crud.isDialogOpen.value" :title="crud.dialogTitle.value" @close="crud.closeDialog" customClass="large-modal">
      <form @submit.prevent="saveRecord">
        <div class="form-group">
          <label>{{ $t('common.name') }} *</label>
          <input type="text" v-model="formData.name" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.name }" />
          <BaseInputError :message="crud.fieldErrors.value.name" />
        </div>
        
        <div class="form-row form-columns">
          <div class="form-group flex-1">
            <label>{{ $t('master_data.category') }}</label>
            <BaseSearchSelect v-model="formData.category" category :options="categories" :nullLabel="$t('master_data.none')" :error="crud.fieldErrors.value.category" />
          </div>
          <div class="form-group flex-1">
            <label>{{ $t('views.components.type') }} *</label>
            <BaseSearchSelect v-model="formData.component_type" :options="types" />
          </div>
        </div>

        <div class="form-group mb-20">
          <label>{{ $t('common.description') }}</label>
          <textarea v-model="formData.description" rows="2" class="form-control"></textarea>
        </div>

        <div style="border-top: 2px solid var(--border); padding-top: 20px; margin-bottom: 1.5rem;">
          
          <div v-if="isMetadataFormSelected" class="dynamic-config-box">
            <label style="color: var(--accent-text); font-weight: bold; margin-bottom: 10px; display: block;">{{ $t('views.components.select_metadata_group') }} *</label>
            <div class="form-row form-columns">
              <div class="form-group flex-1">
                <BaseSearchSelect
                  v-model="metadataGroupCategoryFilter"
                  :options="metadataGroupCategories"
                  :nullLabel="$t('views.metadata.filter_category_all')"
                  :placeholder="$t('views.metadata.search_category')"
                />
              </div>
              <div class="form-group flex-1">
                <BaseSearchSelect 
                  v-model="selectedMetadataGroupId" 
                  :options="filteredMetadataGroups" 
                  :placeholder="$t('views.components.search_form')"
                  @update:modelValue="updateMetadataParameter"
                />
              </div>
            </div>
            <small class="hint-text">{{ $t('views.components.metadata_auto_hint') }}</small>

            <div style="margin-top: 15px; padding-top: 10px; border-top: 1px solid var(--border);">
              <label style="display: flex; align-items: center; gap: 8px; cursor: pointer; color: var(--text); font-weight: 500;">
                <input 
                  type="checkbox" 
                  v-model="showMetadataTitle" 
                  @change="updateMetadataParameter(selectedMetadataGroupId)" 
                  style="width: 18px; height: 18px;"
                />
                {{ $t('views.components.show_component_title') }}
              </label>
              <label style="display: flex; align-items: center; gap: 8px; cursor: pointer; color: var(--text); font-weight: 500; margin-top: 8px;">
                <input
                  type="checkbox"
                  v-model="scaleMatrix"
                  @change="updateMetadataParameter(selectedMetadataGroupId)"
                  style="width: 18px; height: 18px;"
                />
                {{ $t('views.components.scale_matrix') }}
              </label>
              <small class="hint-text">{{ $t('views.components.scale_matrix_hint') }}</small>
            </div>
          </div>

          <div v-else-if="isTextBlockSelected" class="dynamic-config-box">
            <label style="color: var(--success-text); font-weight: bold; margin-bottom: 10px; display: block;">{{ $t('views.components.text_content') }} *</label>
            <div class="editor-container" style="background: var(--surface);">
              <QuillEditor 
                v-model:content="textContent" 
                contentType="html" 
                theme="snow" 
                @update:content="updateTextParameter"
                @ready="labelEditorToolbar"
                style="min-height: 200px;"
              />
            </div>
            <small class="hint-text">{{ $t('views.components.text_auto_hint') }}</small>
            <details class="text-preview">
              <summary>{{ $t('views.components.text_preview') }}</summary>
              <StandardTextBlock :parameters="{ text: textContent }" />
            </details>
          </div>

          <div v-else-if="isRecordingUploadSelected" class="dynamic-config-box">
            <label style="color: var(--warning-text); font-weight: bold; margin-bottom: 10px; display: block;">{{ $t('views.components.upload_slot_title') }}</label>
            <small class="hint-text">{{ $t('views.components.upload_slot_hint') }}</small>
          </div>

          <div v-else-if="isMediaSelected" class="dynamic-config-box">
            <label style="color: var(--accent-text); font-weight: bold; margin-bottom: 10px; display: block;">{{ $t('views.components.media_title') }} *</label>
            <BaseSearchSelect
              v-model="mediaConfig.media_asset_id"
              :options="mediaOptions"
              :placeholder="$t('common.search')"
              @update:modelValue="updateMediaParameter"
            />
            <small class="hint-text"><IconText :text="$t('views.components.media_hint')" /></small>
            <div class="form-group" style="margin-top: 12px;">
              <label>{{ $t('views.components.media_caption') }}</label>
              <textarea v-model="mediaConfig.caption" rows="2" class="form-control" @input="updateMediaParameter"></textarea>
            </div>
            <div v-if="selectedMediaType === 'IMAGE'" class="form-group">
              <label>{{ $t('views.components.media_min_seconds') }}</label>
              <input type="number" min="0" step="1" v-model.number="mediaConfig.min_seconds" class="form-control" @input="updateMediaParameter" />
            </div>
            <template v-else-if="selectedMediaType">
              <label class="config-check">
                <input type="checkbox" v-model="mediaConfig.require_complete" @change="updateMediaParameter" />
                {{ $t('views.components.media_require_complete') }}
              </label>
              <label class="config-check">
                <input type="checkbox" v-model="mediaConfig.autoplay" @change="updateMediaParameter" />
                {{ $t('views.components.media_autoplay') }}
              </label>
            </template>
            <BaseInputError :message="crud.fieldErrors.value.parameter" />
          </div>

          <div v-else-if="isDocumentSelected" class="dynamic-config-box">
            <label for="doc-asset" class="config-title">{{ $t('views.components.document_title') }} *</label>
            <BaseSearchSelect
              v-model="documentConfig.media_asset_id"
              inputId="doc-asset"
              :options="documentOptions"
              :placeholder="$t('common.search')"
              required
              @update:modelValue="updateDocumentParameter"
            />
            <small class="hint-text"><IconText :text="$t('views.components.document_hint')" /></small>
            <div class="form-group mt-10">
              <label for="doc-caption">{{ $t('views.components.media_caption') }}</label>
              <textarea id="doc-caption" v-model="documentConfig.caption" rows="2" class="form-control" @input="updateDocumentParameter"></textarea>
            </div>
            <label class="config-check">
              <input v-model="documentConfig.require_confirm" type="checkbox" @change="updateDocumentParameter" />
              {{ $t('views.components.document_require_confirm') }}
            </label>
            <div v-if="documentConfig.require_confirm" class="form-group mt-10">
              <label for="doc-confirm-text">{{ $t('views.components.document_confirm_text') }}</label>
              <input id="doc-confirm-text" v-model="documentConfig.confirm_text" type="text" maxlength="300" class="form-control"
                     :placeholder="$t('views.runner.document_confirm_default')" @input="updateDocumentParameter" />
            </div>
            <BaseInputError :message="crud.fieldErrors.value.parameter" />
          </div>

          <div v-else-if="isGallerySelected" class="dynamic-config-box">
            <span class="config-title">{{ $t('views.components.gallery_title') }} *</span>
            <ol v-if="galleryImages.length" class="gallery-pick">
              <li v-for="(image, i) in galleryImages" :key="image.id">
                <img :src="getAbsoluteUrl(image.file)" alt="" class="gallery-thumb" />
                <span class="gallery-name">{{ image.original_filename }}</span>
                <span class="gallery-tools">
                  <button type="button" class="btn-icon" :disabled="i === 0" :aria-label="$t('views.components.gallery_up', { name: image.original_filename })" @click="moveGalleryImage(i, -1)"><AppIcon name="arrowUp" /></button>
                  <button type="button" class="btn-icon" :disabled="i === galleryImages.length - 1" :aria-label="$t('views.components.gallery_down', { name: image.original_filename })" @click="moveGalleryImage(i, 1)"><AppIcon name="arrowDown" /></button>
                  <button type="button" class="btn-icon" :aria-label="$t('views.components.gallery_remove', { name: image.original_filename })" @click="removeGalleryImage(i)"><AppIcon name="x" /></button>
                </span>
              </li>
            </ol>
            <p v-else class="hint">{{ $t('views.components.gallery_empty') }}</p>
            <label for="gallery-add" class="sr-only">{{ $t('views.components.gallery_add') }}</label>
            <select id="gallery-add" class="form-control" :disabled="!galleryChoices.length" @change="onGalleryPick">
              <option value="">{{ galleryChoices.length ? $t('views.components.gallery_add') : $t('views.components.gallery_no_more') }}</option>
              <option v-for="choice in galleryChoices" :key="choice.id" :value="choice.id">{{ choice.name }}</option>
            </select>
            <div class="form-group mt-10">
              <label for="gallery-caption">{{ $t('views.components.media_caption') }}</label>
              <textarea id="gallery-caption" v-model="galleryConfig.caption" rows="2" class="form-control" @input="updateGalleryParameter"></textarea>
            </div>
            <div class="form-row form-columns">
              <div class="form-group flex-1">
                <label for="gallery-layout">{{ $t('views.components.gallery_layout') }}</label>
                <select id="gallery-layout" v-model="galleryConfig.layout" class="form-control" @change="updateGalleryParameter">
                  <option value="grid">{{ $t('views.components.gallery_layout_grid') }}</option>
                  <option value="slideshow">{{ $t('views.components.gallery_layout_slideshow') }}</option>
                </select>
              </div>
              <div v-if="galleryConfig.layout === 'slideshow'" class="form-group flex-1">
                <label for="gallery-seconds">{{ $t('views.components.gallery_auto_advance') }}</label>
                <input id="gallery-seconds" v-model.number="galleryConfig.auto_advance_seconds" type="number" min="0" max="120" step="1"
                       class="form-control" @input="updateGalleryParameter" />
              </div>
            </div>
            <label v-if="galleryConfig.layout === 'slideshow'" class="config-check">
              <input v-model="galleryConfig.require_all_viewed" type="checkbox" @change="updateGalleryParameter" />
              {{ $t('views.components.gallery_require_all') }}
            </label>
            <BaseInputError :message="crud.fieldErrors.value.parameter" />
          </div>

          <div v-else-if="isAddonSelected" class="dynamic-config-box">
            <AddonComponentEditor
              :modelValue="addonConfig"
              :mediaAssets="mediaAssets"
              :componentName="formData.name"
              @update:modelValue="updateAddonParameter"
              @suggest-name="name => { if (!formData.name) formData.name = name }"
            />
            <BaseInputError :message="crud.fieldErrors.value.parameter" />
          </div>

          <div v-else-if="isDeviceSetupSelected" class="dynamic-config-box">
            <label style="color: var(--accent-text); font-weight: bold; margin-bottom: 10px; display: block;">{{ $t('views.components.device_setup_title') }}</label>
            <small class="hint-text">{{ $t('views.components.device_setup_hint') }}</small>
            <label style="display: flex; align-items: center; gap: 8px; cursor: pointer; color: var(--text); font-weight: 500; margin-top: 12px;">
              <input type="checkbox" v-model="requireAllDevices" @change="updateDeviceSetupParameter" style="width: 18px; height: 18px;" />
              {{ $t('views.components.device_setup_require_all') }}
            </label>
          </div>

          <div v-else class="empty-config-box">
            {{ formData.component_type ? $t('views.components.no_config_needed') : $t('views.components.select_type_prompt') }}
          </div>
        </div>

        <div class="modal-actions">
          <button type="button" class="btn-secondary" @click="crud.closeDialog">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary">{{ $t('actions.save') }}</button>
        </div>
      </form>
    </BaseModal>

    <RunnerPreview v-if="previewTarget" :target="previewTarget" @close="previewTarget = null" />
  </div>
</template>

<script setup>
import { hasSeveralCreators } from '@/utils/creators'
import IconText from '@/components/ui/IconText.vue'
import { ref, onMounted, computed, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import { useCopy } from '@/composables/useCopy'
import { useCrud } from '@/composables/useCrud'
import { useFormatters } from '@/composables/useFormatters'
import { useGlobalModal } from '@/composables/useGlobalModal'

import { QuillEditor } from '@vueup/vue-quill'
import '@vueup/vue-quill/dist/vue-quill.snow.css'
import { toQuill2Html } from '@/utils/editorHtml'
import { componentTypeName } from '@/utils/componentTypes'

import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import TemplatePicker from '@/components/domain/TemplatePicker.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'

import TableActionButtons from '@/components/table/TableActionButtons.vue'
import { useRoute, useRouter } from 'vue-router'
import RunnerPreview from '@/components/domain/runner/RunnerPreview.vue'
import AddonComponentEditor from '@/components/domain/addon/AddonComponentEditor.vue'
import StandardTextBlock from '@/components/domain/runner/StandardTextBlock.vue'
import ColumnHeaderFilter from '@/components/table/ColumnHeaderFilter.vue'

const { t } = useI18n()

const EDITOR_LABELS = {
  bold: 'bold', italic: 'italic', underline: 'underline', link: 'link', 'list:ordered': 'list_ordered',
  'list:bullet': 'list_bullet', clean: 'clean', header: 'heading'
}
const labelEditorToolbar = (quill) => {
  const toolbar = quill?.getModule?.('toolbar')?.container
  if (!toolbar) return
  toolbar.querySelectorAll('button').forEach((button) => {
    const format = [...button.classList].find(name => name.startsWith('ql-'))?.slice(3)
    const key = EDITOR_LABELS[button.value ? `${format}:${button.value}` : format] || EDITOR_LABELS[format]
    if (!key) return
    const name = t(`views.components.editor.${key}`)
    if (!button.getAttribute('aria-label')) button.setAttribute('aria-label', name)
    if (!button.getAttribute('title')) button.setAttribute('title', name)
  })
  toolbar.querySelectorAll('.ql-picker-label').forEach((label) => {
    if (!label.getAttribute('aria-label')) label.setAttribute('aria-label', t('views.components.editor.heading'))
    if (!label.getAttribute('title')) label.setAttribute('title', t('views.components.editor.heading'))
  })
}
const crud = useCrud()
const previewTarget = ref(null)
const { requireConfirmation } = useGlobalModal()
const { getAbsoluteUrl } = useFormatters()

const items = ref([]); const showCreator = computed(() => hasSeveralCreators(items.value)); const categories = ref([]); const loadedTypes = ref([]); const metadataGroups = ref([])
const types = computed(() => loadedTypes.value.map(type => ({ ...type, name: componentTypeName(type, t) })))

const formData = ref({ name: '', category: null, component_type: null, description: '', parameter: '{}' })

const columnFilters = ref({
  name: '',
  category: '',
  type: '',
  description: '',
  creator: ''
})

const selectedMetadataGroupId = ref(null)
const textContent = ref('')
const showMetadataTitle = ref(true)
const scaleMatrix = ref(true)

const getTypeName = (id) => { const t = types.value.find(x => x.id === id); return t ? t.name : id }
const getCategoryName = (id) => { const c = categories.value.find(x => x.id === id); return c ? c.name : '-' }

const filteredItems = computed(() => {
  return items.value.filter(item => {
    if (columnFilters.value.name) {
      const q = columnFilters.value.name.toLowerCase()
      if (!item.name.toLowerCase().includes(q)) return false
    }
    if (columnFilters.value.category) {
      const q = columnFilters.value.category.toLowerCase()
      const cName = getCategoryName(item.category).toLowerCase()
      if (!cName.includes(q)) return false
    }
    if (columnFilters.value.type) {
      const q = columnFilters.value.type.toLowerCase()
      const tName = getTypeName(item.component_type).toLowerCase()
      if (!tName.includes(q)) return false
    }
    if (columnFilters.value.creator) {
      const q = columnFilters.value.creator.toLowerCase()
      const creatorName = String(item.creator || '').toLowerCase()
      if (!creatorName.includes(q)) return false
    }
    if (columnFilters.value.description) {
      const q = columnFilters.value.description.toLowerCase()
      if (!item.description || !item.description.toLowerCase().includes(q)) return false
    }
    return true
  })
})

const isMetadataFormSelected = computed(() => {
  if (!formData.value.component_type) return false
  const selectedType = types.value.find(t => t.id === formData.value.component_type)
  return selectedType && selectedType.identifier === 'METADATA_FORM'
})

const isTextBlockSelected = computed(() => {
  if (!formData.value.component_type) return false
  const selectedType = types.value.find(t => t.id === formData.value.component_type)
  return selectedType && selectedType.identifier === 'TEXT_BLOCK'
})

const isMediaSelected = computed(() => {
  if (!formData.value.component_type) return false
  const selectedType = types.value.find(t => t.id === formData.value.component_type)
  return selectedType && selectedType.identifier === 'MEDIA'
})

const mediaAssets = ref([])
const emptyMediaConfig = () => ({ media_asset_id: null, caption: '', min_seconds: 0, require_complete: false, autoplay: false })
const mediaConfig = ref(emptyMediaConfig())
const mediaOptions = computed(() => mediaAssets.value
  .filter(a => ['IMAGE', 'AUDIO', 'VIDEO'].includes(a.media_type))
  .map(a => ({ id: a.id, name: `${a.original_filename} (${a.media_type})` })))
const selectedMediaType = computed(() => mediaAssets.value.find(a => a.id === mediaConfig.value.media_asset_id)?.media_type || '')
const updateMediaParameter = () => {
  formData.value.parameter = JSON.stringify({ ...mediaConfig.value })
}

const selectedIdentifier = computed(() => types.value.find(t => t.id === formData.value.component_type)?.identifier || '')

const isDocumentSelected = computed(() => selectedIdentifier.value === 'DOCUMENT')
const emptyDocumentConfig = () => ({ media_asset_id: null, caption: '', require_confirm: false, confirm_text: '' })
const documentConfig = ref(emptyDocumentConfig())
const documentOptions = computed(() => mediaAssets.value.filter(a => a.media_type === 'DOCUMENT')
  .map(a => ({ id: a.id, name: a.original_filename })))
const updateDocumentParameter = () => {
  formData.value.parameter = JSON.stringify({ ...documentConfig.value })
}

const isGallerySelected = computed(() => selectedIdentifier.value === 'GALLERY')
const emptyGalleryConfig = () => ({ media_asset_ids: [], caption: '', layout: 'grid', auto_advance_seconds: 0, require_all_viewed: false })
const galleryConfig = ref(emptyGalleryConfig())
const imageAssets = computed(() => mediaAssets.value.filter(a => a.media_type === 'IMAGE'))
const galleryImages = computed(() => galleryConfig.value.media_asset_ids
  .map(id => imageAssets.value.find(a => a.id === id)).filter(Boolean))
const galleryChoices = computed(() => imageAssets.value.filter(a => !galleryConfig.value.media_asset_ids.includes(a.id))
  .map(a => ({ id: a.id, name: a.original_filename })))
const updateGalleryParameter = () => {
  formData.value.parameter = JSON.stringify({ ...galleryConfig.value })
}
const addGalleryImage = (id) => {
  if (!id || galleryConfig.value.media_asset_ids.includes(id)) return
  galleryConfig.value.media_asset_ids = [...galleryConfig.value.media_asset_ids, id]
  updateGalleryParameter()
}
const onGalleryPick = (event) => {
  addGalleryImage(Number(event.target.value) || null)
  event.target.value = ''
}
const moveGalleryImage = (index, step) => {
  const ids = [...galleryConfig.value.media_asset_ids]
  const target = index + step
  if (target < 0 || target >= ids.length) return
  ;[ids[index], ids[target]] = [ids[target], ids[index]]
  galleryConfig.value.media_asset_ids = ids
  updateGalleryParameter()
}
const removeGalleryImage = (index) => {
  galleryConfig.value.media_asset_ids = galleryConfig.value.media_asset_ids.filter((_, i) => i !== index)
  updateGalleryParameter()
}

const isAddonSelected = computed(() => selectedIdentifier.value === 'ADDON')
const emptyAddonConfig = () => ({ html: '', settings: {}, media_asset_ids: [], require_complete: true })
const addonConfig = ref(emptyAddonConfig())
const updateAddonParameter = (value) => {
  addonConfig.value = value
  formData.value.parameter = JSON.stringify(value)
}

const isDeviceSetupSelected = computed(() => {
  if (!formData.value.component_type) return false
  const selectedType = types.value.find(t => t.id === formData.value.component_type)
  return selectedType && selectedType.identifier === 'DEVICE_SETUP'
})

const requireAllDevices = ref(false)
const updateDeviceSetupParameter = () => {
  formData.value.parameter = JSON.stringify({ require_all_devices: requireAllDevices.value })
}

const metadataGroupCategories = ref([])
const metadataGroupCategoryFilter = ref(null)
const filteredMetadataGroups = computed(() => {
  if (!metadataGroupCategoryFilter.value) return metadataGroups.value
  return metadataGroups.value.filter(g => g.category === metadataGroupCategoryFilter.value || g.id === selectedMetadataGroupId.value)
})

const isRecordingUploadSelected = computed(() => {
  if (!formData.value.component_type) return false
  const selectedType = types.value.find(t => t.id === formData.value.component_type)
  return selectedType && selectedType.identifier === 'RECORDING_UPLOAD'
})

watch(() => formData.value.component_type, () => {
  if (isMetadataFormSelected.value) updateMetadataParameter(selectedMetadataGroupId.value)
  else if (isTextBlockSelected.value) updateTextParameter()
  else if (isRecordingUploadSelected.value) formData.value.parameter = '{}'
  else if (isDeviceSetupSelected.value) updateDeviceSetupParameter()
  else if (isMediaSelected.value) updateMediaParameter()
  else if (isDocumentSelected.value) updateDocumentParameter()
  else if (isGallerySelected.value) updateGalleryParameter()
  else if (isAddonSelected.value) formData.value.parameter = JSON.stringify(addonConfig.value)
  else formData.value.parameter = '{}'
})

const updateMetadataParameter = (groupId) => {
  formData.value.parameter = groupId ? JSON.stringify({ 
    metadata_group_id: groupId,
    show_title: showMetadataTitle.value,
    scale_matrix: scaleMatrix.value
  }) : '{}'
}

const updateTextParameter = () => {
  formData.value.parameter = JSON.stringify({ text: textContent.value })
}

const resetForm = () => { 
  formData.value = { name: '', category: null, component_type: null, description: '', parameter: '{}' }
  selectedMetadataGroupId.value = null
  textContent.value = ''
  showMetadataTitle.value = true 
  scaleMatrix.value = true
  requireAllDevices.value = false
  metadataGroupCategoryFilter.value = null
  mediaConfig.value = emptyMediaConfig()
  documentConfig.value = emptyDocumentConfig()
  galleryConfig.value = emptyGalleryConfig()
  addonConfig.value = emptyAddonConfig()
}

const populateForm = (item) => {
  let paramStr = typeof item.parameter === 'object' ? JSON.stringify(item.parameter) : (item.parameter || '{}')
  formData.value = { ...item, parameter: paramStr }
  
  selectedMetadataGroupId.value = null
  textContent.value = ''
  showMetadataTitle.value = true
  
  try {
    const parsed = JSON.parse(paramStr)
    if (parsed && parsed.metadata_group_id) {
      selectedMetadataGroupId.value = parsed.metadata_group_id
    }
    if (parsed && parsed.text) {
      textContent.value = toQuill2Html(parsed.text)
    }

    requireAllDevices.value = !!(parsed && parsed.require_all_devices)
    mediaConfig.value = { ...emptyMediaConfig(), ...(parsed && parsed.media_asset_id ? parsed : {}) }
    documentConfig.value = { ...emptyDocumentConfig(), ...(parsed && parsed.media_asset_id ? parsed : {}) }
    galleryConfig.value = { ...emptyGalleryConfig(), ...(parsed && Array.isArray(parsed.media_asset_ids) ? parsed : {}) }
    addonConfig.value = parsed && typeof parsed.html === 'string'
      ? { html: parsed.html, settings: parsed.settings || {}, media_asset_ids: parsed.media_asset_ids || [],
          require_complete: parsed.require_complete !== false }
      : emptyAddonConfig()
    metadataGroupCategoryFilter.value = null

    scaleMatrix.value = !(parsed && parsed.scale_matrix === false)
    if (parsed && parsed.show_title !== undefined) {
      showMetadataTitle.value = parsed.show_title
    } else {
      showMetadataTitle.value = true
    }
  } catch (e) { console.error('Could not parse parameters on edit.', e) }
}

const loadData = async () => {
  try {
    const [compRes, catRes, typeRes, mdRes, mdCatRes, mediaRes] = await Promise.all([
      api.get('components/'), 
      api.get('category/component/'), 
      api.get('component-types/'),
      api.get('metadata/groups/'),
      api.get('category/metadata-group/'),
      api.get('media/assets/', { params: { media_type: 'IMAGE,AUDIO,VIDEO,DOCUMENT' } })
    ])
    mediaAssets.value = mediaRes.data
    items.value = compRes.data; categories.value = catRes.data; loadedTypes.value = typeRes.data; metadataGroups.value = mdRes.data
    metadataGroupCategories.value = mdCatRes.data
  } catch (error) { reportApiError(error) }
}

const saveRecord = async () => {
  crud.clearErrors(); let hasError = false
  if (!formData.value.name) { crud.fieldErrors.value.name = t('errors.required_field'); hasError = true }
  
  if (hasError) return

  const payload = { ...formData.value, parameter: JSON.parse(formData.value.parameter || '{}') }
  
  try {
    if (crud.isEditing.value) {
      await api.put(`components/${crud.editingId.value}/`, payload)
    } else {
      await api.post('components/', payload)
    }
    crud.closeDialog(); loadData()
  } catch (error) { crud.handleFormError(error, t) }
}

const confirmAndDelete = (id) => {
  requireConfirmation(async () => {
    try { 
      await api.delete(`components/${id}/`); 
      loadData() 
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `components/${id}/delete-preview/` })
}

const { copyRecord } = useCopy('components', loadData)

const route = useRoute()
const router = useRouter()
let returnTo = null
watch(() => crud.isDialogOpen.value, (open) => {
  if (!open && returnTo) {
    const build = returnTo
    returnTo = null
    router.push({ path: '/events/page-groups', query: { build } })
  }
})

onMounted(async () => {
  await loadData()
  const wanted = Number(route.query.edit)
  const item = wanted ? items.value.find(entry => entry.id === wanted) : null
  if (item) {
    returnTo = Number(route.query.back) || null
    crud.openEditDialog(item.id, () => populateForm(item))
  }
})
</script>

<style scoped>
.config-title { color: var(--accent-text); font-weight: bold; margin-bottom: 10px; display: block; }
.gallery-pick { list-style: none; margin: 0 0 var(--space-3); padding: 0; display: flex; flex-direction: column; gap: 6px; max-height: 260px; overflow-y: auto; }
.gallery-pick li { display: flex; align-items: center; gap: var(--space-2); padding: 4px 6px; border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2); }
.gallery-thumb { width: 48px; height: 36px; object-fit: cover; border-radius: var(--radius-sm); background: var(--surface-3); }
.gallery-name { flex: 1; font-size: var(--fs-sm); word-break: break-all; }
.gallery-tools { display: flex; gap: 2px; }
.config-check { display: flex; align-items: center; gap: 8px; cursor: pointer; color: var(--text); font-weight: 500; margin-top: 10px; }
.dynamic-config-box { background: var(--surface); padding: 15px 20px; border-radius: var(--radius); border: 1px solid var(--border); box-shadow: inset 0 2px 4px rgba(0,0,0,0.02); }
.empty-config-box { padding: 30px 20px; text-align: center; background: var(--surface-2); border: 2px dashed var(--border); border-radius: var(--radius); color: var(--text-muted); font-style: italic; }
:deep(.ql-toolbar) { border-top-left-radius: 4px; border-top-right-radius: 4px; background: var(--surface); }
:deep(.ql-container) { border-bottom-left-radius: 4px; border-bottom-right-radius: 4px; font-size: var(--fs-md); }
.text-preview { margin-top: var(--space-3); }
.text-preview summary { cursor: pointer; font-size: var(--fs-sm); color: var(--text-muted); margin-bottom: var(--space-2); }
</style>