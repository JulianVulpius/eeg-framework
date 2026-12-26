<template>
  <div class="category-manager">
    <CrudHeader :title="$t('nav.device_models')" @add="openNew">
      <label class="header-toggle-wrapper">
        <input v-model="showInactive" type="checkbox" />
        {{ $t('master_data.show_inactive') }}
      </label>
    </CrudHeader>

    <p class="page-lead" data-testid="masterdata-hint">{{ $t('masterdata_hints.device_models') }}</p>

    <RecordTable :records="records" :actions="actionsOf" :rowClass="item => ({ 'is-inactive': !item.is_active })" @edit="openItem">
      <template #columns>
        <SortHeader class="col-20" :list="list" column="name" :title="$t('common.name')" />
        <SortHeader v-if="list.has('manufacturer')" class="col-15" :list="list" column="manufacturer" :title="$t('master_data.manufacturer')" />
        <SortHeader v-if="list.has('category')" class="col-15" :list="list" column="category" :title="$t('master_data.category')" />
        <SortHeader v-if="list.has('channels')" class="col-30" :list="list" column="channels" :title="$t('common.eeg_channel')" />
        <th class="col-10">{{ $t('common.status') }}</th>
      </template>
      <template #cells="{ item }">
        <td>
          <RowName :name="item.name" @open="openItem(item)" />
          <span v-if="item.in_use" class="badge in-use" :title="$t('master_data.in_use_hint')">
            {{ $t('master_data.in_use', item.in_use) }}
          </span>
        </td>
        <td v-if="list.has('manufacturer')">{{ manufacturerName(item) || '-' }}</td>
        <td v-if="list.has('category')"><CategoryBadge :name="categoryName(item)" /></td>
        <td v-if="list.has('channels')" class="channels-cell">
          <span v-if="item.channel_names?.length" :title="item.channel_names.join(', ')">
            {{ item.channel_names.slice(0, SHOWN_CHANNELS).join(', ') }}
            <span v-if="item.channel_names.length > SHOWN_CHANNELS" class="text-muted">+{{ item.channel_names.length - SHOWN_CHANNELS }}</span>
          </span>
          <span v-else class="text-faint">-</span>
        </td>
        <td>
          <span v-if="item.is_active" class="badge badge-success">{{ $t('common.active') }}</span>
          <span v-else class="badge">{{ $t('common.inactive') }}</span>
        </td>
      </template>
    </RecordTable>

    <RecordDialog :crud="crud" wide @save="save">
      <TextField v-model="form.name" :label="$t('common.name')" required :error="crud.fieldErrors.value.name" />

      <div class="form-row">
        <div class="form-group flex-1">
          <label>{{ $t('master_data.manufacturer') }}</label>
          <BaseSearchSelect v-model="form.manufacturer" :options="manufacturers" :error="crud.fieldErrors.value.manufacturer" />
        </div>
        <div class="form-group flex-1">
          <label>{{ $t('master_data.category') }}</label>
          <BaseSearchSelect v-model="form.category" category="device-model" :options="categories" :nullLabel="$t('master_data.none')"
                            :error="crud.fieldErrors.value.category" />
        </div>
      </div>

      <div class="form-group inline-flex">
        <input id="isEegDevice" v-model="form.is_eeg" type="checkbox" />
        <label for="isEegDevice">{{ $t('master_data.is_eeg') }}</label>
      </div>
      <div class="form-group inline-flex">
        <input id="isActiveDevice" v-model="form.is_active" type="checkbox" />
        <label for="isActiveDevice">{{ $t('master_data.is_active') }}</label>
      </div>
      <small class="hint-text active-hint">{{ $t('master_data.is_active_hint') }}</small>

      <div v-if="form.is_eeg" class="form-group mb-20">
        <label>{{ $t('common.eeg_channel') }}</label>
        <small class="hint-text order-hint">{{ $t('master_data.channel_order_hint') }}</small>
        <BaseTransferList v-model="form.channels" :options="channels" enableOrdering :searchPlaceholder="$t('common.search')"
                          :leftTitle="$t('master_data.channels_available')" :rightTitle="$t('master_data.channels_selected')" />
        <small v-if="isInUse" class="hint-text">{{ $t('master_data.channels_in_use_hint') }}</small>
        <BaseInputError :message="crud.fieldErrors.value.channels" />
      </div>

      <div class="device-forms">
        <div class="form-group mb-15">
          <label class="specs-label">{{ $t('master_data.hardware_specs') }}</label>
          <BaseSearchSelect v-model="form.hardware_specs_group_id" :options="forms" :placeholder="$t('master_data.select_specs_group')"
                            :nullLabel="$t('master_data.none')" />
          <small class="hint-text">{{ $t('master_data.device_specs_hint') }}</small>
        </div>
        <div class="form-group">
          <label class="settings-label">{{ $t('master_data.default_settings') }}</label>
          <BaseSearchSelect v-model="form.default_settings_group_id" :options="forms" :placeholder="$t('master_data.select_settings_group')"
                            :nullLabel="$t('master_data.none')" />
          <small class="hint-text">{{ $t('master_data.device_settings_hint') }}</small>
        </div>
      </div>
    </RecordDialog>

    <DeviceMetadataManagerModal v-if="deviceForForms" isOpen :device="deviceForForms" :canEdit="canEdit" @close="deviceForForms = null; loadData()" />
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import BaseTransferList from '@/components/ui/BaseTransferList.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import RecordDialog from '@/components/ui/RecordDialog.vue'
import TextField from '@/components/ui/TextField.vue'
import CategoryBadge from '@/components/table/CategoryBadge.vue'
import RecordTable from '@/components/table/RecordTable.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import DeviceMetadataManagerModal from '@/components/domain/masterdata/DeviceMetadataManagerModal.vue'
import { useAuth } from '@/composables/useAuth'
import { useRecordForm } from '@/composables/useRecordForm'
import { useRecords } from '@/composables/useRecords'
import { nameById } from '@/utils/ui/recordNames'

