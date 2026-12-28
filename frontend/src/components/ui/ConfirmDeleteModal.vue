<template>
  <BaseModal
    :isOpen="isOpen"
    :title="options.title || $t(preview && !preview.can_delete ? 'delete_preview.blocked_title' : 'modal.confirm_delete_title')"
    @close="$emit('cancel')"
  >
    <div v-if="isLoading" class="text-muted">{{ $t('common.loading') }}</div>

    <template v-else-if="preview">
      <div v-if="!preview.can_delete" class="dialog-message is-warning">
        <div class="dialog-message-icon"><AppIcon name="lock" :size="28" /></div>
        <div class="dialog-message-text">
          <p class="m-0">{{ $t('delete_preview.blocked', { name: preview.object.label }) }}</p>
          <ul class="preview-list">
            <li v-for="entry in preview.blocked_by" :key="'b' + entry.model">
              <strong>{{ entry.count }} {{ modelName(entry) }}</strong>
              <ul v-if="entry.examples.length" class="preview-links">
                <li v-for="(example, index) in entry.examples" :key="index">
                  <router-link v-if="mayFollow(entry.links?.[index])" :to="entry.links[index]" @click="$emit('cancel')">{{ shown(entry, example) }}</router-link>
                  <span v-else>{{ shown(entry, example) }}</span>
                </li>
                <li v-if="entry.count > entry.examples.length">{{ $t('delete_preview.more', { n: entry.count - entry.examples.length }) }}</li>
              </ul>
            </li>
          </ul>
          <p class="preview-hint">
            {{ $t('delete_preview.blocked_hint') }}
            {{ preview.waits_for_sessions ? $t('delete_preview.session_hint') : '' }}
            {{ preview.blocked_by.some(entry => !entry.examples.length) ? $t('delete_preview.hidden_hint') : '' }}
          </p>
        </div>
      </div>

      <template v-else>
        <div class="dialog-message" :class="preview.severity === 'high' ? 'is-danger' : 'is-warning'">
          <div class="dialog-message-icon"><AppIcon :name="preview.severity === 'high' ? 'alert' : 'trash'" :size="28" /></div>
          <p class="dialog-message-text">
            {{ $t('delete_preview.question', { name: preview.object.label }) }}
            <strong v-if="preview.severity === 'high'" class="d-block mt-5">{{ $t('delete_preview.research_data') }}</strong>
          </p>
        </div>

        <div v-if="preview.will_delete.length" class="preview-section">
          <h4>{{ $t('delete_preview.will_delete') }}</h4>
          <ul class="preview-list">
            <li v-for="entry in preview.will_delete" :key="'d' + entry.model">
              <strong>{{ entry.count }} {{ modelName(entry) }}</strong>
              <span v-if="entry.examples.length" class="preview-examples">{{ exampleText(entry) }}</span>
            </li>
          </ul>
        </div>

        <div v-if="preview.will_unlink.length" class="preview-section">
          <h4>{{ $t('delete_preview.will_unlink') }}</h4>
          <ul class="preview-list">
            <li v-for="entry in preview.will_unlink" :key="'u' + entry.model">
              {{ entry.count }} {{ modelName(entry) }}
            </li>
          </ul>
          <p class="preview-hint">{{ $t('delete_preview.unlink_hint') }}</p>
        </div>

        <p v-if="preview.files.count" class="preview-hint">
          <AppIcon name="folder" /> {{ $t('delete_preview.files', { count: preview.files.count, size: formatBytes(preview.files.bytes) }) }}
        </p>

        <div v-if="preview.confirm_phrase" class="form-group mt-15">
          <label>{{ $t('delete_preview.type_to_confirm', { phrase: preview.confirm_phrase }) }}</label>
          <input v-model="typedPhrase" type="text" class="form-control" :placeholder="preview.confirm_phrase" autocomplete="off" />
        </div>

        <p v-if="!preview.will_delete.length && !preview.will_unlink.length && !preview.files.count" class="preview-hint">
          {{ $t('delete_preview.nothing_else') }}
        </p>
      </template>
    </template>

    <div v-else class="dialog-message" :class="options.confirmLabel ? 'is-warning' : 'is-danger'">
      <div class="dialog-message-icon"><AppIcon :name="options.confirmLabel ? 'alert' : 'trash'" :size="28" /></div>
      <div class="dialog-message-text">
        <p class="m-0">{{ options.message || $t('modal.confirm_delete_desc') }}</p>
        <ul v-if="options.details && options.details.length" class="preview-list">
          <li v-for="line in options.details" :key="line">{{ line }}</li>
        </ul>
        <p v-if="options.hint" class="preview-hint">{{ options.hint }}</p>
      </div>
    </div>

    <div class="modal-actions">
      <button class="btn-secondary" @click="$emit('cancel')">
        {{ preview && !preview.can_delete ? $t('actions.close') : $t('actions.cancel') }}
      </button>
      <button v-if="!preview || preview.can_delete" class="btn-danger" :disabled="!canConfirm || isConfirming" @click="onConfirm">
        {{ options.confirmLabel || $t('modal.yes_delete') }}
      </button>
    </div>
  </BaseModal>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import BaseModal from './BaseModal.vue'
