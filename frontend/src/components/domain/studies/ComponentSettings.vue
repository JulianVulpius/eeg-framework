<template>
  <div class="component-settings" :data-kind="kind">
    <template v-if="kind === 'TEXT_BLOCK'">
      <span class="config-title">{{ $t('views.components.text_content') }} *</span>
      <div class="editor">
        <QuillEditor :content="startText" contentType="html" theme="snow" @update:content="set({ text: $event })" @ready="onEditorReady" />
      </div>
      <BaseInputError :message="error" />
      <small class="hint-text">{{ $t('views.components.text_auto_hint') }}</small>
      <details class="text-preview">
        <summary>{{ $t('views.components.text_preview') }}</summary>
        <StandardTextBlock :parameters="{ text: modelValue.text }" />
      </details>
    </template>

    <template v-else-if="kind === 'METADATA_FORM'">
      <label for="component-form" class="config-title">{{ $t('views.components.select_metadata_group') }} *</label>
      <BaseSearchSelect
        :modelValue="modelValue.metadata_group_id" inputId="component-form" :error="error" :options="forms"
        :placeholder="$t('views.components.search_form')" required
        :creator="auth.can('metadata', 'edit') ? createForm : null" @update:modelValue="set({ metadata_group_id: $event })"
      />
      <small v-if="freshForm || auth.can('metadata', 'edit')" class="hint-text">{{ $t(freshForm ? 'views.components.form_is_empty' : 'views.components.metadata_auto_hint') }}</small>
      <label class="config-check">
        <input type="checkbox" :checked="modelValue.show_title" @change="set({ show_title: $event.target.checked })" />
        {{ $t('views.components.show_component_title') }}
      </label>
      <label class="config-check">
        <input type="checkbox" :checked="modelValue.scale_matrix" @change="set({ scale_matrix: $event.target.checked })" />
        {{ $t('views.components.scale_matrix') }}
      </label>
      <small class="hint-text">{{ $t('views.components.scale_matrix_hint') }}</small>
    </template>

    <template v-else-if="kind === 'PRESENTATION'">
      <div class="form-group">
        <label for="component-playlist" class="config-title">{{ $t('views.components.presentation_playlist') }}</label>
        <BaseSearchSelect :modelValue="modelValue.playlist" inputId="component-playlist" :error="error" :options="playlists" required
                          @update:modelValue="set({ playlist: $event })" />
        <small v-if="loaded && !playlists.length" class="hint-text">{{ $t('views.components.presentation_no_playlist') }}</small>
      </div>
      <div class="form-group">
        <label for="component-markers">{{ $t('views.components.presentation_markers') }}</label>
        <BaseSearchSelect :modelValue="modelValue.trigger_group" inputId="component-markers" :options="triggerGroups"
                          :placeholder="$t('views.components.presentation_markers_none')"
                          :nullLabel="$t('views.components.presentation_markers_none')" @update:modelValue="set({ trigger_group: $event })" />
      </div>
      <div class="form-group">
        <button ref="flowButton" type="button" class="btn-secondary btn-sm" data-testid="component-flow" @click="flowOpen = true">
          <AppIcon name="sliders" /> {{ $t('presentation_flow.title') }}
        </button>
        <small class="hint-text flow-state" data-testid="component-flow-state">
          {{ modelValue.flow ? $t('presentation_flow.is_set', { summary: flowSummary(modelValue.flow, $t) }) : $t('presentation_flow.is_open') }}
        </small>
      </div>
      <Teleport to="body">
        <FlowDialog v-if="flowOpen" :flow="modelValue.flow" :shortest="shortestDuration(shownStimuli)" @close="flowOpen = false" @save="saveFlow" />
      </Teleport>
      <label class="config-check">
        <input type="checkbox" :checked="modelValue.required" @change="set({ required: $event.target.checked })" />
        {{ $t('views.components.presentation_required') }}
      </label>
      <small class="hint-text">{{ $t('views.components.presentation_hint') }}</small>
    </template>

    <template v-else-if="kind === 'MEDIA'">
      <label for="component-media" class="config-title">{{ $t('views.components.media_title') }} *</label>
      <MediaPicker :modelValue="modelValue.media_asset_ids" :kinds="['IMAGE', 'AUDIO', 'VIDEO']" multiple inputId="component-media"
                   @loaded="assets = $event" @update:modelValue="set({ media_asset_ids: $event })" />
      <BaseInputError :message="error" />
      <div class="form-group spaced">
        <label for="component-caption">{{ $t('views.components.media_caption') }}</label>
        <textarea id="component-caption" :value="modelValue.caption" rows="2" class="form-control"
                  @input="set({ caption: $event.target.value })"></textarea>
      </div>
      <template v-if="modelValue.media_asset_ids.length > 1">
        <div class="form-row">
          <div class="form-group flex-1">
            <label for="component-layout">{{ $t('views.components.gallery_layout') }}</label>
            <select id="component-layout" class="form-control" :value="modelValue.layout" @change="set({ layout: $event.target.value })">
              <option value="grid">{{ $t('views.components.gallery_layout_grid') }}</option>
              <option value="slideshow">{{ $t('views.components.gallery_layout_slideshow') }}</option>
            </select>
          </div>
          <div v-if="modelValue.layout === 'slideshow'" class="form-group flex-1">
            <label for="component-advance">{{ $t('views.components.gallery_auto_advance') }}</label>
            <NumberInput id="component-advance" whole :min="0" :max="120" :modelValue="modelValue.auto_advance_seconds"
                         @update:modelValue="set({ auto_advance_seconds: $event })" />
          </div>
        </div>
        <label v-if="modelValue.layout === 'slideshow'" class="config-check">
          <input type="checkbox" :checked="modelValue.require_all_viewed" @change="set({ require_all_viewed: $event.target.checked })" />
          {{ $t('views.components.gallery_require_all') }}
        </label>
      </template>
      <div v-else-if="mediaType === 'IMAGE'" class="form-group">
        <label for="component-seconds">{{ $t('views.components.media_min_seconds') }}</label>
        <div class="narrow">
          <NumberInput id="component-seconds" whole :min="0" :modelValue="modelValue.min_seconds" @update:modelValue="set({ min_seconds: $event })" />
        </div>
      </div>
      <template v-else-if="mediaType">
        <label class="config-check">
          <input type="checkbox" :checked="modelValue.require_complete" @change="set({ require_complete: $event.target.checked })" />
          {{ $t('views.components.media_require_complete') }}
        </label>
        <label class="config-check">
          <input type="checkbox" :checked="modelValue.autoplay" @change="set({ autoplay: $event.target.checked })" />
          {{ $t('views.components.media_autoplay') }}
        </label>
      </template>
    </template>

    <template v-else-if="kind === 'DOCUMENT'">
      <label for="component-document" class="config-title">{{ $t('views.components.document_title') }} *</label>
      <MediaPicker :modelValue="modelValue.media_asset_id" :kinds="['DOCUMENT']" inputId="component-document" @loaded="assets = $event"
                   @update:modelValue="set({ media_asset_id: $event })" />
      <BaseInputError :message="error" />
      <div class="form-group spaced">
        <label for="component-caption">{{ $t('views.components.document_note') }}</label>
        <textarea id="component-caption" :value="modelValue.caption" rows="2" class="form-control"
                  @input="set({ caption: $event.target.value })"></textarea>
      </div>
      <label class="config-check">
        <input type="checkbox" :checked="modelValue.require_confirm" @change="set({ require_confirm: $event.target.checked })" />
        {{ $t('views.components.document_require_confirm') }}
      </label>
      <div v-if="modelValue.require_confirm" class="form-group spaced">
        <label for="component-confirm">{{ $t('views.components.document_confirm_text') }}</label>
        <input id="component-confirm" type="text" maxlength="300" class="form-control" :value="modelValue.confirm_text"
               :placeholder="$t('views.runner.document_confirm_default')" @input="set({ confirm_text: $event.target.value })" />
      </div>
    </template>

    <AddonComponentEditor v-else-if="kind === 'ADDON'" :modelValue="modelValue" :componentName="name"
                        @update:modelValue="$emit('update:modelValue', $event)" @suggest-name="suggest" />

    <template v-else-if="kind === 'DEVICE_SETUP'">
      <p class="hint-text m-0">{{ $t('views.components.device_setup_hint') }}</p>
      <label class="config-check">
        <input type="checkbox" :checked="modelValue.require_all_devices" @change="set({ require_all_devices: $event.target.checked })" />
        {{ $t('views.components.device_setup_require_all') }}
      </label>
    </template>

    <p v-else-if="kind === 'RECORDING_UPLOAD'" class="hint-text m-0">{{ $t('views.components.upload_slot_hint') }}</p>
    <p v-else class="hint-text m-0">{{ $t(kind ? 'views.components.no_config_needed' : 'views.components.select_type_prompt') }}</p>

    <BaseInputError v-if="!['TEXT_BLOCK', 'METADATA_FORM', 'PRESENTATION', 'MEDIA', 'DOCUMENT'].includes(kind)" :message="error" />
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { QuillEditor } from '@vueup/vue-quill'
import '@vueup/vue-quill/dist/vue-quill.snow.css'
import AddonComponentEditor from '@/components/domain/addons/AddonComponentEditor.vue'
import MediaPicker from '@/components/domain/studies/MediaPicker.vue'
import FlowDialog from '@/components/domain/presentation/FlowDialog.vue'
import StandardTextBlock from '@/components/domain/runner/StandardTextBlock.vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import NumberInput from '@/components/ui/NumberInput.vue'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { firstWords } from '@/utils/studies/componentKinds'
import { toQuill2Html } from '@/utils/ui/editorHtml'
import { tellChange } from '@/utils/ui/tellChange'
import { shortestDuration } from '@/utils/sessions/presentation'
import { flowSummary } from '@/utils/sessions/presentationFlow'