const SHOWN_CHANNELS = 8

const { t } = useI18n()
const auth = useAuth()

const showInactive = ref(false)
const records = useRecords({
  endpoint: 'device-models',
  related: {
    categories: 'category/device-model',
    manufacturers: 'manufacturers',
    channels: 'eeg-channels',
    forms: 'metadata/groups'
  },
  shown: devices => devices.filter(device => showInactive.value || device.is_active),
  columns: {
    name: item => item.name,
    manufacturer: item => manufacturerName(item),
    category: item => categoryName(item),
    channels: item => item.channel_names
  },
  facets: { category: 'master_data.category', manufacturer: 'master_data.manufacturer' }
})
const { items, categories, manufacturers, channels, forms, list, loadData } = records

const categoryName = (item) => item.category && nameById(categories.value, item.category)
const manufacturerName = (item) => item.manufacturer && nameById(manufacturers.value, item.manufacturer, String(item.manufacturer))

const { crud, form, openNew, openItem, save } = useRecordForm({
  endpoint: 'device-models',
  empty: () => ({
    name: '', manufacturer: null, category: null, is_eeg: false, is_active: true, channels: [],
    hardware_specs_group_id: null, default_settings_group_id: null
  }),
  fromItem: item => ({
    name: item.name,
    manufacturer: item.manufacturer,
    category: item.category,
    is_eeg: Boolean(item.is_eeg),
    is_active: item.is_active !== false,
    channels: item.channels || [],
    hardware_specs_group_id: item.current_hardware_specs_group_id || null,
    default_settings_group_id: item.current_default_settings_group_id || null
  }),
  toPayload: device => ({ ...device, channels: device.is_eeg ? device.channels : [] }),
  onSaved: loadData
})
const isInUse = computed(() => crud.isEditing.value && items.value.some(item => item.id === crud.editingId.value && item.in_use > 0))

const canEdit = computed(() => auth.can('masterdata', 'edit'))
const deviceForForms = ref(null)
const actionsOf = (item) => ({
  extra: [{
    key: 'metadata', icon: 'form', label: t(canEdit.value ? 'master_data.edit_metadata' : 'metadata_tool.action'),
    run: () => { deviceForForms.value = item }
  }]
})
</script>

<style scoped>
.in-use { margin-left: 8px; }
.inline-flex { display: flex; align-items: center; gap: 8px; margin-top: 15px; margin-bottom: 15px; }
.inline-flex input { margin: 0; width: auto; cursor: pointer; height: 18px; width: 18px; }
.inline-flex label { margin: 0; font-weight: 600; cursor: pointer; color: var(--text); }
.active-hint { margin-top: -10px; margin-bottom: 15px; }
.order-hint { display: block; margin-bottom: 8px; }
.device-forms { border-top: 2px solid var(--border); padding-top: 20px; margin-bottom: 1.5rem; }
.specs-label, .settings-label { display: block; margin-bottom: 10px; font-weight: bold; }
.specs-label { color: var(--accent-text); }
.settings-label { color: var(--success-text); }
</style>
