<template>
  <div class="event-manager">
    <CrudHeader 
      :title="$t('nav.events')" 
      @add="crud.openAddDialog(resetForm)"
    >
      <MetadataHeaderActions :meta="meta" />
    </CrudHeader>

    <ListBar :list="list" />
    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <SortHeader class="col-12" :list="list" column="name" :title="$t('common.name')" />
            <SortHeader v-if="list.has('event_start')" class="col-12" :list="list" column="event_start" :title="$t('views.events.start')" />
            <SortHeader v-if="list.has('event_end')" class="col-12" :list="list" column="event_end" :title="$t('views.events.end')" />
            <SortHeader v-if="list.has('location')" class="col-12" :list="list" column="location" :title="$t('master_data.location')" />
            <SortHeader v-if="list.has('session_locations')" class="col-15 col-extra" :list="list" column="session_locations" :title="$t('views.events.session_locations')" />
            <SortHeader v-if="list.has('category')" class="col-12" :list="list" column="category" :title="$t('master_data.category')" />
            <SortHeader v-if="showCreator" class="col-12" :list="list" column="creator" :title="$t('common.creator')" />
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in list.rows.value" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><router-link :to="`/events/${item.id}`" class="name-link">{{ item.name }}</router-link> <span v-if="item.is_practice" class="badge badge-neutral" :title="$t('tour.practice_badge_title')">{{ $t('tour.practice_badge') }}</span></td>
            <td v-if="list.has('event_start')" class="nowrap">{{ formatDisplayDate(item.event_start) }}</td>
            <td v-if="list.has('event_end')" class="nowrap">{{ formatDisplayDate(item.event_end) }}</td>
            <td v-if="list.has('location')">{{ getLocationName(item.location) }}</td>
            <td v-if="list.has('session_locations')" class="col-extra">{{ getSessionLocationsText(item) }}</td>
            <td v-if="list.has('category')"><span v-if="item.category" class="badge category-badge">{{ getCategoryName(item.category) }}</span><span v-else class="text-faint">-</span></td>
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
          <ListEnd :list="list" />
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
            <BaseSearchSelect v-model="formData.category" category="event" :options="categories" :placeholder="$t('views.events.select_category')" :nullLabel="$t('master_data.none')" :error="crud.fieldErrors.value.category" />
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
              <DateInput v-model="formData.event_start" :aria-label="`${$t('views.events.start')} – ${$t('common.date')}`" />
              <DateInput
                v-if="formData.event_start" 
                kind="time" keep-text :hint="false"
                v-model="formData.event_start_time" :aria-label="`${$t('views.events.start')} – ${$t('common.time')}`" 
                :title="$t('common.time_optional')"
                :class="{ 'input-invalid': timeErrors.start_time || crud.fieldErrors.value.event_start_time }"
                @blur="validateTimeField(formData.event_start_time, 'start_time', $t('errors.invalid_time', 'Enter valid time'))"
              />
            </div>
            <BaseInputError :message="timeErrors.start_time || crud.fieldErrors.value.event_start_time" />
          </div>
          <div class="form-group flex-1 date-time">
            <label>{{ $t('views.events.end') }}</label>
            <div class="flex-gap-10">
              <DateInput v-model="formData.event_end" :aria-label="`${$t('views.events.end')} – ${$t('common.date')}`" />
              <DateInput
                v-if="formData.event_end" 
                kind="time" keep-text :hint="false"
                v-model="formData.event_end_time" :aria-label="`${$t('views.events.end')} – ${$t('common.time')}`" 
                :title="$t('common.time_optional')"
                :class="{ 'input-invalid': timeErrors.end_time || crud.fieldErrors.value.event_end_time }"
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
import DateInput from '@/components/ui/DateInput.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'

import ListBar from '@/components/table/ListBar.vue'
import ListEnd from '@/components/table/ListEnd.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import { useList } from '@/composables/useList'
import MetadataHeaderActions from '@/components/domain/metadata/MetadataHeaderActions.vue'
import MetadataModals from '@/components/domain/metadata/MetadataModals.vue'
import { useManualMetadata } from '@/composables/useManualMetadata'
import { useFormatters } from '@/composables/useFormatters'

const { t } = useI18n()
const { formatDate, formatDay } = useFormatters()
const crud = useCrud()
const router = useRouter()
const { requireConfirmation } = useGlobalModal()
const { validateTime, buildApiPayload } = useTimeInput()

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
    router.push(`/events/${response.data.id}?tab=design`)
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

const timeErrors = reactive({
  start_time: '',
  end_time: ''
})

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

const meta = useManualMetadata('event', items)
const list = useList(computed(() => meta.applyFilter(items.value)), {
  columns: {
    name: item => item.name,
    event_start: item => item.event_start,
    event_end: item => item.event_end,
    location: item => item.location ? getLocationName(item.location) : null,
    session_locations: item => (item.session_locations || []).length ? getSessionLocationsText(item) : null,
    category: item => item.category ? getCategoryName(item.category) : null,
    creator: item => item.creator
  },
  facets: { category: 'master_data.category' },
  narrowed: () => meta.filterState.value.isActive || meta.onlyIncomplete.value
})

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
      router.push(`/events/${res.data.id}?tab=design`)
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