<template>
  <BaseModal :isOpen="isOpen" :title="title" customClass="large-modal" @close="$emit('close')">
    <div v-if="loading" class="loading-state">{{ $t('common.loading') }}</div>

    <form v-else-if="phaseConfig" @submit.prevent="save">
      <div class="info-banner">
        <h4>{{ $t('views.runner.new_recording_instance') }}</h4>
        <p>{{ $t('views.runner.check_quality_settings') }}</p>
      </div>

      <section>
        <h4 class="section-title">{{ $t('views.runner.channel_quality') }}</h4>
        <p v-if="!channels.length" class="text-muted">{{ $t('views.runner.no_specific_channels') }}</p>
        <div v-else class="channels">
          <div v-for="channel in channels" :key="channel" class="channel form-group">
            <label>
              {{ channel }}
              <span v-if="positionOf(channel)" class="position" :title="$t('views.runner.channel_position_title')">#{{ positionOf(channel) }}</span>
            </label>
            <select v-model="quality[channel]" class="form-control">
              <option value="GOOD">{{ $t('views.runner.status_good') }}</option>
              <option value="NOISY">{{ $t('views.runner.status_noisy') }}</option>
              <option value="DISCONNECTED">{{ $t('views.runner.status_disconnected') }}</option>
            </select>
          </div>
        </div>
      </section>

      <section v-if="settings.definitions.length">
        <h4 class="section-title">{{ $t('views.runner.device_settings_overwrite') }}</h4>
        <AnswerFields v-model="settings.values" :definitions="settings.definitions" :problems="problems" idPrefix="device-setting"
                      @typed="problems[$event] = ''" />
      </section>

      <div class="modal-actions">
        <button type="button" class="btn-secondary" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
        <button type="submit" class="btn-primary" :disabled="saving">
          {{ saving ? $t('common.saving') : $t('views.runner.save_use_instance') }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AnswerFields from '@/components/domain/forms/AnswerFields.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import api, { reportApiError } from '@/services/api'
import { loadAnsweredForm } from '@/services/formAnswers'
import { answersOf, shownOf } from '@/utils/forms/conditions'
import { validateValue } from '@/utils/forms/metadataValues'

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  sessionId: { type: [String, Number], required: true },
  phaseConfig: { type: Object, default: null }
})
const emit = defineEmits(['close', 'saved'])

const NO_SETTINGS = { definitions: [], values: {} }
const { t } = useI18n()
const loading = ref(false)
const saving = ref(false)
const quality = ref({})
const settings = ref(NO_SETTINGS)
const problems = ref({})

const title = computed(() => {
  const name = props.phaseConfig?.device_name
  return name ? `${t('views.runner.configure_device')}: ${name}` : t('views.runner.configure_device')
})
const positionOf = (channel) => props.phaseConfig?.channel_positions?.[channel] || null
const channels = computed(() => [...(props.phaseConfig?.expected_channels || [])]
  .sort((a, b) => (positionOf(a) || Infinity) - (positionOf(b) || Infinity) || a.localeCompare(b)))

const start = async () => {
  quality.value = Object.fromEntries(channels.value.map(channel => [channel, 'GOOD']))
  settings.value = NO_SETTINGS
  problems.value = {}
  if (!props.phaseConfig?.metadata_instance) return
  loading.value = true
  try {
    settings.value = await loadAnsweredForm(props.phaseConfig.metadata_instance)
  } catch (error) { reportApiError(error) } finally {
    loading.value = false
  }
}
watch(() => props.isOpen, (open) => { if (open) start() })

const findProblems = ({ definitions, values }) => {
  const found = {}
  for (const question of shownOf(definitions, values)) {
    const problem = validateValue(question, values[question.id], question.is_required !== false, t)
    if (problem) found[question.id] = problem
  }
  return found
}

const save = async () => {
  problems.value = findProblems(settings.value)
  if (Object.keys(problems.value).length) return
  saving.value = true
  try {
    const { data } = await api.post('device-instances/', {
      session: props.sessionId,
      device_model: props.phaseConfig.device_model_id || props.phaseConfig.device_from_pool,
      phase_config: props.phaseConfig.id,
      final_channels: quality.value,
      metadata_overwrite_values: answersOf(settings.value.definitions, settings.value.values)
    })
    emit('saved', data)
    emit('close')
  } catch (error) { reportApiError(error) } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.info-banner h4 { margin: 0; font-size: var(--fs-lg); }
.info-banner p { margin: var(--space-1) 0 0; }
.section-title { margin-bottom: var(--space-4); padding-bottom: var(--space-2); border-bottom: 1px solid var(--border); }
.channels { display: grid; grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); gap: var(--space-4); margin-bottom: var(--space-6); }
.channel { margin: 0; padding: var(--space-3); border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface); text-align: center; }
.channel select { height: auto; padding: 4px 8px; font-size: var(--fs-sm); }
.position { margin-left: 4px; font-size: var(--fs-xs); font-weight: normal; color: var(--text-muted); }
</style>