const props = defineProps({
  kind: { type: String, default: '' },
  modelValue: { type: Object, required: true },
  name: { type: String, default: '' },
  error: { type: String, default: '' }
})
const emit = defineEmits(['update:modelValue', 'suggest'])

const { t } = useI18n()
const auth = useAuth()
const forms = ref([])
const playlists = ref([])
const stimuli = ref([])
const triggerGroups = ref([])
const assets = ref([])
const loaded = ref(false)
const created = ref(null)
const startText = ref('')

const flowOpen = ref(false)
const flowButton = ref(null)
const saveFlow = (flow) => {
  flowOpen.value = false
  set({ flow })
  tellChange(flowButton.value)
}

const shownStimuli = computed(() => {
  const listed = playlists.value.find(list => list.id === props.modelValue.playlist)?.stimuli || []
  return stimuli.value.filter(stimulus => listed.includes(stimulus.id))
})

const set = (part) => emit('update:modelValue', { ...props.modelValue, ...part })
const suggest = (name) => emit('suggest', name || '')

const mediaType = computed(() => assets.value.find(asset => asset.id === props.modelValue.media_asset_ids?.[0])?.media_type || '')
const freshForm = computed(() => created.value !== null && created.value === props.modelValue.metadata_group_id)

const createForm = async (name) => {
  const { data } = await api.post('metadata/groups/', { name, description: '', category: null, definitions: [] }, { hideToast: true })
  forms.value = [...forms.value, data]
  created.value = data.id
  return data
}

