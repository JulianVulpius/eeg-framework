<template>
  <div class="category-manager">
    <CrudHeader 
      :title="$t('nav.playlists')" 
      @add="crud.openAddDialog(resetForm)"
    >
      <MetadataHeaderActions :meta="meta" />
    </CrudHeader>

    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <th class="col-20">
              <ColumnHeaderFilter 
                :title="$t('common.name')" 
                v-model="columnFilters.name" 
                :placeholder="$t('common.search')" 
              />
            </th>
            <th class="col-15">
              <ColumnHeaderFilter 
                :title="$t('master_data.category')" 
                v-model="columnFilters.category" 
                :placeholder="$t('common.search')" 
              />
            </th>
            <th class="col-20">
              <ColumnHeaderFilter 
                :title="$t('common.description')" 
                v-model="columnFilters.description" 
                :placeholder="$t('common.search')" 
              />
            </th>
            <th class="col-15">{{ $t('views.playlist.items_column') }}</th>
            <th v-if="showCreator" class="col-15">
              <ColumnHeaderFilter 
                :title="$t('common.creator')" 
                v-model="columnFilters.creator" 
                :placeholder="$t('common.search')" 
              />
            </th>
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="visibleItems.length === 0">
            <td :colspan="(crud.showIdColumn.value ? 7 : 6) - (showCreator ? 0 : 1)" class="empty-state">{{ $t('common.no_data') }}</td>
          </tr>
          <tr v-for="item in visibleItems" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><strong>{{ item.name }}</strong></td>
            <td><span v-if="item.category" class="badge category-badge">{{ getCategoryName(item.category) }}</span><span v-else class="text-faint">-</span></td>
            <td>{{ item.description || '-' }}</td>
            <td>
              {{ $t('views.playlist.items_count', { count: item.stimuli ? item.stimuli.length : 0 }) }}
              <small class="text-muted d-block">{{ playlistDuration(item) }}</small>
            </td>
            <td v-if="showCreator">{{ item.creator || '-' }}</td>
            <td class="actions-cell">
              <TableActionButtons
                :table-supports-metadata="meta.tableSupportsMetadata.value"
                :has-metadata="!!meta.presence.value[item.id]"
                :missing-forms="meta.missing.value[item.id] || []"
                @view-metadata="meta.openView(item)"
                @edit-metadata="meta.openEdit(item)" 
                @edit="crud.openEditDialog(item.id, () => populateForm(item))"
                @delete="confirmAndDelete(item.id)"
              />
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <BaseModal 
      :isOpen="crud.isDialogOpen.value" 
      :title="crud.dialogTitle.value"
      customClass="large-modal"
      @close="crud.closeDialog"
    >
      <form @submit.prevent="saveRecord">
        <div class="form-row">
          <div class="form-group">
            <label>{{ $t('common.name') }} *</label>
            <input 
              type="text" 
              v-model="formData.name" 
              class="form-control"
              :class="{ 'input-invalid': crud.fieldErrors.value.name }"
            />
            <BaseInputError :message="crud.fieldErrors.value.name" />
          </div>
          <div class="form-group">
            <label>{{ $t('master_data.category') }}</label>
            <BaseSearchSelect 
              v-model="formData.category" category 
              :options="playlistCategories" 
              :nullLabel="$t('master_data.none')" :error="crud.fieldErrors.value.category" />
          </div>
        </div>

        <div class="form-group mb-15">
          <label>{{ $t('common.description') }}</label>
          <textarea v-model="formData.description" class="form-control" rows="3" :placeholder="$t('modal.desc_placeholder')"></textarea>
        </div>
        
        <div class="form-group">
          <label>{{ $t('views.playlist.assigned_label') }} *</label>
          <PlaylistShuffle 
            :availableItems="allStimuli"
            :categories="stimulusCategories"
            v-model="formData.stimuli"
            boxHeight="550px"
          />
          <BaseInputError :message="crud.fieldErrors.value.stimuli" />
        </div>

        <div class="modal-actions">
          <button type="button" class="btn-secondary" @click="crud.closeDialog">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary">{{ $t('actions.save') }}</button>
        </div>
      </form>
    </BaseModal>

    <MetadataModals :meta="meta" />
  </div>
