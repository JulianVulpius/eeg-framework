<template>
  <div class="study-details" data-testid="study-details">
    <form v-if="can('general', 'view')" class="card" data-testid="study-general" novalidate @submit.prevent="save">
      <h2 class="block-title">{{ $t('views.events.tab_general') }}</h2>
      <fieldset :disabled="!can('general')" class="plain">
        <div class="form-row">
          <div class="form-group flex-1">
            <label for="study-name">{{ $t('common.name') }} *</label>
            <input id="study-name" v-model="form.name" type="text" class="form-control" :class="{ 'input-invalid': errors.name }" />
            <BaseInputError :message="errors.name" />
          </div>
          <div class="form-group flex-1">
            <label>{{ $t('master_data.category') }}</label>
            <BaseSearchSelect v-model="form.category" category="event" :options="categories" :disabled="!can('general')"
                              :placeholder="$t('views.events.select_category')" :nullLabel="$t('master_data.none')" :error="errors.category" />
          </div>
          <div class="form-group flex-1">
            <label>{{ $t('master_data.location') }}</label>
            <BaseSearchSelect v-model="form.location" :options="locations" :disabled="!can('general')" :placeholder="$t('common.search')"
                              :nullLabel="$t('master_data.none')" />
          </div>
        </div>
        <div class="form-row">
          <div v-for="side in SIDES" :key="side" class="form-group flex-1 date-time">
            <label>{{ $t(`views.events.${side}`) }}</label>
            <div class="flex-gap-10">
              <DateInput v-model="form[`${side}_date`]" :disabled="!can('general')"
                         :aria-label="`${$t(`views.events.${side}`)}: ${$t('common.date')}`" />
              <DateInput v-model="form[`${side}_time`]" kind="time" keep-text :hint="false" :disabled="!can('general')"
                         :aria-label="`${$t(`views.events.${side}`)}: ${$t('common.time')}`" :class="{ 'input-invalid': errors[side] }" />
            </div>
            <BaseInputError :message="errors[side]" />
          </div>
        </div>
        <div class="form-group">
          <label for="study-description">{{ $t('common.description') }}</label>
          <textarea id="study-description" v-model="form.description" class="form-control" rows="4"></textarea>
        </div>
      </fieldset>
      <SaveBar :dirty="dirty" :saving="saving" @save="save" @reset="reset" />
    </form>

    <section v-if="can('media', 'view')" class="card">
      <h2 class="block-title">{{ $t('views.events.tab_media') }}</h2>
      <p class="hint-text">{{ $t('views.events.media_desc') }}</p>
      <div class="media-management-grid">

        <div class="media-slot">
          <h4>
            {{ $t('views.events.tab_logo') }}
          </h4>
          <div class="slot-content">
            <div class="upload-section">
              <p class="muted-note">
                {{ event.logo ? ($t('views.events.replace_image')) : $t('actions.select_image') }}
              </p>
              <ImageUploadBox v-if="can('media')" :eventName="event.name" @success="(newId) => replaceImage('logo', newId)" />
            </div>

            <div class="preview-section" v-if="event.logo">
              <p class="muted-note">
                 {{ $t('views.events.tab_logo') }}
              </p>
              <ImagePreview
                :assetId="event.logo"
                :mediaCategories="mediaCategories" :canEdit="can('media')" :canDelete="can('media', 'delete')"
                @deleted="savePart({ logo: null })"
              />
            </div>
          </div>
        </div>

        <div class="media-slot">
          <h4>
            {{ $t('views.events.tab_poster') }}
          </h4>
          <div class="slot-content">
            <div class="upload-section">
              <p class="muted-note">
                {{ event.poster ? ($t('views.events.replace_image')) : $t('actions.select_image') }}
              </p>
              <ImageUploadBox v-if="can('media')" :eventName="event.name" @success="(newId) => replaceImage('poster', newId)" />
            </div>

            <div class="preview-section" v-if="event.poster">
              <p class="muted-note">
                 {{ $t('views.events.tab_poster') }}
              </p>
              <ImagePreview
                :assetId="event.poster"
                :mediaCategories="mediaCategories" :canEdit="can('media')" :canDelete="can('media', 'delete')"
                @deleted="savePart({ poster: null })"
              />
              <label class="checkbox-label poster-toggle">
                <input
                  type="checkbox"
                  :checked="!!event.show_poster_in_runner" :disabled="!can('media')"
                  @change="switchPoster($event.target)"
                />
                {{ $t('views.events.poster_in_runner') }}
              </label>
              <p class="muted-note">{{ $t('views.events.poster_in_runner_hint') }}</p>
            </div>
          </div>
        </div>

      </div>
    </section>

    <section v-if="can('gallery', 'view')" class="card">
      <h2 class="block-title">{{ $t('views.events.tab_gallery') }}</h2>
      <p class="hint-text">{{ $t('views.events.gallery_desc') }}</p>
      <EventMediaGallery :eventId="event.id" :eventName="event.name" :canEdit="can('gallery')" :canDelete="can('gallery', 'delete')" />
    </section>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import EventMediaGallery from '@/components/domain/studies/EventMediaGallery.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import DateInput from '@/components/ui/DateInput.vue'
