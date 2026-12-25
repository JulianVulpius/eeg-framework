<template>
  <div class="session-recordings" data-testid="session-recordings">
    <p v-if="!sessionId" class="hint">{{ $t('signals.choose_session') }}</p>
    <p v-else-if="!streams.length && !files.length" class="hint">{{ $t('signals.none_recorded') }}</p>
    <ul v-else>
      <li v-for="stream in streams" :key="stream.id">
        <strong>
          {{ modalityName(stream.modality_name, $t) }}
        </strong> <span v-if="!stream.ended_at" class="badge badge-warning">{{ $t('views.biosignal.open') }}</span>
        <small>
          {{ formatDate(stream.started_at) }} · {{ summaryText(stream) }}
        </small>
        <span v-if="stream.id !== activeId">
          <button v-if="!stream.ended_at" type="button" class="btn-link" @click="closeStream(stream)">{{ $t('views.biosignal.close_open') }}</button>
          <button type="button" class="btn-link btn-link-danger" @click="deleteStream(stream)">{{ $t('actions.delete') }}</button>
        </span>
      </li>
      <li v-for="file in files" :key="`file-${file.id}`" data-testid="session-file">
        <strong>{{ file.file_name }}</strong>
        <small>{{ formatDate(file.created_at) }}<template v-if="file.slot_label"> · {{ file.slot_label }}</template></small>
      </li>
    </ul>
    <router-link v-if="sessionId && auth.offers('/sessions/reports')" :to="{ path: '/sessions/reports/single', query: { sessionId } }"
                 class="small-link">
      {{ $t('views.biosignal.to_report') }} <AppIcon name="arrowRight" :size="14" />
    </router-link>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useFormatters } from '@/composables/useFormatters'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { modalityName } from '@/utils/signals/modalities'

const props = defineProps({
  sessionId: { type: Number, default: null },
  activeId: { type: Number, default: null }
})
const { t } = useI18n()
const auth = useAuth()
const { formatDate } = useFormatters()
const { requireConfirmation } = useGlobalModal()
const streams = ref([])
const files = ref([])
const summaryText = ({ summary, unit }) => {
  const count = t('views.biosignal.samples_count', { count: summary.count })
  return summary.mean === null ? count : `${count} · Ø ${summary.mean} ${unit}`
}

const load = async () => {
  if (!props.sessionId) { streams.value = []; files.value = []; return }
  const session = props.sessionId
  try {
    const [own, uploads] = await Promise.all([
      api.get('biosignal-streams/', { params: { session } }), api.get('recordings/', { params: { session } })
    ])
    if (session !== props.sessionId) return
    streams.value = own.data
    files.value = uploads.data
  } catch (error) { reportApiError(error) }
}

const closeStream = async (stream) => {
  try {
    await api.post(`biosignal-streams/${stream.id}/stop/`)
    load()
  } catch (error) { reportApiError(error) }
}

const deleteStream = (stream) => {
  requireConfirmation(async () => {
    try {
      await api.delete(`biosignal-streams/${stream.id}/`)
      load()
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `biosignal-streams/${stream.id}/delete-preview/` })
}

watch(() => [props.sessionId, props.activeId], load, { immediate: true })
</script>

<style scoped>
.session-recordings ul { list-style: none; margin: 0 0 var(--space-3); padding: 0; }
.session-recordings li { padding: 6px 0; border-top: 1px solid var(--border); }
.session-recordings li:first-child { border-top: none; }
.session-recordings li small { display: block; color: var(--text-muted); }
.btn-link-danger { color: var(--danger-text); }
.btn-link + .btn-link { margin-left: var(--space-3); }
.small-link { font-size: var(--fs-sm); }
</style>
