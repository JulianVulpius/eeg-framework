<template>
  <section class="card plan-card" data-tour="control-plan" data-testid="recording-plan">
    <div class="plan-row" data-plan="recorder">
      <label class="plan-head">
        <input type="checkbox" :checked="udpOn" :disabled="locked || !connected || !canChange || switching" data-testid="plan-recorder"
               @change="switchRecorder" />
        <span><strong>{{ $t('plan.recorder.title') }}</strong><small>{{ $t('plan.recorder.desc') }}</small></span>
      </label>
      <MarkerTargetRow v-if="connected && udpOn" class="plan-body" :test-code="testCode" :locked="locked" :can-change="canChange" />
      <p v-else-if="!connected" class="hint plan-body">{{ $t('plan.needs_engine') }}</p>
      <p v-if="error" class="note note-danger plan-body">{{ error }}</p>
    </div>

    <div v-if="pulseOffered" class="plan-row" data-plan="pulse">
      <label class="plan-head">
        <input v-model="pulse" type="checkbox" :disabled="locked || isPulseRunning" data-testid="plan-pulse" />
        <span><strong>{{ $t('plan.pulse.title') }}</strong><small>{{ $t('plan.pulse.desc') }}</small></span>
      </label>
      <PulseRecordingRow v-if="pulse || listensOnly" v-show="pulse" ref="pulseRow" v-model:live="live" class="plan-body"
                         :session-id="sessionId" :playlist="task" :offers-page="auth.offers('/sessions/devices')" />
    </div>

    <div v-if="lslOffered" class="plan-row" data-plan="lsl" data-tour="control-lsl">
      <label class="plan-head">
        <input v-model="lsl" type="checkbox" :disabled="locked || lslBusy" data-testid="plan-lsl" @change="switchLsl" />
        <span><strong>{{ $t('plan.lsl.title') }}</strong><small>{{ $t('plan.lsl.desc') }}</small></span>
      </label>
      <div v-if="lsl" class="plan-body">
        <LslRecordingCard ref="lslCard" :session-id="sessionId" :participant="participant" :task="task" :log-busy="logBusy" :locked="locked"
                          @problem="$emit('problem', $event)" />
        <router-link v-if="auth.offers('/sessions/devices')" class="small-link" to="/sessions/devices">{{ $t('plan.lsl.set_up') }}</router-link>
      </div>
    </div>

    <p class="hint plan-log" data-testid="plan-log">{{ nothing ? $t('plan.only_log') : $t('plan.also_log') }}</p>
  </section>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import LslRecordingCard from '@/components/domain/signals/LslRecordingCard.vue'
import MarkerTargetRow from './MarkerTargetRow.vue'
import PulseRecordingRow from './PulseRecordingRow.vue'
import { useAuth } from '@/composables/useAuth'
import { applyEngineStatus, engineConnection, engineError, engineInfo, lslApi } from '@/services/engineApi'
import { loadFlag, saveFlag } from '@/utils/signals/lsl'
import { LSL_AUTO_KEY, PLAN_KEYS } from '@/utils/signals/recordingPlan'

const props = defineProps({
  sessionId: { type: Number, default: null },
  watchPlanned: { type: Boolean, default: false },
  participant: { type: String, default: '' },
  task: { type: String, default: '' },
  testCode: { type: String, default: '1' },
  locked: { type: Boolean, default: false },
  logBusy: { type: Boolean, default: false }
})
const emit = defineEmits(['pulse', 'problem'])
const { t } = useI18n()
const auth = useAuth()

const connected = computed(() => engineConnection.value === 'connected')
const canChange = computed(() => auth.can('biosignals', 'edit'))
const udpOn = computed(() => engineInfo.value.udp?.enabled ?? !!engineInfo.value.udpTarget)
const lslOffered = computed(() => !auth.isHidden('/sessions/lsl') && auth.can('biosignals', 'edit'))
const pulseOffered = computed(() => !auth.isHidden('/sessions/heartrate') && (auth.can('biosignals', 'edit') || auth.can('sessions', 'edit')))

const lsl = ref(lslOffered.value && loadFlag(PLAN_KEYS.lsl, loadFlag(LSL_AUTO_KEY, false)))
const live = ref(false)
const wasHeard = ref(false)
const pulseRow = ref(null)
const isPulseRunning = computed(() => !!pulseRow.value?.isRecording)
const pulseChoice = ref(loadFlag(PLAN_KEYS.pulse, null))
const isPlannedWatch = computed(() => props.watchPlanned && wasHeard.value && !lsl.value)
const pulse = computed({
  get: () => pulseOffered.value && (isPulseRunning.value || (pulseChoice.value ?? isPlannedWatch.value)),
  set: (on) => {
    pulseChoice.value = on
    saveFlag(PLAN_KEYS.pulse, on)
  }
})
const listensOnly = computed(() => connected.value && !!props.sessionId && !lsl.value && !props.locked)
watch(live, (now) => { if (now) wasHeard.value = true })
const lslCard = ref(null)
const switching = ref(false)
const error = ref('')
const lslBusy = computed(() => !!lslCard.value && lslCard.value.phase !== 'idle')
const nothing = computed(() => connected.value && !udpOn.value && !pulse.value && !lsl.value)

watch([pulse, live], () => emit('pulse', { wanted: pulse.value, live: live.value }), { immediate: true })

const switchRecorder = async (event) => {
  const on = event.target.checked
  switching.value = true
  error.value = ''
  try {
    applyEngineStatus(await lslApi.saveSettings({ udp_markers: on }))
  } catch (problem) {
    error.value = engineError(problem, t('errors.save_failed'))
    event.target.checked = udpOn.value
  } finally {
    switching.value = false
  }
}

const switchLsl = () => saveFlag(PLAN_KEYS.lsl, lsl.value)

const start = async () => {
  if (lsl.value && lslCard.value && !(await lslCard.value.startChecked())) return { ok: false, reason: 'lsl' }
  if (pulse.value && pulseRow.value && !(await pulseRow.value.start())) {
    lslCard.value?.stopSoon()
    return { ok: false, reason: 'pulse' }
  }
  return { ok: true }
}
const stop = () => {
  lslCard.value?.stopSoon()
  pulseRow.value?.stop()
}

defineExpose({ start, stop })
</script>

<style scoped>
.plan-row { padding: var(--space-3) 0; border-top: 1px solid var(--border); }
.plan-row:first-of-type { border-top: none; padding-top: var(--space-1); }
.plan-head { display: flex; align-items: flex-start; gap: 10px; cursor: pointer; font-weight: normal; margin: 0; }
.plan-head input { margin-top: 3px; }
.plan-head small { display: block; color: var(--text-2); font-size: var(--fs-sm); }
.plan-body { margin: var(--space-2) 0 0 26px; }
.plan-log { margin: var(--space-2) 0 0; padding-top: var(--space-3); border-top: 1px solid var(--border); }
.hint { font-size: var(--fs-sm); color: var(--text-muted); }
.note { font-size: var(--fs-sm); padding: 6px 10px; border-radius: var(--radius); }
.small-link { display: inline-block; margin-top: var(--space-2); font-size: var(--fs-sm); }
</style>