const LOADS = {
  METADATA_FORM: async () => { forms.value = (await api.get('metadata/groups/')).data },
  PRESENTATION: async () => {
    const [lists, groups, all] = await Promise.all([api.get('playlists/'), api.get('triggers/groups/'), api.get('stimuli/')])
    playlists.value = lists.data
    stimuli.value = all.data
    triggerGroups.value = groups.data
    if (!props.modelValue.playlist && groups.data.length === 1) set({ trigger_group: groups.data[0].id })
  }
}

watch(() => props.kind, async (kind) => {
  loaded.value = false
  assets.value = []
  if (kind === 'TEXT_BLOCK') startText.value = toQuill2Html(props.modelValue.text || '')
  try {
    await LOADS[kind]?.()
  } catch (error) { reportApiError(error) }
  loaded.value = true
}, { immediate: true })

const nameFrom = computed(() => {
  const value = props.modelValue
  const named = (list, id, key = 'name') => list.find(entry => entry.id === id)?.[key] || ''
  if (props.kind === 'TEXT_BLOCK') return firstWords(value.text)
  if (props.kind === 'METADATA_FORM') return named(forms.value, value.metadata_group_id)
  if (props.kind === 'PRESENTATION') return named(playlists.value, value.playlist)
  if (props.kind === 'MEDIA' && value.media_asset_ids.length > 1) return t('views.components.media_several')
  if (props.kind === 'MEDIA' || props.kind === 'DOCUMENT')
    return named(assets.value, value.media_asset_ids?.[0] ?? value.media_asset_id, 'original_filename').replace(/\.[a-z0-9]{1,5}$/i, '')
  if (['DEVICE_SETUP', 'RECORDING_UPLOAD'].includes(props.kind)) return t(`component_types.${props.kind}`)
  return null
})
watch(nameFrom, (name) => { if (name !== null) suggest(name) }, { immediate: true })