import { formatBytes } from '@/utils/files/files'
import { withModalityName } from '@/utils/signals/modalities'

const props = defineProps({
  isOpen: Boolean,
  options: { type: Object, default: () => ({}) }
})
const emit = defineEmits(['cancel', 'confirm'])
const { t, te } = useI18n()
const auth = useAuth()
const mayFollow = (path) => !!path && auth.canOpen(path)

const preview = ref(null)
const isLoading = ref(false)
const isConfirming = ref(false)
const typedPhrase = ref('')

const loadPreview = async () => {
  preview.value = null
  typedPhrase.value = ''
  isConfirming.value = false
  if (!props.options?.previewUrl) return
  isLoading.value = true
  try {
    const response = await api.get(props.options.previewUrl, { hideToast: true, silentErrors: true })
    preview.value = response.data
  } catch (error) {
    console.warn('delete preview not available', error)
    preview.value = null
  } finally {
    isLoading.value = false
  }
}

watch(() => props.isOpen, (open) => { if (open) loadPreview() }, { immediate: true })

const canConfirm = computed(() => {
  if (isLoading.value) return false
  if (!preview.value) return true
  if (!preview.value.can_delete) return false
  if (preview.value.confirm_phrase) return typedPhrase.value.trim() === preview.value.confirm_phrase
  return true
})

const modelName = (entry) => {
  const key = `delete_preview.models.${entry.model}`
  return te(key) ? t(key, entry.count) : entry.model_label
}

const shown = (entry, example) => (entry.model === 'biosignalstream' ? withModalityName(example, t) : example)

const exampleText = (entry) => {
  const more = entry.count > entry.examples.length ? ` … (+${entry.count - entry.examples.length})` : ''
  return `: ${entry.examples.map(example => shown(entry, example)).join(', ')}${more}`
}

const onConfirm = () => {
  isConfirming.value = true
  emit('confirm', { confirmText: typedPhrase.value.trim() })
}
</script>

<style scoped>
.preview-section { margin-bottom: var(--space-4); }
.preview-section h4 { margin: 0 0 var(--space-2); font-size: var(--fs-base); color: var(--text-2); }
.preview-list { margin: var(--space-2) 0 0; padding-left: var(--space-5); font-size: var(--fs-base); line-height: 1.6; }
.preview-links { margin: 0; padding-left: var(--space-4); font-size: var(--fs-sm); }
.preview-links a { color: var(--accent-text); }
.preview-examples { color: var(--text-muted); font-size: var(--fs-sm); }
.preview-hint { margin: var(--space-2) 0 0; color: var(--text-muted); font-size: var(--fs-sm); }
.mt-5 { margin-top: 5px; }
</style>
