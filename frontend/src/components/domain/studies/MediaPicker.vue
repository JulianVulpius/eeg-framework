<template>
  <div ref="root" class="media-picker">
    <button v-if="mayAdd" type="button" class="btn-secondary btn-sm upload" :disabled="busy" data-testid="media-upload" @click="file.click()">
      <AppIcon name="upload" /> {{ busy ? $t('common.loading') : $t(multiple ? 'media_picker.upload_many' : 'media_picker.upload') }}
    </button>
    <BaseSearchSelect v-if="!multiple" :modelValue="modelValue" :options="options" :inputId="inputId" :placeholder="$t('common.search')" required
                      @update:modelValue="$emit('update:modelValue', $event)" />
    <template v-else>
      <ol v-if="chosen.length" class="picked">
        <li v-for="(image, i) in chosen" :key="image.id">
          <img v-if="image.media_type === 'IMAGE'" :src="getAbsoluteUrl(image.file)" alt="" />
          <AppIcon v-else :name="image.media_type === 'AUDIO' ? 'music' : 'film'" :size="20" />
          <span class="picked-name">{{ image.original_filename }}</span>
          <span class="picked-tools">
            <button v-if="chosen.length > 1" type="button" class="btn-icon" :disabled="i === 0"
                    :aria-label="$t('views.components.gallery_up', { name: image.original_filename })" @click="move(i, -1)">
              <AppIcon name="arrowUp" />
            </button>
            <button v-if="chosen.length > 1" type="button" class="btn-icon" :disabled="i === chosen.length - 1"
                    :aria-label="$t('views.components.gallery_down', { name: image.original_filename })" @click="move(i, 1)">
              <AppIcon name="arrowDown" />
            </button>
            <button type="button" class="btn-icon" :aria-label="$t('views.components.gallery_remove', { name: image.original_filename })"
                    @click="change(chosenIds.filter(id => id !== image.id))">
              <AppIcon name="x" />
            </button>
          </span>
        </li>
      </ol>
      <BaseSearchSelect v-if="free.length || !chosen.length" :key="modelValue.length" :modelValue="null" :options="free" :inputId="inputId"
                        :placeholder="$t(chosen.length ? 'views.components.gallery_add' : 'common.search')" required @update:modelValue="pick" />
    </template>
    <input ref="file" type="file" class="sr-only" tabindex="-1" aria-hidden="true" :accept="kinds.map(kind => ACCEPT[kind]).join(',')" :multiple="multiple"
           data-testid="media-file" @change="upload" />
    <BaseInputError :message="problem" />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import api, { apiErrorMessage, reportApiError } from '@/services/api'
import { useFormatters } from '@/composables/useFormatters'
import { mediaTypeOf } from '@/utils/files/media'
import { tellChange } from '@/utils/ui/tellChange'
import { withSwapped } from '@/utils/values'

const ACCEPT = { IMAGE: 'image/*', AUDIO: 'audio/*', VIDEO: 'video/*', DOCUMENT: '.pdf,.doc,.docx,.odt,.txt,application/pdf' }

const props = defineProps({
  modelValue: { type: [Number, Array], default: null },
  kinds: { type: Array, required: true },
  multiple: { type: Boolean, default: false },
  mixed: { type: Boolean, default: false },
  inputId: { type: String, default: '' }
})
const emit = defineEmits(['update:modelValue', 'loaded'])

const { t } = useI18n()
const { getAbsoluteUrl } = useFormatters()
const assets = ref([])
const busy = ref(false)
const problem = ref('')
const file = ref(null)

const known = computed(() => assets.value.filter(asset => props.kinds.includes(asset.media_type)))
const labelOf = (asset) =>
  props.kinds.length > 1 ? `${asset.original_filename} (${t(`media_picker.types.${asset.media_type}`)})` : asset.original_filename
const options = computed(() => known.value.map(asset => ({ id: asset.id, name: labelOf(asset) })))
const assetOf = (id) => known.value.find(asset => asset.id === id)
const chosen = computed(() => (props.multiple ? props.modelValue.map(assetOf).filter(Boolean) : []))
const chosenIds = computed(() => chosen.value.map(asset => asset.id))
const isGallery = computed(() => props.multiple && !props.mixed)
const mayAdd = computed(() => !isGallery.value || chosen.value.every(asset => asset.media_type === 'IMAGE'))
const free = computed(() =>
  (mayAdd.value ? known.value : [])
    .filter((asset) => !props.modelValue.includes(asset.id) && (!isGallery.value || !chosen.value.length || asset.media_type === 'IMAGE'))
    .map((asset) => ({ id: asset.id, name: labelOf(asset) }))
)

const pick = (id) => { if (id) emit('update:modelValue', [...props.modelValue, id]) }
const root = ref(null)
const change = (ids) => {
  emit('update:modelValue', ids)
  tellChange(root.value)
}
const move = (at, step) => change(withSwapped(chosenIds.value, at, step))

const upload = async (event) => {
  const files = [...event.target.files]
  event.target.value = ''
  problem.value = ''
  const kindOf = (entry) => mediaTypeOf(entry) || 'DOCUMENT'
  if (files.some(entry => !props.kinds.includes(kindOf(entry)))) {
    problem.value = t('media_picker.wrong_type')
    return
  }
  if (isGallery.value && files.length + chosen.value.length > 1 && files.some(entry => kindOf(entry) !== 'IMAGE')) {
    problem.value = t('media_picker.several_only_images')
    return
  }
  busy.value = true
  const created = []
  try {
    for (const entry of files) {
      const form = new FormData()
      form.append('file', entry)
      form.append('media_type', kindOf(entry))
      form.append('original_filename', entry.name)
      const { data } = await api.post('media/assets/', form, {
        headers: { 'Content-Type': 'multipart/form-data' }, hideToast: true, silentErrors: true, timeout: 0
      })
      created.push(data)
    }
  } catch (error) {
    problem.value = apiErrorMessage(error, t('errors.save_failed'))
  } finally {
    busy.value = false
  }
  if (!created.length) return
  assets.value = [...created, ...assets.value]
  emit('loaded', assets.value)
  emit('update:modelValue', props.multiple ? [...props.modelValue, ...created.map(asset => asset.id)] : created[0].id)
}

onMounted(async () => {
  try {
    assets.value = (await api.get('media/assets/', { params: { media_type: props.kinds.join(',') } })).data
    emit('loaded', assets.value)
  } catch (error) { reportApiError(error) }
})
</script>

<style scoped>
.upload { margin-bottom: var(--space-2); }
.picked { list-style: none; margin: 0 0 var(--space-3); padding: 0; display: flex; flex-direction: column; gap: 6px; max-height: 260px;
  overflow-y: auto; }
.picked li { display: flex; align-items: center; gap: var(--space-2); padding: 4px 6px; border: 1px solid var(--border); border-radius: var(--radius);
  background: var(--surface-2); }
.picked img { width: 48px; height: 36px; object-fit: cover; border-radius: var(--radius-sm); background: var(--surface-3); }
.picked-name { flex: 1; font-size: var(--fs-sm); word-break: break-all; }
.picked-tools { display: flex; gap: 2px; }
</style>
