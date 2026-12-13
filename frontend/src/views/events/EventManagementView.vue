<template>
  <div class="event-manager">
    <CrudHeader 
      :title="$t('nav.events')" 
      @add="crud.openAddDialog(resetForm)"
    >
      <MetadataHeaderActions :meta="meta" />
    </CrudHeader>

    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <th class="col-12">
              <ColumnHeaderFilter :title="$t('common.name')" v-model="columnFilters.name" :placeholder="$t('common.search')" />
            </th>
            <th class="col-12">
              <ColumnHeaderDateFilter :title="$t('views.events.start')" v-model="columnFilters.event_start" />
            </th>
            <th class="col-12">
              <ColumnHeaderDateFilter :title="$t('views.events.end')" v-model="columnFilters.event_end" />
            </th>
            <th class="col-12">
              <ColumnHeaderFilter :title="$t('nav.locations')" v-model="columnFilters.location" :placeholder="$t('common.search')" />
            </th>
            <th class="col-15">
              <ColumnHeaderMultiFilter 
                :title="$t('views.events.session_locations')"
                v-model="columnFilters.session_locations"
                :options="locations"
                :placeholder="$t('common.search')"
                :filterTitle="$t('views.events.session_locations')"
              />
            </th>
            <th class="col-12">
              <ColumnHeaderFilter :title="$t('master_data.category')" v-model="columnFilters.category" :placeholder="$t('common.search')" />
            </th>
            <th v-if="showCreator" class="col-12">
              <ColumnHeaderFilter :title="$t('common.creator')" v-model="columnFilters.creator" :placeholder="$t('common.search')" />
            </th>
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="visibleItems.length === 0">
            <td :colspan="(crud.showIdColumn.value ? 9 : 8) - (showCreator ? 0 : 1)" class="empty-state">{{ $t('common.no_data') }}</td>
          </tr>
          <tr v-for="item in visibleItems" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><strong>{{ item.name }}</strong> <span v-if="item.is_practice" class="badge badge-neutral" :title="$t('tour.practice_badge_title')">{{ $t('tour.practice_badge') }}</span></td>
            <td class="nowrap">{{ formatDisplayDate(item.event_start) }}</td>
            <td class="nowrap">{{ formatDisplayDate(item.event_end) }}</td>
            <td>{{ getLocationName(item.location) }}</td>
            <td>{{ getSessionLocationsText(item) }}</td>
            <td><span v-if="item.category" class="badge category-badge">{{ getCategoryName(item.category) }}</span><span v-else class="text-faint">-</span></td>
            <td v-if="showCreator">{{ item.creator || '-' }}</td>
            <td class="actions-cell">
              <TableActionButtons
                :scope="{ event: item.id }"
                :table-supports-metadata="meta.tableSupportsMetadata.value"
                :has-metadata="!!meta.presence.value[item.id]"
                :missing-forms="meta.missing.value[item.id] || []"
                @view-metadata="meta.openView(item)"
                @edit-metadata="meta.openEdit(item)" 
                :item="item"
                :show-copy="canCopyStudies && !item.is_practice"
                @edit="router.push(`/events/${item.id}`)"
                @copy="openCopy(item)"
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
      @close="closeManagerDialog"
      customClass="large-modal"
    >
      <form @submit.prevent="saveRecord">
        <div class="form-row form-columns">
          <div class="form-group flex-1">
            <label>{{ $t('common.name') }} *</label>
            <input type="text" v-model="formData.name" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.name }" />
            <BaseInputError :message="crud.fieldErrors.value.name" />
          </div>
          <div class="form-group flex-1">
            <label>{{ $t('master_data.category') }}</label>
            <BaseSearchSelect v-model="formData.category" category :options="categories" :placeholder="$t('views.events.select_category')" :nullLabel="$t('master_data.none')" :error="crud.fieldErrors.value.category" />
          </div>
        </div>

        <div class="form-group" style="margin-bottom: 1rem;">
          <label>{{ $t('nav.locations') }}</label>
          <BaseSearchSelect v-model="formData.location" :options="locations" :placeholder="$t('common.search')" :nullLabel="$t('master_data.none')" />
        </div>

        <div class="form-row" style="display: flex; gap: 1rem; margin-bottom: 1.5rem;">
          <div class="form-group flex-1 date-time">
            <label>{{ $t('views.events.start') }}</label>
            <div class="flex-gap-10">
              <input type="date" v-model="formData.event_start" :aria-label="`${$t('views.events.start')} – ${$t('common.date')}`" class="form-control" />
              <input 
                v-if="formData.event_start" 
                type="time" 
                v-model="formData.event_start_time" :aria-label="`${$t('views.events.start')} – ${$t('common.time')}`" 
                class="form-control max-w-130" 
                :title="$t('common.time_optional')"
                :class="{ 'input-invalid': timeErrors.start_time || crud.fieldErrors.value.event_start_time }"
                @focus="initializeTimeField(formData, 'event_start_time')"
                @blur="validateTimeField(formData.event_start_time, 'start_time', $t('errors.invalid_time', 'Enter valid time'))"
              />
            </div>
            <BaseInputError :message="timeErrors.start_time || crud.fieldErrors.value.event_start_time" />
          </div>
          <div class="form-group flex-1 date-time">
            <label>{{ $t('views.events.end') }}</label>
            <div class="flex-gap-10">
              <input type="date" v-model="formData.event_end" :aria-label="`${$t('views.events.end')} – ${$t('common.date')}`" class="form-control" />
              <input 
                v-if="formData.event_end" 
                type="time" 
                v-model="formData.event_end_time" :aria-label="`${$t('views.events.end')} – ${$t('common.time')}`" 
                class="form-control max-w-130" 
                :title="$t('common.time_optional')"
                :class="{ 'input-invalid': timeErrors.end_time || crud.fieldErrors.value.event_end_time }"
                @focus="initializeTimeField(formData, 'event_end_time')"
                @blur="validateTimeField(formData.event_end_time, 'end_time', $t('errors.invalid_time', 'Enter valid time'))"
              />
            </div>
            <BaseInputError :message="timeErrors.end_time || crud.fieldErrors.value.event_end_time" />
          </div>
        </div>

        <div class="form-group mb-1-5rem">
          <label>{{ $t('common.description') }}</label>
          <textarea v-model="formData.description" rows="2" class="form-control"></textarea>
        </div>

        <div class="modal-actions mt-2rem">
          <button type="button" class="btn-secondary" @click="closeManagerDialog">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary">{{ $t('actions.save') }}</button>
        </div>
      </form>
    </BaseModal>

    <MetadataModals :meta="meta" />

    <BaseModal :isOpen="!!copyState.source" :title="$t('copies.study_title', { name: copyState.source?.name || '' })"
               :errorMessage="copyState.error" @close="copyState.source = null">
      <form @submit.prevent="copyStudy">
        <div class="form-group">
          <label for="copy-study-name">{{ $t('copies.study_name') }}</label>
          <input id="copy-study-name" v-model.trim="copyState.name" type="text" class="form-control" maxlength="150" required />
        </div>
        <p class="hint">{{ $t('copies.study_included') }}</p>
        <p class="hint">{{ $t('copies.study_excluded') }}</p>
      </form>
      <template #actions>
        <button type="button" class="btn-secondary" @click="copyState.source = null">{{ $t('actions.cancel') }}</button>
        <button type="button" class="btn-primary" :disabled="copyState.busy || !copyState.name" @click="copyStudy">
          {{ $t('copies.study_confirm') }}
        </button>
      </template>
    </BaseModal>
  </div>