</template>

<script setup>
import { hasSeveralCreators } from '@/utils/creators'
import { ref, onMounted, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'

import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'

import ColumnHeaderFilter from '@/components/table/ColumnHeaderFilter.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import MetadataHeaderActions from '@/components/domain/metadata/MetadataHeaderActions.vue'
import MetadataModals from '@/components/domain/metadata/MetadataModals.vue'
import { useManualMetadata } from '@/composables/useManualMetadata'

import PlaylistShuffle from '@/components/domain/PlaylistShuffle.vue'
import { useFormatters } from '@/composables/useFormatters'

const { t } = useI18n()
const { formatDuration } = useFormatters()
const items = ref([])
const showCreator = computed(() => hasSeveralCreators(items.value))
const allStimuli = ref([])
const stimulusCategories = ref([])
const playlistCategories = ref([])
const crud = useCrud()
const { requireConfirmation } = useGlobalModal()

const columnFilters = ref({
  name: '',
  category: '',
  description: '',
  creator: '' 
})

const playlistDuration = (playlist) => {
  const stimuli = (playlist.stimuli || []).map(id => allStimuli.value.find(s => s.id === id)).filter(Boolean)
  const timed = stimuli.filter(s => s.duration !== null && s.duration !== undefined && s.duration !== '')
  const total = timed.reduce((sum, s) => sum + Number(s.duration), 0)
  const untimed = stimuli.length - timed.length
  return untimed ? `${formatDuration(total)} + ${t('views.playlist.untimed_count', { count: untimed })}` : formatDuration(total)
}

const getCategoryName = (id) => {
  const cat = playlistCategories.value.find(c => c.id === id)
  return cat ? cat.name : '-'
}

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

    if (columnFilters.value.description) {
      const q = columnFilters.value.description.toLowerCase()
      const desc = item.description ? item.description.toLowerCase() : ''
      if (!desc.includes(q)) return false
    }

    if (columnFilters.value.creator) {
      const q = columnFilters.value.creator.toLowerCase()
      const creatorName = item.creator ? item.creator.toLowerCase() : ''
      if (!creatorName.includes(q)) return false
    }

    return true
  })
})

const meta = useManualMetadata('playlist', items)
const visibleItems = computed(() => meta.applyFilter(filteredItems.value))

const formData = ref({ name: '', category: null, description: '', stimuli: [] })

const resetForm = () => { 
  formData.value = { name: '', category: null, description: '', stimuli: [] } 
}

const populateForm = (item) => { 
  formData.value = { 
    name: item.name, 
    category: item.category || null, 
    description: item.description || '',
    stimuli: item.stimuli ? [...item.stimuli] : [] 
  }
}

const loadData = async () => {
  try {
    const [resPlaylists, resStimuli, resCats, resPlayCats] = await Promise.all([
      api.get('playlists/'),
      api.get('stimuli/'),
      api.get('category/stimulus/'),
      api.get('category/playlist/')
    ])
    items.value = resPlaylists.data
    allStimuli.value = resStimuli.data
    stimulusCategories.value = resCats.data
    playlistCategories.value = resPlayCats.data
  } catch (error) { reportApiError(error) }
}

const saveRecord = async () => {
  crud.clearErrors()

  let hasError = false
  if (!formData.value.name || formData.value.name.trim() === '') {
    crud.fieldErrors.value.name = t('errors.required_field')
    hasError = true
  }
  if (!formData.value.stimuli.length) {
    crud.fieldErrors.value.stimuli = t('views.playlist.needs_stimulus')
    hasError = true
  }
  if (hasError) return

  try {
    if (crud.isEditing.value) {
      await api.put(`playlists/${crud.editingId.value}/`, formData.value)
    } else {
      await api.post('playlists/', formData.value)
    }
    crud.closeDialog()
    loadData()
  } catch (error) { 
    crud.handleFormError(error, t)
  }
}

const confirmAndDelete = (id) => {
  requireConfirmation(async () => {
    try {
      await api.delete(`playlists/${id}/`)
      loadData()
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `playlists/${id}/delete-preview/` })
}

onMounted(() => {
  loadData()
  meta.init()
})
</script>