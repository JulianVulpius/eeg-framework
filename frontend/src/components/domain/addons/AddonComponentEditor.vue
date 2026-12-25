<template>
  <div class="addon-editor">
    <section class="ai-steps" :aria-label="$t('addons.editor.ai_title')">
      <span class="config-title">{{ $t('addons.editor.ai_title') }}</span>
      <ol class="steps">
        <li>{{ $t('addons.editor.ai_step_wish') }}</li>
        <li>{{ $t('addons.editor.ai_step_copy') }}</li>
        <li>{{ $t('addons.editor.ai_step_paste') }}</li>
        <li>{{ $t('addons.editor.ai_step_test') }}</li>
      </ol>
      <div class="form-group wish-box">
        <label for="addon-wish">{{ $t('addons.editor.wish_label') }}</label>
        <textarea id="addon-wish" v-model="wish" class="form-control" rows="3" maxlength="3000" :placeholder="$t('addons.editor.wish_placeholder')"
                  data-testid="addon-wish"></textarea>
        <div class="button-row">
          <span class="hint m-0">{{ $t('addons.editor.wish_examples') }}</span>
          <button v-for="example in WISH_EXAMPLES" :key="example" type="button" class="btn-secondary btn-sm" :data-wish-example="example"
                  @click="wish = $t(`addons.editor.wishes.${example}.text`)">{{ $t(`addons.editor.wishes.${example}.label`) }}</button>
        </div>
        <p class="hint m-0" :class="{ 'is-ready': wishGiven }" data-testid="addon-wish-state">
          <AppIcon v-if="wishGiven" name="check" tone="ok" :size="14" />
          {{ $t(wishGiven ? 'addons.editor.wish_in_template' : 'addons.editor.wish_missing') }} {{ $t('addons.editor.wish_privacy') }}
        </p>
      </div>
      <div class="button-row">
        <button type="button" class="btn-primary btn-sm" @click="copyTemplate">
          <AppIcon name="copy" /> {{ templateCopied ? $t('addons.editor.copied') : $t('addons.editor.copy_template') }}
        </button>
        <button type="button" class="btn-secondary btn-sm" @click="downloadTemplate">
          <AppIcon name="download" /> {{ $t('addons.editor.download_template') }}
        </button>
        <label for="addon-example" class="sr-only">{{ $t('addons.editor.example') }}</label>
        <select id="addon-example" class="form-control example-select" @change="loadExample">
          <option value="">{{ $t('addons.editor.example') }}</option>
          <option v-for="example in ADDON_EXAMPLES" :key="example.key" :value="example.key">{{ $t(`addons.editor.example_${example.key}`) }}</option>
          <optgroup :label="$t('templates.tasks_title')">
            <option v-for="task in ADDON_TASKS" :key="task.key" :value="task.key">{{ $t(`templates.tasks.${task.key}.title`) }}</option>
          </optgroup>
        </select>
      </div>
      <p v-if="showTemplate" class="hint">{{ $t('addons.editor.copy_manually') }}</p>
      <label v-if="showTemplate" for="addon-template-text" class="sr-only">{{ $t('addons.editor.copy_template') }}</label>
      <textarea v-if="showTemplate" id="addon-template-text" ref="templateArea" class="form-control mono" rows="6" readonly
                :value="templateText"></textarea>
    </section>

    <div class="form-group mt-10">
      <label for="addon-code">{{ $t('addons.editor.code_label') }} *</label>
      <textarea id="addon-code" v-model="code" class="form-control mono code-area" rows="12" spellcheck="false"
                :placeholder="$t('addons.editor.code_placeholder')" @input="emitValue"></textarea>
      <div class="button-row">
        <label class="btn-secondary btn-sm file-button">
          <AppIcon name="folderOpen" /> {{ $t('addons.editor.load_file') }}
          <input type="file" accept=".html,.htm,.txt,text/html,text/plain" class="sr-only" @change="loadFile" />
        </label>
        <span v-if="code" class="hint m-0">{{ $t('addons.editor.size', { kb: sizeKb }) }}</span>
      </div>
    </div>

    <div v-if="code.trim()" class="check-box" :class="check.ok ? 'is-ok' : 'is-error'" role="status">
      <template v-if="check.ok">
        <strong><AppIcon name="check" tone="ok" /> {{ $t('addons.editor.check_ok', { name: check.manifest.name }) }}</strong>
        <span v-if="check.manifest.version" class="hint m-0"> · {{ $t('addons.editor.version', { version: check.manifest.version }) }}</span>
        <p v-if="check.manifest.description" class="m-0">{{ check.manifest.description }}</p>
      </template>
      <template v-else>
        <strong><AppIcon name="x" tone="error" /> {{ $t('addons.editor.check_error') }}</strong>
        <p class="m-0">{{ addonText('error', check.error, t, te) }}</p>
      </template>
      <ul v-if="check.notes.length" class="notes-list">
        <li v-for="item in check.notes" :key="item.code"><AppIcon name="alert" tone="warn" /> {{ addonText('note', item, t, te) }}</li>
      </ul>
      <button v-if="problemTexts.length" type="button" class="btn-secondary btn-sm" @click="copyProblems">
        <AppIcon name="copy" /> {{ problemsCopied ? $t('addons.editor.copied') : $t('addons.editor.copy_for_ai') }}
      </button>
    </div>

    <template v-if="check.ok">
      <div class="form-row mt-10">
        <section class="flex-1" :aria-label="$t('addons.editor.outputs_title')">
          <span class="config-title">{{ $t('addons.editor.outputs_title') }}</span>
          <ul class="plain-list">
            <li v-for="output in check.manifest.outputs" :key="output.key">
              <strong>{{ output.label }}</strong> <span class="hint m-0">({{ $t(`addons.type.${output.type}`) }})</span>
            </li>
            <li class="hint m-0">{{ $t('addons.editor.auto_outputs') }}</li>
          </ul>
          <p class="hint">{{ $t('addons.editor.outputs_hint', { form: `Add-on: ${componentName || check.manifest.name}` }) }}</p>
        </section>
        <section class="flex-1" :aria-label="$t('addons.editor.triggers_title')">
          <span class="config-title">{{ $t('addons.editor.triggers_title') }}</span>
          <ul v-if="check.manifest.triggers.length" class="plain-list">
            <li v-for="trigger in check.manifest.triggers" :key="trigger.code"><code>{{ trigger.code }}</code> {{ trigger.label }}</li>
          </ul>
          <p v-else class="hint">{{ $t('addons.editor.no_triggers') }}</p>
        </section>
      </div>

      <section v-if="check.manifest.settings.length" class="mt-10" :aria-label="$t('addons.editor.settings_title')">
        <span class="config-title">{{ $t('addons.editor.settings_title') }}</span>
        <div class="settings-grid">
          <div v-for="setting in check.manifest.settings" :key="setting.key" class="form-group">
            <label v-if="setting.type !== 'boolean'" :for="`addon-setting-${setting.key}`">{{ setting.label }}</label>
            <select v-if="setting.type === 'choice'" :id="`addon-setting-${setting.key}`" v-model="settings[setting.key]" class="form-control"
                    @change="emitValue">
              <option v-for="option in setting.options" :key="option" :value="option">{{ option }}</option>
            </select>
            <label v-else-if="setting.type === 'boolean'" class="config-check">
              <input v-model="settings[setting.key]" type="checkbox" @change="emitValue" /> {{ setting.label }}
            </label>
            <input v-else-if="setting.type === 'text'" :id="`addon-setting-${setting.key}`" v-model="settings[setting.key]" type="text"
                   maxlength="500" class="form-control" @input="emitValue" />
            <input v-else :id="`addon-setting-${setting.key}`" v-model.number="settings[setting.key]" type="number"
                   :min="setting.min ?? undefined" :max="setting.max ?? undefined" :step="setting.type === 'integer' ? 1 : 'any'"
                   class="form-control" @input="emitValue" />
            <small v-if="setting.help" class="hint">{{ setting.help }}</small>
          </div>
        </div>
      </section>

      <section class="mt-10" :aria-label="$t('addons.editor.media_title')">
        <span class="config-title">{{ $t('addons.editor.media_title') }}</span>
        <ul v-if="chosenMedia.length" class="plain-list">
          <li v-for="asset in chosenMedia" :key="asset.id">
            {{ asset.original_filename }} <span class="hint m-0">({{ asset.media_type }})</span>
            <button type="button" class="btn-icon" :aria-label="$t('addons.editor.media_remove', { name: asset.original_filename })"
                    @click="removeMedia(asset.id)">
              <AppIcon name="x" />
            </button>
          </li>
        </ul>
        <label for="addon-media-add" class="sr-only">{{ $t('addons.editor.media_add') }}</label>
        <select id="addon-media-add" class="form-control" :disabled="!mediaChoices.length" @change="addMedia">
          <option value="">{{ mediaChoices.length ? $t('addons.editor.media_add') : $t('addons.editor.media_none') }}</option>
          <option v-for="asset in mediaChoices" :key="asset.id" :value="asset.id">{{ asset.original_filename }} ({{ asset.media_type }})</option>
        </select>
        <p class="hint">{{ $t('addons.editor.media_hint') }}</p>
      </section>

      <label class="config-check">
        <input v-model="requireComplete" type="checkbox" @change="emitValue" />
        {{ $t('addons.editor.require_complete') }}
      </label>
      <p class="hint">{{ $t('addons.editor.require_complete_hint') }}</p>

      <button type="button" class="btn-primary mt-10" @click="testOpen = true"><AppIcon name="play" /> {{ $t('addons.editor.test_run') }}</button>
    </template>

    <AddonTestModal
      :isOpen="testOpen"
      :code="check.code"
      :manifest="check.manifest"
      :settings="settings"
      :mediaFiles="testMediaFiles"
      @close="testOpen = false"
    />
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import AddonTestModal from '@/components/domain/addons/AddonTestModal.vue'
import { ADDON_EXAMPLES } from '@/addons/examples/index.js'
import { ADDON_TASKS } from '@/addons/tasks/index.js'
import { buildAiTemplate, buildCorrectionPrompt } from '@/addons/aiTemplate'
import { addonText, checkAddon, cleanSettings } from '@/utils/addons/addons'
import { wishReady } from '@/utils/addons/addonAssistant'
import { copyText } from '@/utils/files/clipboard'
import { downloadText } from '@/utils/files/files'
import { useGlobalModal } from '@/composables/useGlobalModal'

