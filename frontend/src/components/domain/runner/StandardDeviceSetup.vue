<template>
  <div class="device-setup card">
    <h2 class="mb-10">{{ $t('views.runner.device_setup_title') }}</h2>
    <p class="text-muted setup-intro">{{ $t('views.runner.device_setup_intro') }}</p>

    <div v-if="isLoading" class="text-muted">{{ $t('views.runner.loading_device_context') }}</div>

    <div v-else-if="plannedConfigs.length === 0" class="text-muted">{{ $t('views.runner.device_setup_none_planned') }}</div>

    <div v-else class="setup-list">
      <div v-for="cfg in plannedConfigs" :key="cfg.id" class="setup-row" :class="{ 'is-missing': showMissing && !setupsFor(cfg).length }">
        <div class="setup-main">
          <strong>{{ cfg.device_name }}</strong>
          <span class="text-muted setup-meta">
            {{ $t('views.runner.device_setup_channels', { count: (cfg.expected_channels || []).length }, (cfg.expected_channels || []).length) }}
          </span>
          <ul v-if="setupsFor(cfg).length" class="setup-instances">
            <li v-for="inst in setupsFor(cfg)" :key="inst.id">
              {{ $t('views.runner.instance_id', { id: inst.id, time: formatTime(inst.created_at) }) }}
              <span v-for="(count, status) in statusCounts(inst)" :key="status" class="badge status-badge"
                    :class="status === 'GOOD' ? 'badge-success' : 'badge-warning'">
                {{ count }} × {{ statusLabel(status) }}
              </span>
            </li>
          </ul>
          <span v-else class="setup-missing-text">{{ $t('views.runner.device_setup_missing') }}</span>
        </div>
        <button type="button" class="btn-sm" :class="setupsFor(cfg).length ? 'btn-secondary' : 'btn-primary'" @click="openSetup(cfg)">
          {{ setupsFor(cfg).length ? $t('views.runner.device_setup_again') : $t('views.runner.start_setup') }}
        </button>
      </div>
      <BaseInputError :message="errorText" />
    </div>

    <DeviceInstanceModal
      :isOpen="isModalOpen"
      :sessionId="sessionId"
      :phaseConfig="activeConfig"
      @saved="onSaved"
      @close="isModalOpen = false"
    />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import api from '@/services/api'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import DeviceInstanceModal from '@/components/domain/runner/DeviceInstanceModal.vue'
import { useFormatters } from '@/composables/useFormatters'

const props = defineProps({
  parameters: { type: Object, default: () => ({}) },
  componentId: { type: [String, Number], default: null },
  sessionId: { type: [String, Number], required: true },
  eventId: [String, Number],
  pageGroupId: [String, Number],
  eventGroupId: [String, Number]
})

const { t, te } = useI18n()
const { formatTime } = useFormatters()

const isLoading = ref(true)
const plannedConfigs = ref([])
const instances = ref([])
const isModalOpen = ref(false)
const activeConfig = ref(null)
const showMissing = ref(false)
const errorText = ref('')

const setupsFor = (cfg) => instances.value.filter(inst => inst.phase_config === cfg.id)

const statusCounts = (inst) => {
  const counts = {}
  Object.values(inst.final_channels || {}).forEach(status => { counts[status] = (counts[status] || 0) + 1 })
  return counts
}

const statusLabel = (status) => {
  const key = `views.runner.status_${String(status).toLowerCase()}`
  return te(key) ? t(key) : status
}

const load = async () => {
  isLoading.value = true
  try {
    let configUrl = `event-management/phase-device-configs/?phase__page_group=${props.pageGroupId}`
    configUrl += props.eventGroupId ? `&phase__event_group=${props.eventGroupId}` : `&phase__event_group__event=${props.eventId}`
    const [configRes, instanceRes] = await Promise.all([
      api.get(configUrl),
      api.get(`device-instances/?session=${props.sessionId}`)
    ])
    plannedConfigs.value = configRes.data
    instances.value = instanceRes.data
  } catch (error) {
    console.error(error)
  } finally {
    isLoading.value = false
  }
}

const openSetup = (cfg) => {
  activeConfig.value = cfg
  isModalOpen.value = true
}

const onSaved = (newInstance) => {
  instances.value.push(newInstance)
  errorText.value = ''
}

const submit = async () => {
  errorText.value = ''
  showMissing.value = false
  if (!props.parameters?.require_all_devices) return
  const missing = plannedConfigs.value.filter(cfg => !setupsFor(cfg).length)
  if (missing.length) {
    showMissing.value = true
    errorText.value = t('views.runner.device_setup_required', { devices: missing.map(c => c.device_name).join(', ') })
    throw new Error('device setup missing')
  }
}

defineExpose({ submit })

onMounted(load)
</script>

<style scoped>
.setup-intro { margin-top: 0; }
.setup-list { display: flex; flex-direction: column; gap: var(--space-3); }
.setup-row {
  display: flex; justify-content: space-between; align-items: flex-start; gap: var(--space-4);
  padding: var(--space-3) var(--space-4); border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2);
}
.setup-row.is-missing { border-color: var(--danger-text); }
.setup-main { display: flex; flex-direction: column; gap: 4px; }
.setup-meta { font-size: var(--fs-sm); }
.setup-instances { margin: 4px 0 0; padding-left: var(--space-4); font-size: var(--fs-sm); }
.status-badge { margin-left: 6px; }
.setup-missing-text { font-size: var(--fs-sm); color: var(--warning-text); }
</style>