const EDITOR_LABELS = {
  bold: 'bold', italic: 'italic', underline: 'underline', link: 'link', 'list:ordered': 'list_ordered',
  'list:bullet': 'list_bullet', clean: 'clean', header: 'heading'
}
const nameElement = (element, name) => {
  for (const attribute of ['aria-label', 'title']) if (!element.getAttribute(attribute)) element.setAttribute(attribute, name)
}
const onEditorReady = (quill) => {
  labelEditorToolbar(quill)
  if (!startText.value && !props.name) quill.focus()
}
const labelEditorToolbar = (quill) => {
  const toolbar = quill?.getModule?.('toolbar')?.container
  if (!toolbar) return
  toolbar.querySelectorAll('button').forEach((button) => {
    const format = [...button.classList].find(name => name.startsWith('ql-'))?.slice(3)
    const key = EDITOR_LABELS[button.value ? `${format}:${button.value}` : format] || EDITOR_LABELS[format]
    if (!key) return
    nameElement(button, t(`views.components.editor.${key}`))
  })
  toolbar.querySelectorAll('.ql-picker-label').forEach(label => nameElement(label, t('views.components.editor.heading')))
}
</script>

<style scoped>
.config-title { display: block; margin-bottom: var(--space-2); font-weight: var(--fw-semibold); }
.config-check { display: flex; align-items: center; gap: 8px; margin-top: 10px; font-weight: normal; cursor: pointer; }
.spaced { margin-top: var(--space-3); }
.narrow { max-width: 160px; }
.flow-state { display: block; margin-top: 4px; }
.editor :deep(.ql-editor) { min-height: 160px; }
:deep(.ql-toolbar) { border-top-left-radius: var(--radius); border-top-right-radius: var(--radius); background: var(--surface); }
:deep(.ql-container) { border-bottom-left-radius: var(--radius); border-bottom-right-radius: var(--radius); font-size: var(--fs-md); }
.text-preview { margin-top: var(--space-3); }
.text-preview summary { cursor: pointer; font-size: var(--fs-sm); color: var(--text-muted); margin-bottom: var(--space-2); }
</style>