const props = defineProps({
  modelValue: { type: Object, default: () => ({}) },
  mediaAssets: { type: Array, default: () => [] },
  componentName: { type: String, default: '' }
})
const emit = defineEmits(['update:modelValue', 'suggest-name'])

const { t, te, locale } = useI18n()
const { requireConfirmation } = useGlobalModal()

const code = ref('')
const settings = ref({})
const mediaIds = ref([])
const requireComplete = ref(true)
const testOpen = ref(false)
const templateCopied = ref(false)
const problemsCopied = ref(false)
const showTemplate = ref(false)
const templateArea = ref(null)

const WISH_EXAMPLES = [1, 2, 3]
const wish = ref('')
const wishGiven = computed(() => wishReady({ wish: wish.value }))
const templateText = computed(() => buildAiTemplate(wishGiven.value ? wish.value : '', locale.value))
const check = computed(() => checkAddon(code.value))
const sizeKb = computed(() => Math.max(1, Math.round(new TextEncoder().encode(code.value).length / 1000)))

const problemTexts = computed(() => [
  ...(check.value.error ? [addonText('error', check.value.error, t, te)] : []),
  ...check.value.notes.filter(note => note.code !== 'cleaned' && note.code !== 'setting_default_fixed').map(note => addonText('note', note, t, te))
])