</template>

<script setup>
import { hasSeveralCreators } from '@/utils/creators'
import { ref, reactive, onMounted, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import api, { apiErrorMessage, reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useToast } from '@/composables/useToast'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useTimeInput } from '@/composables/useTimeInput'

import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'

import ColumnHeaderFilter from '@/components/table/ColumnHeaderFilter.vue'
import ColumnHeaderDateFilter from '@/components/table/ColumnHeaderDateFilter.vue'
import ColumnHeaderMultiFilter from '@/components/table/ColumnHeaderMultiFilter.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import MetadataHeaderActions from '@/components/domain/metadata/MetadataHeaderActions.vue'
import MetadataModals from '@/components/domain/metadata/MetadataModals.vue'
import { useManualMetadata } from '@/composables/useManualMetadata'
import { useFormatters } from '@/composables/useFormatters'

const { t } = useI18n()
const { formatDate, formatDay } = useFormatters()
const crud = useCrud()
const router = useRouter()
const { requireConfirmation } = useGlobalModal()
const { initializeTime, validateTime, buildApiPayload } = useTimeInput()

const items = ref([])
const showCreator = computed(() => hasSeveralCreators(items.value))
const categories = ref([])
const locations = ref([]) 

const auth = useAuth()
const { showToast } = useToast()
const canCopyStudies = computed(() => auth.can('studies', 'edit'))
const copyState = reactive({ source: null, name: '', busy: false, error: '' })
const openCopy = (item) => {
  copyState.name = t('copies.default_name', { name: item.name }).slice(0, 150)
  copyState.error = ''
  copyState.source = item
}
const copyStudy = async () => {
  if (copyState.busy || !copyState.name || !copyState.source) return
  copyState.busy = true
  copyState.error = ''
  try {
    const response = await api.post(`events/${copyState.source.id}/copy/`, { name: copyState.name }, { hideToast: true })
    copyState.source = null
    showToast(t('copies.done', { name: response.data.name }), 'success')
    router.push(`/events/${response.data.id}`)
  } catch (error) {
    if (error.response?.status === 400) {
      copyState.error = error.response.data?.error_code === 'NAME_EXISTS'
        ? t('copies.study_name_exists')
        : apiErrorMessage(error, t('errors.save_failed'))
    }
    else console.error(error)
  } finally {
    copyState.busy = false
  }
}

