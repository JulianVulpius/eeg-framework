<template>
  <section class="device">
    <h3>{{ $t('views.runner.select_recording_device') }}</h3>
    <div class="form-group">
      <label>{{ $t('views.runner.planned_devices_phase') }}</label>
      <select v-model="deviceId" class="form-control" @change="takeLatest">
        <option :value="null">{{ $t('views.runner.please_select_device') }}</option>
        <option v-for="entry in devices.planned.value" :key="entry.id" :value="entry.id">{{ entry.device_name }}</option>
      </select>
    </div>
    <button type="button" class="btn-link other" @click="openPool">{{ $t('views.runner.add_other_device_pool') }}</button>

    <div v-if="device" class="setup">
      <template v-if="existing.length && !makesNew">
        <p class="state is-ok"><AppIcon name="checkCircle" tone="ok" /> {{ $t('views.runner.existing_instances_found') }}</p>
        <p class="hint-text">{{ $t('views.runner.choose_or_create_instance') }}</p>
        <div class="line">
          <select v-model="chosenSetup" class="form-control" :aria-label="$t('views.runner.choose_or_create_instance')">
            <option v-for="entry in existing" :key="entry.id" :value="entry.id">
              {{ $t('views.runner.instance_id', { id: entry.id, time: formatTime(entry.created_at) }) }}
            </option>
          </select>
          <button type="button" class="btn-secondary btn-sm" @click="makesNew = true">
            <AppIcon name="plus" /> {{ $t('views.runner.create_new') }}
          </button>
        </div>
      </template>
      <template v-else>
        <p class="state is-open"><AppIcon name="alert" tone="warn" /> {{ $t('views.runner.configure_new_instance') }}</p>
        <p class="hint-text">{{ $t('views.runner.configure_channels_settings_first') }}</p>
        <div class="line">
          <button type="button" class="btn-primary btn-sm" @click="setupOpen = true">{{ $t('views.runner.start_setup') }}</button>
          <button v-if="existing.length" type="button" class="btn-secondary btn-sm" @click="makesNew = false">{{ $t('actions.cancel') }}</button>
        </div>
      </template>
    </div>

    <BaseModal :isOpen="poolOpen" :title="$t('views.runner.add_device_from_pool')" @close="poolOpen = false">
      <p v-if="!pool" class="loading-state">{{ $t('views.runner.loading_event_pool') }}</p>
      <p v-else-if="!pool.length" class="empty-state">{{ $t('views.runner.no_more_devices_in_pool') }}</p>
      <template v-else>
        <p class="hint-text">{{ $t('views.runner.select_pool_device_spontaneous') }}</p>
        <button v-for="entry in pool" :key="entry.id" type="button" class="pool-device" :disabled="adding" @click="addFromPool(entry)">
          <strong>{{ entry.device_name }}</strong> <span>{{ $t(adding ? 'views.runner.adding' : 'views.runner.add') }}</span>
        </button>
      </template>
      <div class="modal-actions">
        <button type="button" class="btn-secondary" @click="poolOpen = false">{{ $t('actions.cancel') }}</button>
      </div>
    </BaseModal>

    <DeviceInstanceModal :isOpen="setupOpen" :sessionId="session.sessionId" :phaseConfig="device" @saved="onSetup" @close="setupOpen = false" />
  </section>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import DeviceInstanceModal from '@/components/domain/runner/DeviceInstanceModal.vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import api, { reportApiError } from '@/services/api'
import { useFormatters } from '@/composables/useFormatters'

const props = defineProps({
  devices: { type: Object, required: true },
  session: { type: Object, required: true }
})
const setup = defineModel({ type: Number, default: null })

const { formatTime } = useFormatters()

const deviceId = ref(null)
const chosenSetup = ref(null)
const makesNew = ref(false)
const setupOpen = ref(false)
const device = computed(() => props.devices.planned.value.find(entry => entry.id === deviceId.value) || null)
const existing = computed(() => props.devices.setupsFor(device.value))

watch([chosenSetup, makesNew], () => { setup.value = makesNew.value ? null : chosenSetup.value })

const takeLatest = () => {
  makesNew.value = false
  chosenSetup.value = existing.value.at(-1)?.id ?? null
}
onMounted(() => {
  if (props.devices.planned.value.length !== 1) return
  deviceId.value = props.devices.planned.value[0].id
  takeLatest()
})

const onSetup = (made) => {
  props.devices.addSetup(made)
  takeLatest()
}

const poolOpen = ref(false)
const pool = ref(null)
const adding = ref(false)

const openPool = async () => {
  poolOpen.value = true
  pool.value = null
  const planned = props.devices.planned.value.map(entry => entry.device_model_id)
  try {
    const { data } = await api.get('event-management/device-pool/', { params: { event: props.session.eventId } })
    pool.value = data.filter(entry => !planned.includes(entry.device_model))
  } catch (error) {
    pool.value = []
    reportApiError(error)
  }
}

const addFromPool = async (entry) => {
  adding.value = true
  try {
    const { data } = await api.post('event-management/phase-device-configs/', {
      event_group_id: props.session.eventGroupId, target_page_group_id: props.session.pageGroupId, master_device_id: entry.device_model,
      expected_channels: []
    })
    props.devices.addDevice(data)
    deviceId.value = data.id
    makesNew.value = true
    poolOpen.value = false
    setupOpen.value = true
  } catch (error) { reportApiError(error) } finally {
    adding.value = false
  }
}
</script>

<style scoped>
.device { margin-bottom: var(--space-5); padding: var(--space-4); border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2); }
.device h3 { margin: 0 0 var(--space-3); font-size: var(--fs-md); }
.device .form-group { margin-bottom: var(--space-2); }
.other { display: block; margin-left: auto; font-size: var(--fs-sm); }
.setup { margin-top: var(--space-3); padding: var(--space-4); border: 1px solid var(--border); border-radius: var(--radius-sm); background: var(--surface); }
.state { margin: 0 0 var(--space-2); font-weight: var(--fw-semibold); }
.is-ok { color: var(--success-text); }
.is-open { color: var(--warning-text); }
.line { display: flex; flex-wrap: wrap; gap: var(--space-3); margin-top: var(--space-3); }
.line select { flex: 1; min-width: 200px; }
.pool-device { display: flex; justify-content: space-between; width: 100%; margin-top: var(--space-2); padding: var(--space-3); border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm); background: var(--surface); color: var(--text); font: inherit; cursor: pointer; }
.pool-device:hover { background: var(--surface-2); }
.pool-device span { color: var(--accent-text); font-weight: var(--fw-semibold); }
</style>