const usableMedia = computed(() => props.mediaAssets.filter(asset => asset.media_type === 'IMAGE' || asset.media_type === 'AUDIO'))
const chosenMedia = computed(() => mediaIds.value.map(id => usableMedia.value.find(medium => medium.id === id)).filter(Boolean))
const mediaChoices = computed(() => usableMedia.value.filter(medium => !mediaIds.value.includes(medium.id)))
const testMediaFiles = computed(() => chosenMedia.value
  .map(medium => ({ name: medium.original_filename, media_type: medium.media_type, url: medium.file })))

const emitValue = () => {
  const result = check.value
  if (result.ok) settings.value = cleanSettings(result.manifest.settings, settings.value)
  emit('update:modelValue', {
    html: result.ok ? result.code : code.value,
    settings: { ...settings.value },
    media_asset_ids: [...mediaIds.value],
    require_complete: requireComplete.value
  })
  if (result.ok && !props.componentName) emit('suggest-name', result.manifest.name)
}

watch(() => props.modelValue, (value) => {
  const html = value?.html || ''
  if (html === (check.value.ok ? check.value.code : code.value) && code.value) return
  code.value = html
  settings.value = { ...(value?.settings || {}) }
  mediaIds.value = [...(value?.media_asset_ids || [])]
  requireComplete.value = value?.require_complete !== false
  const result = checkAddon(html)
  if (result.ok) settings.value = cleanSettings(result.manifest.settings, settings.value)
}, { immediate: true })

