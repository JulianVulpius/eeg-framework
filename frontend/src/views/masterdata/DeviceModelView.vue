<template>
  <div class="category-manager">
    <CrudHeader 
      :title="$t('nav.device_models')" 
      @add="crud.openAddDialog(resetForm)" 
    >
      <label class="header-toggle-wrapper">
        <input type="checkbox" v-model="showInactive" />
        {{ $t('master_data.show_inactive') }}
      </label>
    </CrudHeader>

    <p class="page-lead" data-testid="masterdata-hint">{{ $t('masterdata_hints.device_models') }}</p>

    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <th class="col-20">
              <ColumnHeaderFilter :title="$t('common.name')" v-model="columnFilters.name" :placeholder="$t('common.search')" />
            </th>
            <th class="col-15">
              <ColumnHeaderFilter :title="$t('master_data.manufacturer')" v-model="columnFilters.manufacturer" :placeholder="$t('common.search')" />
            </th>
            <th class="col-15">
              <ColumnHeaderFilter :title="$t('master_data.category')" v-model="columnFilters.category" :placeholder="$t('common.search')" />
            </th>
            <th class="col-15">
              <ColumnHeaderMultiFilter 
                :title="$t('common.eeg_channel')" 
                v-model="columnFilters.channels" 
                :options="channels"
                :placeholder="$t('common.search')" 
                :filterTitle="$t('common.must_include')" 
              />
            </th> 
            <th class="col-10">{{ $t('common.status') }}</th>
            <th class="actions-column col-15">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="filteredItems.length === 0">
            <td :colspan="crud.showIdColumn.value ? 7 : 6" class="empty-state">{{ $t('common.no_data') }}</td>
          </tr>
          <tr 
            v-for="item in filteredItems" 
            :key="item.id"
            :style="!item.is_active ? 'opacity: 0.6; background-color: var(--surface-2);' : ''"
          >
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td>
              <strong>{{ item.name }}</strong>
              <span v-if="item.in_use" class="badge" style="margin-left: 8px;" :title="$t('master_data.in_use_hint')">{{ $t('master_data.in_use', { count: item.in_use }) }}</span>
            </td>
            <td>{{ getManufacturerName(item.manufacturer) }}</td>
            <td><span v-if="item.category" class="badge category-badge">{{ getCategoryName(item.category) }}</span><span v-else class="text-faint">-</span></td>
            
            <td class="channels-cell" :title="item.channel_names">
              <span class="badge secondary-badge">{{ item.channel_names || '-' }}</span>
            </td>

            <td>
              <span v-if="!item.is_active" class="badge">{{ $t('common.inactive') }}</span>
              <span v-else class="badge success-badge">{{ $t('common.active') }}</span>
            </td>
            
            <td class="actions-column">
              <div style="display: flex; gap: 8px; justify-content: flex-end;">
                <button 
                  type="button" 
                  class="btn-icon" 
                  style="cursor: pointer; background: none; border: none; font-size: var(--fs-lg);"
                  :title="$t('master_data.edit_metadata')" 
                  @click="openMetadataTabs(item)"
                >
                  <AppIcon name="tag" />
                </button>
                <TableActionButtons 
                  @edit="crud.openEditDialog(item.id, () => populateForm(item))" 
                  @delete="confirmAndDelete(item.id)" 
                />
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <BaseModal 
      :isOpen="crud.isDialogOpen.value" 
      :title="crud.dialogTitle.value"
      @close="crud.closeDialog"
      customClass="large-modal"
    >
      <form @submit.prevent="saveRecord">
        <div class="form-group">
          <label>{{ $t('common.name') }} *</label>
          <input type="text" v-model="formData.name" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value?.name }" />
          <BaseInputError :message="crud.fieldErrors.value?.name" />
        </div>

        <div class="form-row form-columns">
          <div class="form-group flex-1">
            <label>{{ $t('master_data.manufacturer') }}</label>
            <BaseSearchSelect 
              v-model="formData.manufacturer"
              :options="manufacturers"
              :error="crud.fieldErrors.value?.manufacturer"
            />
          </div>
          <div class="form-group flex-1">
            <label>{{ $t('master_data.category') }}</label>
            <BaseSearchSelect 
              v-model="formData.category" category
              :options="categories"
              :nullLabel="$t('master_data.none')"
              :error="crud.fieldErrors.value?.category"
            />
          </div>
        </div>

        <div class="form-group inline-flex">
          <input type="checkbox" v-model="formData.is_eeg" id="isEegDevice" />
          <label for="isEegDevice">{{ $t('master_data.is_eeg') }}</label>
        </div>

        <div class="form-group inline-flex">
          <input type="checkbox" v-model="formData.is_active" id="isActiveDevice" />
          <label for="isActiveDevice">{{ $t('master_data.is_active') }}</label>
        </div>
        <small class="hint-text" style="margin-top: -10px; margin-bottom: 15px;">{{ $t('master_data.is_active_hint') }}</small>

        <div class="form-group mb-20" v-if="formData.is_eeg">
          <label>{{ $t('common.eeg_channel') }}</label>
          <small class="hint-text" style="display: block; margin-bottom: 8px;">{{ $t('master_data.channel_order_hint') }}</small>
          <BaseTransferList
            v-model="formData.channels"
            :options="channels"
            :leftTitle="$t('master_data.channels_available')"
            :rightTitle="$t('master_data.channels_selected')"
            :searchPlaceholder="$t('common.search')"
            :enableOrdering="true"
          />
          <small v-if="crud.isEditing.value && activeItemInUse" class="hint-text">{{ $t('master_data.channels_in_use_hint') }}</small>
          <BaseInputError :message="crud.fieldErrors.value?.channels" />
        </div>

        <div style="border-top: 2px solid var(--border); padding-top: 20px; margin-bottom: 1.5rem;">
          <div class="form-group mb-15">
            <label style="color: var(--accent-text); font-weight: bold; margin-bottom: 10px; display: block;">{{ $t('master_data.hardware_specs') }}</label>
            <BaseSearchSelect 
              v-model="formData.hardware_specs_group_id" 
              :options="metadataGroups" 
              :placeholder="$t('master_data.select_specs_group')"
              :nullLabel="$t('master_data.none')"
            />
            <small class="hint-text">{{ $t('master_data.device_specs_hint') }}</small>
          </div>

          <div class="form-group">
            <label style="color: var(--success-text); font-weight: bold; margin-bottom: 10px; display: block;">{{ $t('master_data.default_settings') }}</label>
            <BaseSearchSelect 
              v-model="formData.default_settings_group_id" 
              :options="metadataGroups" 
              :placeholder="$t('master_data.select_settings_group')"
              :nullLabel="$t('master_data.none')"
            />
            <small class="hint-text">{{ $t('master_data.device_settings_hint') }}</small>
          </div>
        </div>

        <div class="modal-actions">
          <button type="button" class="btn-secondary" @click="crud.closeDialog">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary">{{ $t('actions.save') }}</button>
        </div>
      </form>
    </BaseModal>

    <DeviceMetadataManagerModal
      v-if="showMetadataTabsModal"
      :isOpen="showMetadataTabsModal"
      :device="activeDeviceForMetadata"
      @close="closeMetadataTabs"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import api, { reportApiError } from '@/services/api'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'

