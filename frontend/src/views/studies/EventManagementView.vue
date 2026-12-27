<template>
  <div class="event-manager">
    <CrudHeader :title="$t('nav.events')" @add="openNew">
      <MetadataHeaderActions :meta="records.meta" />
    </CrudHeader>

    <RecordTable :records="records" :actions="actionsOf" @edit="open" @copy="openCopy">
      <template #columns>
        <SortHeader class="col-12" :list="list" column="name" :title="$t('common.name')" />
        <SortHeader v-if="list.has('event_start')" class="col-12" :list="list" column="event_start" :title="$t('views.events.start')" />
        <SortHeader v-if="list.has('event_end')" class="col-12" :list="list" column="event_end" :title="$t('views.events.end')" />
        <SortHeader v-if="list.has('location')" class="col-12" :list="list" column="location" :title="$t('master_data.location')" />
        <SortHeader v-if="list.has('session_locations')" class="col-15 col-extra" :list="list" column="session_locations"
                    :title="$t('views.events.session_locations')" />
        <SortHeader v-if="list.has('category')" class="col-12" :list="list" column="category" :title="$t('master_data.category')" />
        <SortHeader v-if="showCreator" class="col-12" :list="list" column="creator" :title="$t('common.creator')" />
      </template>
      <template #cells="{ item }">
        <td>
          <router-link :to="`/events/${item.id}`" class="name-link">{{ item.name }}</router-link>
          <span v-if="item.is_practice" class="badge badge-neutral practice-mark" :title="$t('tour.practice_badge_title')">
            {{ $t('tour.practice_badge') }}
          </span>
        </td>
        <td v-if="list.has('event_start')" class="nowrap">{{ dateLabel(item.event_start) }}</td>
        <td v-if="list.has('event_end')" class="nowrap">{{ dateLabel(item.event_end) }}</td>
        <td v-if="list.has('location')">{{ locationName(item.location) }}</td>
        <td v-if="list.has('session_locations')" class="col-extra">{{ sessionLocations(item) || '-' }}</td>
        <td v-if="list.has('category')"><CategoryBadge :name="categoryName(item)" /></td>
        <td v-if="showCreator">{{ item.creator || '-' }}</td>
      </template>
    </RecordTable>

    <RecordDialog :crud="crud" wide @save="save">
      <div class="form-row">
        <TextField v-model="form.name" class="flex-1" :label="$t('common.name')" required :error="crud.fieldErrors.value.name" />
        <div class="form-group flex-1">
          <label>{{ $t('master_data.category') }}</label>
          <BaseSearchSelect v-model="form.category" category="event" :options="categories" :placeholder="$t('views.events.select_category')"
                            :nullLabel="$t('master_data.none')" :error="crud.fieldErrors.value.category" />
        </div>
      </div>
      <div class="form-group">
        <label>{{ $t('nav.locations') }}</label>
        <BaseSearchSelect v-model="form.location" :options="locations" :placeholder="$t('common.search')" :nullLabel="$t('master_data.none')" />
      </div>
      <div class="form-row">
        <div v-for="side in SIDES" :key="side" class="form-group flex-1 date-time">
          <label>{{ $t(`views.events.${side}`) }}</label>
          <div class="flex-gap-10">
            <DateInput v-model="form[`${side}_date`]" :aria-label="`${$t(`views.events.${side}`)}: ${$t('common.date')}`" />
            <DateInput v-if="form[`${side}_date`]" v-model="form[`${side}_time`]" kind="time" keep-text :hint="false"
                       :aria-label="`${$t(`views.events.${side}`)}: ${$t('common.time')}`" :title="$t('common.time_optional')"
                       :class="{ 'input-invalid': crud.fieldErrors.value[`event_${side}`] }" @blur="checkTime(side)" />
          </div>
          <BaseInputError :message="crud.fieldErrors.value[`event_${side}`]" />
        </div>
      </div>
      <TextField v-model="form.description" rows="2" :label="$t('common.description')" />
    </RecordDialog>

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
import { computed, reactive } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import DateInput from '@/components/ui/DateInput.vue'
import RecordDialog from '@/components/ui/RecordDialog.vue'
import TextField from '@/components/ui/TextField.vue'
import CategoryBadge from '@/components/table/CategoryBadge.vue'
import RecordTable from '@/components/table/RecordTable.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import MetadataHeaderActions from '@/components/domain/forms/MetadataHeaderActions.vue'
import api, { apiErrorMessage } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useFormatters } from '@/composables/useFormatters'
import { useRecordForm } from '@/composables/useRecordForm'
import { useRecords } from '@/composables/useRecords'
import { useToast } from '@/composables/useToast'
import { isClock, localClock, momentOf } from '@/utils/dates'
import { nameById } from '@/utils/ui/recordNames'

