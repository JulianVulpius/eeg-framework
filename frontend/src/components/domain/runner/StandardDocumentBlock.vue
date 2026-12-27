<template>
  <section class="document-block card" :aria-label="media?.name || $t('views.runner.document')">
    <p v-if="parameters.caption" class="document-caption">{{ parameters.caption }}</p>

    <div v-if="!media || !media.url" class="text-muted">{{ $t('views.runner.media_missing') }}</div>
    <template v-else>
      <iframe
        v-if="inline && active"
        :src="url"
        class="document-frame"
        :title="$t('views.runner.document_frame', { name: media.name })"
      ></iframe>
      <p v-else-if="!inline" class="note">{{ $t('views.runner.document_download_only') }}</p>
      <a :href="url" target="_blank" rel="noopener" class="document-link">
        <AppIcon name="file" /> {{ inline ? $t('views.runner.document_open') : $t('views.runner.document_download') }}: {{ media.name }}
      </a>
    </template>

    <div v-if="parameters.require_confirm" class="confirm-box" :class="{ confirmed: !!confirmationDate }">
      <p v-if="confirmationDate" class="m-0" role="status">
        <AppIcon name="check" /> {{ $t('views.runner.document_confirmed', { date: formatDate(confirmationDate) }) }}
      </p>
      <label v-else class="checkbox-option" :for="`doc-confirm-${componentId}-${repeat}`">
        <input :id="`doc-confirm-${componentId}-${repeat}`" v-model="ticked" type="checkbox" @change="errorText = ''" />
        <span>{{ parameters.confirm_text || $t('views.runner.document_confirm_default') }}</span>
      </label>
      <BaseInputError :message="errorText" />
    </div>
  </section>
</template>

<script setup>
import { computed, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import api, { apiErrorMessage } from '@/services/api'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import { useFormatters } from '@/composables/useFormatters'
import { isInlineDocument } from '@/utils/sessions/runnerMedia'

const props = defineProps({
  parameters: { type: Object, default: () => ({}) },
  media: { type: Object, default: null },
  componentId: { type: [Number, String], required: true },
  repeat: { type: Number, default: 0 },
  sessionId: { type: [Number, String], required: true },
  confirmedAt: { type: String, default: null },
  active: { type: Boolean, default: true }
})

const { t } = useI18n()
const { formatDate, getAbsoluteUrl } = useFormatters()

const ticked = ref(false)
const errorText = ref('')
const savedAt = ref(null)
const confirmationDate = computed(() => savedAt.value || props.confirmedAt)
const url = computed(() => getAbsoluteUrl(props.media?.url))
const inline = computed(() => isInlineDocument(props.media))

const submit = async () => {
  if (!props.parameters.require_confirm || confirmationDate.value) return
  if (!ticked.value) {
    errorText.value = t('views.runner.document_confirm_required')
    throw new Error('document not confirmed')
  }
  try {
    const response = await api.post(`sessions/${props.sessionId}/confirm-document/`, { component_id: props.componentId, repeat: props.repeat },
      { hideToast: true })
    savedAt.value = response.data.confirmed_at
  } catch (error) {
    errorText.value = apiErrorMessage(error, t('errors.save_failed'))
    throw error
  }
}

defineExpose({ submit })
</script>

<style scoped>
.document-block { display: flex; flex-direction: column; gap: var(--space-3); }
.document-caption { color: var(--text-2); white-space: pre-wrap; margin: 0; }
.document-frame { width: 100%; height: max(200px, calc(100vh - 350px)); border: 1px solid var(--border); border-radius: var(--radius);
  background: var(--surface-2); }
.document-link { color: var(--accent-text); font-size: var(--fs-sm); word-break: break-word; }
.confirm-box { padding: var(--space-3) var(--space-4); border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2); }
.confirm-box.confirmed { border-color: var(--success-border); background: var(--success-subtle); color: var(--success-text); }
.confirm-box .checkbox-option { font-weight: var(--fw-medium); }
.confirm-box input { width: 18px; height: 18px; margin-top: 2px; }
</style>