import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import BaseTransferList from '@/components/ui/BaseTransferList.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'

import ColumnHeaderFilter from '@/components/table/ColumnHeaderFilter.vue'
import ColumnHeaderMultiFilter from '@/components/table/ColumnHeaderMultiFilter.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import DeviceMetadataManagerModal from '@/components/domain/DeviceMetadataManagerModal.vue'

const { t } = useI18n()
const crud = useCrud()
const { requireConfirmation } = useGlobalModal()

const items = ref([])
const categories = ref([])
const manufacturers = ref([])
const channels = ref([])
const metadataGroups = ref([])

const showInactive = ref(false)

const showMetadataTabsModal = ref(false)
const activeDeviceForMetadata = ref(null)

const route = useRoute()
const columnFilters = ref({
  name: typeof route.query.search === 'string' ? route.query.search : '',
  manufacturer: '',
  category: '',
  channels: [] 
})

const activeItemInUse = computed(() => {
  if (!crud.isEditing.value) return false
  const item = items.value.find(i => i.id === crud.editingId.value)
  return item ? item.in_use > 0 : false
})

const filteredItems = computed(() => {
  return items.value.filter(item => {
    if (!showInactive.value && !item.is_active) return false

    if (columnFilters.value.name && !item.name.toLowerCase().includes(columnFilters.value.name.toLowerCase())) return false
    if (columnFilters.value.manufacturer) {
      const mName = getManufacturerName(item.manufacturer).toLowerCase()
      if (!mName.includes(columnFilters.value.manufacturer.toLowerCase())) return false
    }
    if (columnFilters.value.category) {
      const cName = getCategoryName(item.category).toLowerCase()
      if (!cName.includes(columnFilters.value.category.toLowerCase())) return false
    }
    if (columnFilters.value.channels && columnFilters.value.channels.length > 0) {
      const itemChannels = item.channels || []
      const hasAllRequired = columnFilters.value.channels.every(reqId => itemChannels.includes(reqId))
      if (!hasAllRequired) return false
    }
    return true
  })
})