const columnFilters = ref({
  name: '', event_start: '', event_end: '', location: '', category: '', creator: '', session_locations: []
})

const timeErrors = reactive({
  start_time: '',
  end_time: ''
})

const initializeTimeField = (dataObj, key) => {
  const tempRef = ref(dataObj[key])
  initializeTime(tempRef, '00:00')
  dataObj[key] = tempRef.value
}

const validateTimeField = (val, key, errorMsg) => {
  timeErrors[key] = ''
  if (!val) return true
  
  const isValid = validateTime(val, errorMsg)
  if (!isValid) {
    timeErrors[key] = errorMsg
  }
  return isValid
}

const getLocationName = (id) => {
  if (!id) return '-'
  const loc = locations.value.find(l => l.id === id)
  return loc ? loc.name : id
}

const getCategoryName = (id) => {
  if (!id) return '-'
  const cat = categories.value.find(c => c.id === id)
  return cat ? cat.name : id
}

const getSessionLocationsText = (item) => {
  if (!item.session_locations || item.session_locations.length === 0) return '-'
  return item.session_locations.map(id => getLocationName(id)).filter(name => name !== '-').join(', ')
}

const filteredItems = computed(() => {
  return items.value.filter(item => {
    if (columnFilters.value.name && !item.name.toLowerCase().includes(columnFilters.value.name.toLowerCase())) return false
    if (columnFilters.value.event_start && (!item.event_start || !item.event_start.startsWith(columnFilters.value.event_start))) return false
    if (columnFilters.value.event_end && (!item.event_end || !item.event_end.startsWith(columnFilters.value.event_end))) return false
    if (columnFilters.value.location) {
      const locName = getLocationName(item.location).toLowerCase()
      if (!locName.includes(columnFilters.value.location.toLowerCase())) return false
    }
    if (columnFilters.value.category) {
      const catName = getCategoryName(item.category).toLowerCase()
      if (!catName.includes(columnFilters.value.category.toLowerCase())) return false
    }
    if (columnFilters.value.creator) {
      const creatorName = item.creator ? item.creator.toLowerCase() : ''
      if (!creatorName.includes(columnFilters.value.creator.toLowerCase())) return false
    }
    if (columnFilters.value.session_locations && columnFilters.value.session_locations.length > 0) {
      const itemLocs = item.session_locations || []
      const hasAll = columnFilters.value.session_locations.every(selectedId => itemLocs.includes(selectedId))
      if (!hasAll) return false
    }
    return true
  })
})

