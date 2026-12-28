<template>
  <div class="device-setup card">
    <h2 class="mb-10">{{ $t('views.runner.device_setup_title') }}</h2>
    <p class="text-muted setup-intro">{{ $t('views.runner.device_setup_intro') }}</p>

    <div v-if="loading" class="text-muted">{{ $t('views.runner.loading_device_context') }}</div>

    <div v-else-if="!planned.length" class="text-muted">{{ $t('views.runner.device_setup_none_planned') }}</div>

    <div v-else class="setup-list">
      <div v-for="entry in planned" :key="entry.id" class="setup-row" :class="{ 'is-missing': problem && isMissing(entry) }">
        <div class="setup-main">
          <strong>{{ entry.device_name }}</strong>
          <span class="text-muted setup-meta">
            {{ $t('views.runner.device_setup_channels', (entry.expected_channels || []).length) }}
          </span>
          <ul v-if="setupsFor(entry).length" class="setup-instances">
            <li v-for="setup in setupsFor(entry)" :key="setup.id">
              {{ $t('views.runner.instance_id', { id: setup.id, time: formatTime(setup.created_at) }) }}
              <span v-for="(count, status) in statusCounts(setup)" :key="status" class="badge status-badge"
                    :class="status === 'GOOD' ? 'badge-success' : 'badge-warning'">
                {{ count }} × {{ statusLabel(status) }}
              </span>
            </li>
          </ul>
          <span v-else class="setup-missing-text">{{ $t('views.runner.device_setup_missing') }}</span>
        </div>
        <button type="button" class="btn-sm" :class="setupsFor(entry).length ? 'btn-secondary' : 'btn-primary'" @click="openSetup(entry)">
          {{ setupsFor(entry).length ? $t('views.runner.device_setup_again') : $t('views.runner.start_setup') }}
        </button>
      </div>
      <BaseInputError :message="problem" />
    </div>

    <DeviceInstanceModal :isOpen="setupOpen" :sessionId="sessionId" :phaseConfig="device" @saved="onSaved" @close="setupOpen = false" />
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import DeviceInstanceModal from '@/components/domain/runner/DeviceInstanceModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import { useAppointmentDevices } from '@/composables/useAppointmentDevices'
import { useFormatters } from '@/composables/useFormatters'

const props = defineProps({
  parameters: { type: Object, default: () => ({}) },
  needed: { type: Array, default: () => [] },
  sessionId: { type: [String, Number], required: true },
  eventId: { type: [String, Number], default: null },
  pageGroupId: { type: [String, Number], default: null },
  eventGroupId: { type: [String, Number], default: null }
})

const { t, te } = useI18n()
const { formatTime } = useFormatters()
const { planned, loading, setupsFor, load, addSetup } = useAppointmentDevices(props)

const isMissing = (entry) => props.needed.includes(entry.device_model_id) && !setupsFor(entry).length
const device = ref(null)
const setupOpen = ref(false)
const problem = ref('')

const statusCounts = (setup) => {
  const counts = {}
  for (const status of Object.values(setup.final_channels || {})) counts[status] = (counts[status] || 0) + 1
  return counts
}
const statusLabel = (status) => {
  const key = `views.runner.status_${String(status).toLowerCase()}`
  return te(key) ? t(key) : status
}

const openSetup = (entry) => {
  device.value = entry
  setupOpen.value = true
}
const onSaved = (setup) => {
  addSetup(setup)
  problem.value = ''
}

const submit = async () => {
  problem.value = ''
  if (!props.parameters?.require_all_devices) return
  const missing = planned.value.filter(isMissing)
  if (!missing.length) return
  problem.value = t('views.runner.device_setup_required', { devices: missing.map(entry => entry.device_name).join(', ') })
  throw new Error('device setup missing')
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