const formData = ref({ 
  name: '', 
  manufacturer: null, 
  category: null, 
  is_eeg: false, 
  is_active: true,
  channels: [],
  hardware_specs_group_id: null,
  default_settings_group_id: null
})

const resetForm = () => { 
  formData.value = { 
    name: '', 
    manufacturer: null, 
    category: null, 
    is_eeg: false, 
    is_active: true,
    channels: [],
    hardware_specs_group_id: null,
    default_settings_group_id: null
  } 
}

const populateForm = (item) => { 
  formData.value = { 
    name: item.name, 
    manufacturer: item.manufacturer, 
    category: item.category,
    is_eeg: item.is_eeg !== undefined ? item.is_eeg : false,
    is_active: item.is_active !== false,
    channels: item.channels || [],
    hardware_specs_group_id: item.current_hardware_specs_group_id || null,
    default_settings_group_id: item.current_default_settings_group_id || null
  } 
}

const loadData = async () => {
  try {
    const [resModels, resCats, resManuf, resChannels, mdRes] = await Promise.all([
      api.get('device-models/'),
      api.get('category/device-model/'),
      api.get('manufacturers/'),
      api.get('eeg-channels/'),
      api.get('metadata/groups/')
    ])
    items.value = resModels.data
    categories.value = resCats.data
    manufacturers.value = resManuf.data
    channels.value = resChannels.data 
    metadataGroups.value = mdRes.data
  } catch (error) { reportApiError(error) }
}

const getCategoryName = (categoryId) => {
  if (!categoryId) return '-'
  const cat = categories.value.find(c => c.id === categoryId)
  return cat ? cat.name : '-'
}

const getManufacturerName = (manufacturerId) => {
  if (!manufacturerId) return '-'
  const m = manufacturers.value.find(x => x.id === manufacturerId)
  return m ? m.name : String(manufacturerId)
}

const saveRecord = async () => {
  crud.clearErrors() 

  if (!formData.value.name || formData.value.name.trim() === '') {
    crud.fieldErrors.value = { name: t('errors.required_field') }
    return
  }

  const payload = { ...formData.value }
  if (!payload.is_eeg) payload.channels = []

  try {
    if (crud.isEditing.value) {
      await api.put(`device-models/${crud.editingId.value}/`, payload)
    } else {
      await api.post('device-models/', payload)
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
      await api.delete(`device-models/${id}/`)
      loadData()
    } catch (error) {
      crud.handleFormError(error, t)
    }
  }, { previewUrl: `device-models/${id}/delete-preview/` })
}

const openMetadataTabs = (item) => {
  activeDeviceForMetadata.value = item;
  showMetadataTabsModal.value = true;
}

const closeMetadataTabs = () => {
  showMetadataTabsModal.value = false;
  loadData(); 
}

onMounted(() => { loadData() })
</script>

<style scoped>
.inline-flex { display: flex; align-items: center; gap: 8px; margin-top: 15px; margin-bottom: 15px; }
.inline-flex input { margin: 0; width: auto; cursor: pointer; height: 18px; width: 18px; }
.inline-flex label { margin: 0; font-weight: 600; cursor: pointer; color: var(--text); }

</style>