import ImagePreview from '@/components/ui/ImagePreview.vue'
import ImageUploadBox from '@/components/ui/ImageUploadBox.vue'
import SaveBar from '@/components/ui/SaveBar.vue'
import api, { apiErrorMessage, reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { forgetErrorsOnEdit } from '@/composables/useCrud'
import { useToast } from '@/composables/useToast'
import { useDraft } from '@/composables/useUnsaved'
import { isClock, localClock, localDay, momentOf } from '@/utils/dates'

const props = defineProps({
  event: { type: Object, required: true },
  locations: { type: Array, default: () => [] },
  categories: { type: Array, default: () => [] }
})
const emit = defineEmits(['event'])

const SIDES = ['start', 'end']
const { t } = useI18n()
const auth = useAuth()
const { showToast } = useToast()
const can = (part, level = 'edit') => auth.can(`studies.${part}`, level, { event: props.event.id })

const mediaCategories = ref([])
const saving = ref(false)
const errors = reactive({ name: '', category: '', start: '', end: '' })

const read = (event) => ({
  name: event.name || '', category: event.category ?? null, location: event.location ?? null, description: event.description || '',
  start_date: localDay(event.event_start || ''), start_time: localClock(event.event_start || ''),
  end_date: localDay(event.event_end || ''), end_time: localClock(event.event_end || '')
})
const form = ref(read(props.event))
forgetErrorsOnEdit(errors, form, { start_date: 'start', start_time: 'start', end_date: 'end', end_time: 'end' })
const { dirty, keep, reset, sent, receive } = useDraft(() => form.value, { save: () => save(), apply: value => { form.value = value } })
keep()

const check = () => {
  Object.keys(errors).forEach(key => { errors[key] = '' })
  if (!form.value.name.trim()) errors.name = t('errors.required_field')
  for (const side of SIDES) {
    const [day, time] = [form.value[`${side}_date`], form.value[`${side}_time`]]
    if (time && !day) errors[side] = t('errors.time_without_date')
    else if (time && !isClock(time)) errors[side] = t('errors.invalid_time')
  }
  return !Object.values(errors).some(Boolean)
}

const save = async () => {
  if (!check()) return
  const { name, category, location, description } = form.value
  const moment = (side) => momentOf(form.value[`${side}_date`], form.value[`${side}_time`] || '00:00')
  saving.value = true
  const before = sent()
  try {
    const { data } = await api.patch(`events/${props.event.id}/`, {
      name: name.trim(), category, location, description, event_start: moment('start'), event_end: moment('end')
    }, { hideToast: true, silentErrors: true })
    receive(read(data), before)
    showToast(t('toast.updated'), 'success')
    emit('event')
  } catch (error) {
    const data = error.response?.data || {}
    if (data.category) errors.category = t('errors.category_required')
    else if (data.event_end) errors.end = [].concat(data.event_end).join(' ')
    else errors.name = apiErrorMessage(error, t('errors.save_failed'))
  } finally {
    saving.value = false
  }
}

const savePart = async (part) => {
  try {
    await api.patch(`events/${props.event.id}/`, part)
    emit('event')
    return true
  } catch (error) {
    reportApiError(error)
    return false
  }
}
const switchPoster = async (box) => {
  if (!await savePart({ show_poster_in_runner: box.checked })) box.checked = !!props.event.show_poster_in_runner
}
const replaceImage = async (field, id) => {
  const before = props.event[field]
  const isSaved = await savePart({ [field]: id })
  if (isSaved && before && before !== id) await api.delete(`media/assets/${before}/`, { hideToast: true, silentErrors: true }).catch(() => {})
}

onMounted(async () => {
  try {
    mediaCategories.value = (await api.get('category/media-asset/')).data
  } catch (error) { reportApiError(error) }
})
</script>

<style scoped>
.study-details { display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--space-4); }
.plain { border: none; margin: 0; padding: 0; min-width: 0; }
.poster-toggle { display: flex; align-items: center; gap: 8px; margin-top: var(--space-3); font-weight: normal; cursor: pointer; }
.media-management-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(320px, 100%), 1fr));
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
