<template>
  <div class="event-detail-view">
    <div class="header-area">
      <div style="width: 100%;">
        <BaseBreadcrumb :items="breadcrumbItems" />
        <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 5px;">
          <h2>{{ $t('views.events.detail_title') }}: {{ eventData.name }}</h2>
        </div>
      </div>
    </div>

    <BaseTabs v-model="activeTab" :tabs="studyTabs" :label="$t('views.events.tabs_label')" id-prefix="study" />

    <div class="tab-content" role="tabpanel" :id="panelIdFor('study')" :aria-labelledby="tabIdFor('study', activeTab)" tabindex="0">
      
      <div v-if="activeTab === 'general'" class="panel">
        <div class="panel-header">
          <h3>{{ $t('views.events.tab_general') }}</h3>
          <button @click="saveGeneral" class="btn-primary" v-if="tabCan('general')">{{ $t('actions.save') }}</button>
        </div>
        <div class="form-row" style="display: flex; gap: 1rem; max-width: 600px; margin-bottom: 20px;">
          <div class="form-group flex-1">
            <label>{{ $t('common.name') }} *</label>
            <input v-model="eventData.name" type="text" class="form-control" />
          </div>
          <div class="form-group flex-1">
            <label>{{ $t('master_data.category') }}</label>
            <BaseSearchSelect v-model="eventData.category" category :options="categories" :placeholder="$t('views.events.select_category')" :nullLabel="$t('master_data.none')" :error="crudHelper.fieldErrors.value.category" />
          </div>
        </div>
        <div class="form-group" style="max-width: 600px; margin-bottom: 20px;">
          <label>{{ $t('nav.locations') }}</label>
          <BaseSearchSelect v-model="eventData.location" :options="locations" :placeholder="$t('common.search')" :nullLabel="$t('master_data.none')" />
        </div>
        <div class="form-row" style="display: flex; gap: 1rem; max-width: 600px; margin-bottom: 20px;">
          <div class="form-group flex-1 date-time">
            <label>{{ $t('views.events.start') }}</label>
            <div class="flex-gap-10">
              <input type="date" v-model="eventData.event_start_date" :aria-label="`${$t('views.events.start')} – ${$t('common.date')}`" class="form-control" />
              <input type="time" v-model="eventData.event_start_time" :aria-label="`${$t('views.events.start')} – ${$t('common.time')}`" class="form-control max-w-130" :class="{ 'input-invalid': timeErrors.start_time || fieldErrors.start_time }" @focus="initializeTimeField(eventData, 'event_start_time')" @blur="validateTimeField(eventData.event_start_time, 'start_time', $t('errors.invalid_time', 'Enter valid time'))"/>
            </div>
            <BaseInputError :message="timeErrors.start_time || fieldErrors.start_time" />
          </div>
          <div class="form-group flex-1 date-time">
            <label>{{ $t('views.events.end') }}</label>
            <div class="flex-gap-10">
              <input type="date" v-model="eventData.event_end_date" :aria-label="`${$t('views.events.end')} – ${$t('common.date')}`" class="form-control" />
              <input type="time" v-model="eventData.event_end_time" :aria-label="`${$t('views.events.end')} – ${$t('common.time')}`" class="form-control max-w-130" :class="{ 'input-invalid': timeErrors.end_time || fieldErrors.end_time }" @focus="initializeTimeField(eventData, 'event_end_time')" @blur="validateTimeField(eventData.event_end_time, 'end_time', $t('errors.invalid_time', 'Enter valid time'))"/>
            </div>
            <BaseInputError :message="timeErrors.end_time || fieldErrors.end_time" />
          </div>
        </div>
        <div class="form-group" style="max-width: 600px; margin-bottom: 20px;">
          <label>{{ $t('common.description') }}</label>
          <textarea v-model="eventData.description" class="form-control" rows="4"></textarea>
        </div>
      </div>

      <div v-if="activeTab === 'media'" class="panel">
        <div class="panel-header">
          <h3>{{ $t('views.events.tab_media')}}</h3>
        </div>
        <p style="margin-bottom: 30px; color: var(--text-muted);">{{ $t('views.events.media_desc')}}</p>
        
        <div class="media-management-grid">
          
          <div class="media-slot">
            <h4 style="color: var(--text); border-bottom: 1px solid var(--border); padding-bottom: 5px; margin-bottom: 15px;">
              {{ $t('views.events.tab_logo') }}
            </h4>
            <div class="slot-content">
              <div class="upload-section">
                <p class="muted-note">
                  {{ eventData.logo ? ($t('views.events.replace_image')) : $t('actions.select_image') }}
                </p>
                <ImageUploadBox v-if="tabCan('media')" :eventName="eventData.name" @success="(newId) => handleMediaReplace('logo', newId)" />
              </div>

              <div class="preview-section" v-if="eventData.logo">
                <p class="muted-note">
                   {{ $t('views.events.tab_logo') }}
                </p>
                <ImagePreview 
                  :assetId="eventData.logo" 
                  :mediaCategories="mediaCategories"
                  @deleted="savePartialEvent({ logo: null })" 
                />
              </div>
            </div>
          </div>

          <div class="media-slot">
            <h4 style="color: var(--text); border-bottom: 1px solid var(--border); padding-bottom: 5px; margin-bottom: 15px;">
              {{ $t('views.events.tab_poster') }}
            </h4>
            <div class="slot-content">
              <div class="upload-section">
                <p class="muted-note">
                  {{ eventData.poster ? ($t('views.events.replace_image')) : $t('actions.select_image') }}
                </p>
                <ImageUploadBox v-if="tabCan('media')" :eventName="eventData.name" @success="(newId) => handleMediaReplace('poster', newId)" />
              </div>

              <div class="preview-section" v-if="eventData.poster">
                <p class="muted-note">
                   {{ $t('views.events.tab_poster') }}
                </p>
                <ImagePreview 
                  :assetId="eventData.poster" 
                  :mediaCategories="mediaCategories"
                  @deleted="savePartialEvent({ poster: null })" 
                />
                <label class="checkbox-label poster-toggle">
                  <input
                    type="checkbox"
                    :checked="!!eventData.show_poster_in_runner" :disabled="!tabCan('media')"
                    @change="savePartialEvent({ show_poster_in_runner: $event.target.checked })"
                  />
                  {{ $t('views.events.poster_in_runner') }}
                </label>
                <p class="muted-note">{{ $t('views.events.poster_in_runner_hint') }}</p>
              </div>
            </div>
          </div>

        </div>
      </div>

      <div v-if="activeTab === 'gallery'" class="panel">
        <div class="panel-header">
          <h3>{{ $t('views.events.tab_gallery')}}</h3>
        </div>
        <p style="margin-bottom: 25px; color: var(--text-muted);">{{ $t('views.events.gallery_desc')}}</p>
        
        <EventMediaGallery :eventId="eventId" :eventName="eventData.name" :canEdit="tabCan('gallery')" :canDelete="tabCan('gallery', 'delete')" />
      </div>

      <div v-if="activeTab === 'page_groups'" class="panel">
        <div class="panel-header">
          <h3>{{ $t('nav.page_groups') }}</h3>
          <button @click="savePageGroups" class="btn-primary" v-if="tabCan('flow')">{{ $t('actions.save') }}</button>
        </div>
        <BaseTransferList
          v-model="assignedPageGroups"
          :options="availablePageGroups"
          :leftTitle="$t('views.events.available_groups')"
          :rightTitle="$t('views.events.selected_groups')"
          :enableOrdering="false" 
          :disabled="!tabCan('flow')"
          :leftFilterFn="filterAvailableLogic"
          :rightFilterFn="filterSelectedLogic"
        >
          <template #left-filters>
            <BaseSearchSelect v-model="filterAvailablePG" :options="pageGroupCategories" :placeholder="$t('views.metadata.search_category')" />
          </template>
          <template #right-filters>
            <BaseSearchSelect v-model="filterSelectedPG" :options="pageGroupCategories" :placeholder="$t('views.metadata.search_category')" />
          </template>
        </BaseTransferList>
      </div>

      <div v-if="activeTab === 'devices'" class="panel">
        <div class="panel-header">
          <h3>{{ $t('views.events.tab_device_pool') }}</h3>
          <button @click="saveDevicePool" class="btn-primary" v-if="tabCan('devices')">{{ $t('actions.save') }}</button>
        </div>
        <p style="margin-bottom: 25px; color: var(--text-muted);">
          {{ $t('views.events.device_pool_desc') }}
        </p>
        
        <BaseTransferList
          v-model="eventData.devices"
          :options="poolDeviceOptions"
          :leftTitle="$t('views.events.available_devices')"
          :rightTitle="$t('views.events.selected_devices')"
          :searchPlaceholder="$t('views.events.search_devices')"
          :enableOrdering="false"
          :disabled="!tabCan('devices')"
          :leftFilterFn="filterAvailableDeviceLogic"
          :rightFilterFn="filterSelectedDeviceLogic"
        >
          <template #left-filters>
            <BaseSearchSelect v-model="filterAvailableDevice" :options="deviceCategories" :placeholder="$t('views.metadata.search_category')" />
          </template>
          <template #right-filters>
            <BaseSearchSelect v-model="filterSelectedDevice" :options="deviceCategories" :placeholder="$t('views.metadata.search_category')" />
          </template>
        </BaseTransferList>
      </div>

      <div v-if="activeTab === 'groups'" class="panel">
        <div class="panel-header">
          <h3>{{ $t('views.events.tab_groups') }}</h3>
          <button @click="openModal('group')" class="btn-primary" v-if="tabCan('groups')"><AppIcon name="plus" /> {{ $t('views.events.new_group') }}</button>
        </div>
        <table class="data-table">
          <thead>
            <tr>
              <th class="col-25"><ColumnHeaderFilter :title="$t('views.events.group_name')" v-model="groupFilters.name" :placeholder="$t('common.search')" /></th>
              <th class="col-35"><ColumnHeaderFilter :title="$t('common.description')" v-model="groupFilters.description" :placeholder="$t('common.search')" /></th>
              <th class="col-25">{{ $t('views.events.assigned_phase') }}</th>
              <th class="actions-column">{{ $t('actions.actions') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="grp in filteredGroups" :key="grp.id">
              <td><strong>{{ grp.name }}</strong></td>
              <td>{{ grp.description || '-' }}</td>
              <td>
                <div v-if="grp.page_groups && grp.page_groups.length > 0" style="display: flex; gap: 5px; flex-wrap: wrap;">
                  <span v-for="(pgId, index) in grp.page_groups" :key="pgId" class="badge category-badge">
                    {{ index + 1 }}. {{ getEntityName(availablePageGroups, pgId) }}
                  </span>
                </div>
                <span v-else class="text-muted">{{ $t('views.events.no_phases_assigned') }}</span>
              </td>
              <td class="actions-cell">
                <TableActionButtons area="studies.groups" :scope="{ event: eventId, group: grp.id }" @edit="openModal('group', grp)" @delete="deleteEntity('event-management/groups', grp.id, loadGroups)" />
              </td>
            </tr>
            <tr v-if="!filteredGroups.length"><td colspan="4" class="text-center">{{ $t('common.no_data') }}</td></tr>
          </tbody>
        </table>
      </div>

      <div v-if="activeTab === 'phases'" class="panel">
        <div class="panel-header">
          <h3>{{ $t('views.events.assigned_phases') }}</h3>
        </div>
        <p style="margin-bottom: 20px; color: var(--text-2);">{{ $t('views.events.phases_description') }}</p>
        <EventGroupPhaseAssignment 
          :eventGroups="eventGroups" 
          :pageGroups="resolvedAssignedPageGroups" 
          :eventDevicePool="resolvedDevicePool"
          :deviceCategories="deviceCategories"
          :canEdit="tabCan('phases')"
          @update-assignment="saveEventGroupPhase" 
          @edit-metadata="openPhaseMetadataModal"
        />
      </div>

      <EventSubjectsTab v-if="activeTab === 'subjects'" :eventId="eventId" :eventGroups="eventGroups" :canEdit="tabCan('subjects') || can('sessions', 'edit', { event: eventId })" :canDelete="tabCan('subjects', 'delete')" />

      <EventStaffTab v-if="activeTab === 'staff'" :eventId="eventId" :eventGroups="eventGroups" :canEdit="tabCan('staff')" />

      <EventRolesTab v-if="activeTab === 'roles'" :eventId="eventId" :canEdit="tabCan('roles')" />
    </div>

    <BaseModal :isOpen="modals.group" :title="editingId ? $t('views.events.edit_group') : $t('views.events.new_group')" @close="closeModal('group')">
      <div class="form-group">
        <label>{{ $t('views.events.group_name') }} *</label>
        <input v-model="forms.group.name" type="text" class="form-control" />
      </div>
      <div class="form-group">
        <label>{{ $t('common.description') }}</label>
        <textarea v-model="forms.group.description" class="form-control"></textarea>
      </div>
      <div class="modal-actions">
        <button @click="closeModal('group')" class="btn-secondary">{{ $t('actions.cancel') }}</button>
        <button @click="saveEntity('event-management/groups', forms.group, loadGroups, 'group')" class="btn-primary">{{ $t('actions.save') }}</button>
      </div>
    </BaseModal>

    <PhaseConfigMetadataModal 
      :isOpen="isPhaseMetadataModalOpen"
      :instanceId="editingPhaseConfig?.metadata_instance"
      :configName="editingPhaseConfig?.device_name"
      @close="isPhaseMetadataModalOpen = false"
    />

  </div>
</template>

<script setup>
import { ref, onMounted, computed, reactive, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import api, { apiErrorMessage, reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useTimeInput } from '@/composables/useTimeInput'

import BaseBreadcrumb from '@/components/ui/BaseBreadcrumb.vue'
import BaseTabs from '@/components/ui/BaseTabs.vue'
import { panelIdFor, tabIdFor } from '@/utils/tabs'
import BaseTransferList from '@/components/ui/BaseTransferList.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import ColumnHeaderFilter from '@/components/table/ColumnHeaderFilter.vue'
import EventGroupPhaseAssignment from '@/components/domain/event/EventGroupPhaseAssignment.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import EventSubjectsTab from '@/components/domain/event/EventSubjectsTab.vue'
import EventStaffTab from '@/components/domain/event/EventStaffTab.vue'
import EventRolesTab from '@/components/domain/event/EventRolesTab.vue'
import ImagePreview from '@/components/ui/ImagePreview.vue'
import ImageUploadBox from '@/components/ui/ImageUploadBox.vue'
import EventMediaGallery from '@/components/domain/event/EventMediaGallery.vue'
import PhaseConfigMetadataModal from '@/components/domain/event/PhaseConfigMetadataModal.vue'

const route = useRoute()
const { t } = useI18n()
const { can } = useAuth()
const TAB_AREA = { general: 'general', media: 'media', gallery: 'gallery', page_groups: 'flow', devices: 'devices',
  groups: 'groups', phases: 'phases', subjects: 'subjects', staff: 'staff', roles: 'roles' }
const tabCan = (tab, level = 'edit') => can(`studies.${TAB_AREA[tab] || tab}`, level, { event: route.params.id })
const crudHelper = useCrud() 
const { requireConfirmation, showWarning } = useGlobalModal()
const { initializeTime, validateTime, parseApiTime, buildApiPayload } = useTimeInput()

const eventId = route.params.id
const activeTab = ref('general')
const studyTabs = computed(() => [
  { key: 'general', label: t('views.events.tab_general') },
  { key: 'page_groups', label: t('nav.page_groups') },
  { key: 'groups', label: t('views.events.tab_groups') },
  { key: 'phases', label: t('views.events.tab_phases') },
  { key: 'subjects', label: t('views.events.tab_subjects') },
  { key: 'devices', label: t('views.events.tab_device_pool') },
  { key: 'media', label: t('views.events.tab_media'), more: true },
  { key: 'gallery', label: t('views.events.tab_gallery'), more: true },
  { key: 'staff', label: t('views.events.tab_staff'), more: true },
  { key: 'roles', label: t('views.events.tab_roles'), more: true }
].filter(tab => tabCan(tab.key, 'view')))
watch(studyTabs, (tabs) => {
  if (tabs.length && !tabs.some(tab => tab.key === activeTab.value)) activeTab.value = tabs[0].key
}, { immediate: true })
const eventData = ref({})

const availablePageGroups = ref([])
const assignedPageGroups = ref([])
const allMasterDevices = ref([]) 
const eventGroups = ref([])

const pageGroupCategories = ref([])
const deviceCategories = ref([]) 
const categories = ref([])
const locations = ref([])
const mediaCategories = ref([])

const groupFilters = ref({ name: '', description: '' })

const filterAvailablePG = ref(null)
const filterSelectedPG = ref(null)
const filterAvailableLogic = (opt) => !filterAvailablePG.value || opt.category === filterAvailablePG.value
const filterSelectedLogic = (opt) => !filterSelectedPG.value || opt.category === filterSelectedPG.value

const filterAvailableDevice = ref(null)
const filterSelectedDevice = ref(null)
const filterAvailableDeviceLogic = (opt) => !filterAvailableDevice.value || opt.category === filterAvailableDevice.value
const filterSelectedDeviceLogic = (opt) => !filterSelectedDevice.value || opt.category === filterSelectedDevice.value

const breadcrumbItems = computed(() => [
  { label: t('nav.events'), route: '/events' },
  { label: eventData.value.name || t('common.loading') }
])

const isPhaseMetadataModalOpen = ref(false)
const editingPhaseConfig = ref(null)

const openPhaseMetadataModal = (config) => {
  editingPhaseConfig.value = config
  isPhaseMetadataModalOpen.value = true
}

const poolDeviceOptions = computed(() => {
  const selected = eventData.value?.devices || []
  return allMasterDevices.value.filter(d => d.is_active || selected.includes(d.id))
})

const resolvedDevicePool = computed(() => {
  if (!eventData.value.devices || eventData.value.devices.length === 0) return [];
  
  return eventData.value.devices.map(deviceId => {
    const id = typeof deviceId === 'object' ? deviceId.id : deviceId;
    const master = allMasterDevices.value.find(d => d.id === id);
    
    if (master) {
      return {
        id: master.id, 
        device_model_id: master.id,
        device_name: master.name || 'Unbekanntes Gerät',
        category: master.category,
        channels: master.channel_names || master.channels || []
      };
    }
    return null;
  }).filter(Boolean);
});

const getEntityName = (list, id, key = 'name') => {
  if (!id) return null
  const item = list.find(i => i.id === id)
  return item ? item[key] : id
}

const filteredGroups = computed(() => {
  return eventGroups.value.filter(g => {
    if (groupFilters.value.name && !g.name.toLowerCase().includes(groupFilters.value.name.toLowerCase())) return false
    if (groupFilters.value.description && (!g.description || !g.description.toLowerCase().includes(groupFilters.value.description.toLowerCase()))) return false
    return true
  })
})

const resolvedAssignedPageGroups = computed(() => {
  const assignedIds = assignedPageGroups.value.map(val => typeof val === 'object' ? val.id : val)
  return availablePageGroups.value.filter(pg => assignedIds.includes(pg.id))
})

const modals = reactive({ group: false })
const editingId = ref(null)

const defaultForms = {
  group: { event: eventId, name: '', description: '', page_groups: [] }
}
const forms = reactive(JSON.parse(JSON.stringify(defaultForms)))

const fieldErrors = reactive({ start_time: '', end_time: '' })
const timeErrors = reactive({ start_time: '', end_time: '' })

const initializeTimeField = (dataObj, key) => {
  const tempRef = ref(dataObj[key])
  initializeTime(tempRef, '00:00')
  dataObj[key] = tempRef.value
}
const validateTimeField = (val, key, errorMsg) => {
  timeErrors[key] = ''
  if (!val) return true 
  const isValid = validateTime(val, errorMsg)
  if (!isValid) timeErrors[key] = errorMsg
  return isValid
}

const extractDatePart = (isoString) => {
  if (!isoString) return ''
  const d = new Date(isoString)
  return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0')
}

const loadEventBaseData = async () => {
  try {
    const res = await api.get(`events/${eventId}/`)
    
    if (!res.data.devices) {
      res.data.devices = []
    }
    
    eventData.value = res.data
    eventData.value.event_start_date = extractDatePart(res.data.event_start)
    eventData.value.event_start_time = parseApiTime(res.data.event_start) 
    eventData.value.event_end_date = extractDatePart(res.data.event_end)
    eventData.value.event_end_time = parseApiTime(res.data.event_end) 
    assignedPageGroups.value = res.data.page_groups || []
  } catch (err) { reportApiError(err) }
}

const loadPageGroupsAndCategories = async () => {
  try {
    const [pgRes, catRes, evCatRes, locRes, mediaCatRes, deviceRes, deviceCatRes] = await Promise.all([
      api.get('page-groups/'), api.get('category/page-group/'),
      api.get('category/event/'), api.get('locations/'),
      api.get('category/media-asset/'), api.get('device-models/'),
      api.get('category/device-model/')
    ])
    availablePageGroups.value = pgRes.data; pageGroupCategories.value = catRes.data
    categories.value = evCatRes.data; locations.value = locRes.data
    mediaCategories.value = mediaCatRes.data
    deviceCategories.value = deviceCatRes.data
    
    allMasterDevices.value = deviceRes.data.map(dev => ({
      ...dev, 
      id: dev.id,
      name: dev.name + (dev.manufacturer_name ? ` (${dev.manufacturer_name})` : '') + (dev.is_active ? '' : ` – ${t('common.inactive')}`),
      category: dev.category 
    }))
  } catch (err) { reportApiError(err) }
}

const loadGroups = async () => { try { const res = await api.get(`event-management/groups/?event=${eventId}`); eventGroups.value = res.data } catch (err) { reportApiError(err) } }

const saveGeneral = async () => {
  fieldErrors.start_time = ''; fieldErrors.end_time = ''
  crudHelper.clearErrors()
  let hasError = false
  if (eventData.value.event_start_time && !eventData.value.event_start_date) { fieldErrors.start_time = t('errors.time_without_date'); hasError = true }
  if (eventData.value.event_end_time && !eventData.value.event_end_date) { fieldErrors.end_time = t('errors.time_without_date'); hasError = true }
  if (eventData.value.event_start_time && !validateTimeField(eventData.value.event_start_time, 'start_time', t('errors.invalid_time', 'Enter valid time'))) hasError = true
  if (eventData.value.event_end_time && !validateTimeField(eventData.value.event_end_time, 'end_time', t('errors.invalid_time', 'Enter valid time'))) hasError = true
  if (hasError) return

  try {
    const payload = { ...eventData.value }
    if (payload.event_start_date) payload.event_start = buildApiPayload(payload.event_start_date, payload.event_start_time || '00:00')
    else payload.event_start = null
    if (payload.event_end_date) payload.event_end = buildApiPayload(payload.event_end_date, payload.event_end_time || '00:00')
    else payload.event_end = null

    delete payload.event_start_date; delete payload.event_start_time; delete payload.event_end_date; delete payload.event_end_time
    await api.put(`events/${eventId}/`, payload)
  } catch (error) { crudHelper.handleFormError(error, t) }
}

const savePartialEvent = async (payload) => {
  try {
    await api.patch(`events/${eventId}/`, payload)
    await loadEventBaseData() 
  } catch (error) {
    console.error('saving the study failed', error)
    showWarning(t('common.error_saving'), t('common.error'))
  }
}

const saveDevicePool = async () => {
  try {
    await api.patch(`events/${eventId}/`, {
      devices: eventData.value.devices
    })
    await loadEventBaseData()
  } catch (error) {
    crudHelper.handleFormError(error, t)
  }
}

const handleMediaReplace = async (field, newAssetId) => {
  try {
    const oldAssetId = eventData.value[field]
    await api.patch(`events/${eventId}/`, { [field]: newAssetId })

    if (oldAssetId && oldAssetId !== newAssetId) {
      try {
        await api.delete(`media/assets/${oldAssetId}/`)
      } catch (e) { console.warn("old image couldnt be deleted", e) }
    }
    await loadEventBaseData() 
  } catch (error) {
    console.error('replacing the image failed', error)
    showWarning(t('common.error_saving'), t('common.error'))
  }
}

const savePageGroups = async () => {
  try {
    const payload = { ...eventData.value, page_groups: assignedPageGroups.value }
    delete payload.event_start_date; delete payload.event_start_time; delete payload.event_end_date; delete payload.event_end_time
    await api.put(`events/${eventId}/`, payload)
  } catch (error) { reportApiError(error) }
}

const saveEventGroupPhase = async (updatedGroup) => { try { await api.put(`event-management/groups/${updatedGroup.id}/`, updatedGroup); loadGroups() } catch (err) { reportApiError(err) } }

const openModal = (type, item = null) => {
  editingId.value = item ? item.id : null
  forms[type] = item ? { ...item } : JSON.parse(JSON.stringify(defaultForms[type]))
  modals[type] = true
}

const closeModal = (type) => { modals[type] = false; editingId.value = null }

const saveEntity = async (endpoint, payload, reloadFn, modalType) => {
  try {
    if (editingId.value) await api.put(`${endpoint}/${editingId.value}/`, payload)
    else await api.post(`${endpoint}/`, payload)
    closeModal(modalType); reloadFn()
  } catch (error) { reportApiError(error) }
}

const deleteEntity = (endpoint, id, reloadFn) => { requireConfirmation(async () => { try { await api.delete(`${endpoint}/${id}/`); reloadFn() } catch (error) {
  if (error.response?.status === 400 && error.response.data?.error_code !== 'PROTECTED_ERROR') showWarning(apiErrorMessage(error), t('common.error'))
} }, { previewUrl: `${endpoint}/${id}/delete-preview/` }) }
onMounted(async () => { await loadPageGroupsAndCategories(); await loadEventBaseData(); loadGroups() })
</script>

<style scoped>
.poster-toggle { display: flex; align-items: center; gap: 8px; margin-top: var(--space-3); font-weight: normal; cursor: pointer; }
.event-detail-view { display: flex; flex-direction: column; gap: var(--space-4); }
.header-area { background: var(--surface); padding: var(--space-4) var(--space-5); border: 1px solid var(--border); border-radius: var(--radius-lg); box-shadow: var(--shadow-sm); }
.header-area h2 { margin: 0; color: var(--text); }

.media-management-grid { 
  display: grid; 
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); 
  gap: 40px; 
  width: 100%; 
}
.media-slot { 
  min-width: 0; 
}
.media-slot h4 { 
  color: var(--text); 
  border-bottom: 1px solid var(--border); 
  padding-bottom: 5px; 
  margin-bottom: 15px; 
}
.slot-content { 
  display: flex; 
  gap: 20px; 
  align-items: stretch; 
  flex-wrap: wrap; 
  min-width: 0;
}
.upload-section, .preview-section {
  flex: 1 1 200px;
  display: flex;
  flex-direction: column;
  min-width: 0;
}
</style>