const meta = useManualMetadata('event', items)
const visibleItems = computed(() => meta.applyFilter(filteredItems.value))

const formData = ref({
  name: '', category: null, description: '', location: null,
  event_start: '', event_start_time: '', event_end: '', event_end_time: ''
})

const extractTimePartForTable = (isoString) => {
  if (!isoString || !isoString.includes('T')) return ''
  const d = new Date(isoString)
  return String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0')
}

const formatDisplayDate = (isoString) => {
  if (!isoString) return '-'
  return extractTimePartForTable(isoString) === '00:00' ? formatDay(new Date(isoString)) : formatDate(isoString)
}

const resetForm = () => {
  formData.value = { 
    name: '', category: null, description: '', location: null,
    event_start: '', event_start_time: '', event_end: '', event_end_time: ''
  }
  timeErrors.start_time = ''
  timeErrors.end_time = ''
}

const closeManagerDialog = () => {
  timeErrors.start_time = ''
  timeErrors.end_time = ''
  crud.closeDialog()
}

const loadData = async () => {
  try {
    const [eventsRes, catRes, locRes] = await Promise.all([
      api.get('events/'), 
      api.get('category/event/'), 
      api.get('locations/')
    ])
    items.value = eventsRes.data
    categories.value = catRes.data
    locations.value = locRes.data
  } catch (error) { reportApiError(error) }
}

const saveRecord = async () => {
  crud.clearErrors()
  let hasError = false

  if (!formData.value.name) { 
    crud.fieldErrors.value.name = t('errors.required_field')
    hasError = true 
  }

  if (formData.value.event_start_time && !validateTimeField(formData.value.event_start_time, 'start_time', t('errors.invalid_time', 'Enter valid time'))) {
    hasError = true
  }
  if (formData.value.event_end_time && !validateTimeField(formData.value.event_end_time, 'end_time', t('errors.invalid_time', 'Enter valid time'))) {
    hasError = true
  }

  if (hasError) return

  const payload = { ...formData.value }
  
  if (payload.event_start) {
    const time = payload.event_start_time || '00:00'
    payload.event_start = buildApiPayload(payload.event_start, time) 
  } else {
    payload.event_start = null
  }

  if (payload.event_end) {
    const time = payload.event_end_time || '00:00'
    payload.event_end = buildApiPayload(payload.event_end, time) 
  } else {
    payload.event_end = null
  }
  
  delete payload.event_start_time
  delete payload.event_end_time

  try {
    if (crud.isEditing.value) {
      await api.put(`events/${crud.editingId.value}/`, payload)
      closeManagerDialog()
      loadData()
    } else {
      const res = await api.post('events/', payload)
      closeManagerDialog()
      router.push(`/events/${res.data.id}`)
    }
  } catch (error) {
    crud.handleFormError(error, t)
  }
}

const confirmAndDelete = (id) => {
  requireConfirmation(async () => {
    try {
      await api.delete(`events/${id}/`)
      loadData()
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `events/${id}/delete-preview/` })
}

onMounted(() => {
  loadData()
  meta.init()
})
</script>

<style scoped>
.inline-flex { display: flex; align-items: center; gap: 8px; margin-top: 15px; margin-bottom: 15px; }
.inline-flex input { margin: 0; width: auto; cursor: pointer; height: 18px; width: 18px; }
.inline-flex label { margin: 0; font-weight: 600; cursor: pointer; color: var(--text); }
</style>