const setCode = (text) => {
  code.value = text
  settings.value = {}
  emitValue()
}

const copyTemplate = async () => {
  templateCopied.value = await copyText(templateText.value)
  showTemplate.value = !templateCopied.value
  if (showTemplate.value) setTimeout(() => templateArea.value?.select(), 0)
}

const downloadTemplate = () => {
  downloadText(templateText.value, String(locale.value).startsWith('en') ? 'AI-template_add-on.txt' : 'KI-Vorlage_Add-on.txt', 'text/plain')
}

const copyProblems = async () => {
  problemsCopied.value = await copyText(buildCorrectionPrompt(problemTexts.value, locale.value))
}

const loadExample = (event) => {
  const example = [...ADDON_EXAMPLES, ...ADDON_TASKS].find(e => e.key === event.target.value)
  event.target.value = ''
  if (!example) return
  if (code.value.trim()) {
    requireConfirmation(() => setCode(example.code), {
      title: t('addons.editor.example_replace_title'), message: t('addons.editor.example_replace'),
      confirmLabel: t('addons.editor.example_replace_confirm')
    })
  }
  else setCode(example.code)
}

const loadFile = async (event) => {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  setCode(await file.text())
}

const addMedia = (event) => {
  const id = Number(event.target.value) || null
  event.target.value = ''
  if (!id || mediaIds.value.includes(id)) return
  mediaIds.value = [...mediaIds.value, id]
  emitValue()
}

const removeMedia = (id) => {
  mediaIds.value = mediaIds.value.filter(x => x !== id)
  emitValue()
}
</script>

<style scoped>
.addon-editor { display: flex; flex-direction: column; gap: var(--space-2); }
.config-title { color: var(--accent-text); font-weight: bold; margin-bottom: 6px; display: block; }
.ai-steps { background: var(--accent-subtle); border-radius: var(--radius); padding: var(--space-3); }
.steps { margin: 0 0 var(--space-2); padding-left: var(--space-5); font-size: var(--fs-sm); line-height: 1.6; }
.wish-box { margin: var(--space-2) 0; }
.wish-box .is-ready { color: var(--success-text, var(--text)); }
.button-row { display: flex; align-items: center; gap: var(--space-2); flex-wrap: wrap; margin-top: var(--space-2); }
.example-select { width: auto; min-width: 220px; }
.file-button { display: inline-flex; align-items: center; cursor: pointer; }
.code-area { font-size: var(--fs-xs); line-height: 1.4; white-space: pre; overflow-x: auto; }
.check-box { border-radius: var(--radius); padding: var(--space-2) var(--space-3); font-size: var(--fs-sm); display: flex; flex-direction: column;
  gap: 4px; align-items: flex-start; }
.check-box.is-ok { background: var(--success-subtle); color: var(--success-text); }
.check-box.is-error { background: var(--danger-subtle); color: var(--danger-text); }
.notes-list { margin: 4px 0; padding-left: var(--space-4); color: var(--warning-text); }
.plain-list { margin: 0; padding-left: var(--space-4); font-size: var(--fs-sm); line-height: 1.6; }
.settings-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 0 var(--space-3); }
.config-check { display: flex; align-items: center; gap: 8px; cursor: pointer; color: var(--text); font-weight: 500; margin-top: 10px; }
</style>