const SIDES = ['start', 'end']

const { t } = useI18n()
const router = useRouter()
const auth = useAuth()
const { showToast } = useToast()
const { formatDate, formatDay } = useFormatters()

const records = useRecords({
  endpoint: 'events',
  related: { categories: 'category/event', locations: 'locations' },
  metadata: 'event',
  columns: {
    name: item => item.name,
    event_start: item => item.event_start,
    event_end: item => item.event_end,
    location: item => item.location && locationName(item.location),
    session_locations: item => sessionLocations(item),
    category: item => categoryName(item),
    creator: item => item.creator
  },
  facets: { category: 'master_data.category' }
})
const { categories, locations, list, showCreator } = records

const categoryName = (item) => item.category && nameById(categories.value, item.category)
const locationName = (id) => nameById(locations.value, id, id || '-')
const sessionLocations = (item) => (item.session_locations || []).map(locationName).join(', ')
const dateLabel = (moment) => {
  if (!moment) return '-'
  return localClock(moment) === '00:00' ? formatDay(new Date(moment)) : formatDate(moment)
}

const open = (study, query = {}) => router.push({ path: `/events/${study.id}`, query })
const canCopyStudies = computed(() => auth.can('studies', 'edit'))
const actionsOf = (item) => ({ scope: { event: item.id }, showCopy: canCopyStudies.value && !item.is_practice })

const momentAt = (study, side) => momentOf(study[`${side}_date`], study[`${side}_time`] || '00:00')
const timeError = (study, side) => {
  const time = study[`${side}_date`] && study[`${side}_time`]
  return time && !isClock(time) ? t('errors.invalid_time') : ''
}
const { crud, form, openNew, save } = useRecordForm({
  endpoint: 'events',
  empty: () => ({ name: '', category: null, description: '', location: null, start_date: '', start_time: '', end_date: '', end_time: '' }),
  errorNames: { start_date: 'event_start', start_time: 'event_start', end_date: 'event_end', end_time: 'event_end' },
  check: (study, errors) => {
    for (const side of SIDES) if (timeError(study, side)) errors[`event_${side}`] = timeError(study, side)
  },
  toPayload: (study) => ({
    name: study.name, category: study.category, description: study.description, location: study.location,
    event_start: momentAt(study, 'start'), event_end: momentAt(study, 'end')
  }),
  onSaved: study => open(study, { tab: 'design' })
})
const checkTime = (side) => { crud.fieldErrors.value[`event_${side}`] = timeError(form.value, side) }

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
    const { data } = await api.post(`events/${copyState.source.id}/copy/`, { name: copyState.name }, { hideToast: true })
    copyState.source = null
    showToast(t('copies.done', { name: data.name }), 'success')
    open(data, { tab: 'design' })
  } catch (error) {
    const { status, data } = error.response || {}
    if (status !== 400) console.error(error)
    else copyState.error = data?.error_code === 'NAME_EXISTS' ? t('copies.study_name_exists') : apiErrorMessage(error, t('errors.save_failed'))
  } finally {
    copyState.busy = false
  }
}
</script>

<style scoped>
.practice-mark { margin-left: 4px; }
</style>
