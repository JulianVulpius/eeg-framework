<template>
  <div class="target-row" data-testid="marker-target">
    <p class="hint" data-testid="marker-target-text">
      {{ target ? $t('plan.recorder.target', { target }) : $t('plan.recorder.off') }}
      {{ target ? $t('plan.recorder.record_there') : '' }}
    </p>
    <p v-if="target && udpError" class="note note-danger">{{ $t('plan.recorder.unreachable', { error: udpError }) }}</p>

    <div class="target-actions">
      <button type="button" class="btn btn-secondary btn-sm" :disabled="!connected || locked || testing" data-testid="marker-test" @click="sendTest">
        <AppIcon name="flag" /> {{ $t('plan.recorder.test') }}
      </button>
      <button type="button" class="btn btn-secondary btn-sm" :disabled="!connected || locked || !canChange" :aria-expanded="editing"
              data-testid="marker-target-edit" @click="toggleEdit">
        <AppIcon name="sliders" /> {{ $t('plan.recorder.change') }}
      </button>
    </div>
    <p v-if="result" class="note" :class="result.ok ? 'note-info' : 'note-danger'" role="status" data-testid="marker-test-result">
      {{ result.text }}
    </p>

    <form v-if="editing" class="target-form" data-testid="marker-target-form" @submit.prevent="save">
      <div class="form-group grow">
        <label for="udp-host">{{ $t('plan.recorder.host') }}</label>
        <input id="udp-host" v-model.trim="form.host" class="form-control" />
      </div>
      <div class="form-group port">
        <label for="udp-port">{{ $t('lsl.settings.port') }}</label>
        <input id="udp-port" v-model.number="form.port" type="number" min="1" max="65535" class="form-control" />
      </div>
      <p class="hint full">{{ $t('plan.recorder.change_hint') }}</p>
      <p v-if="error" class="note note-danger full">{{ error }}</p>
      <div class="full target-actions">
        <button type="submit" class="btn btn-primary btn-sm" :disabled="saving">{{ $t('actions.save') }}</button>
        <button type="button" class="btn btn-secondary btn-sm" @click="editing = false">{{ $t('actions.cancel') }}</button>
      </div>
    </form>
  </div>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import { applyEngineStatus, engineConnection, engineError, engineInfo, lslApi, sendWSTrigger } from '@/services/engineApi'
import { formatClock } from '@/utils/sessions/presentation'
import { markerTestText } from '@/utils/signals/recordingPlan'

const props = defineProps({
  testCode: { type: String, default: '1' },
  locked: { type: Boolean, default: false },
  canChange: { type: Boolean, default: false }
})
const { t } = useI18n()

const connected = computed(() => engineConnection.value === 'connected')
const target = computed(() => engineInfo.value.udpTarget || '')
const udpError = computed(() => engineInfo.value.udp?.error || '')
const testing = ref(false)
const result = ref(null)
const editing = ref(false)
const saving = ref(false)
const error = ref('')
const form = reactive({ host: '', port: 1000 })

const sendTest = async () => {
  testing.value = true
  const answer = await sendWSTrigger(props.testCode, t('plan.recorder.test'))
  result.value = markerTestText(answer, { code: props.testCode, target: target.value, time: formatClock(Date.now()) }, t)
  testing.value = false
}

const toggleEdit = () => {
  editing.value = !editing.value
  error.value = ''
  form.host = engineInfo.value.udp?.host || '127.0.0.1'
  form.port = engineInfo.value.udp?.port || 1000
}

const save = async () => {
  saving.value = true
  error.value = ''
  try {
    applyEngineStatus(await lslApi.saveSettings({ udp_host: form.host, udp_port: form.port }))
    editing.value = false
    result.value = null
  } catch (problem) {
    error.value = engineError(problem, t('errors.save_failed'))
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.hint { margin: 0; }
.target-actions { display: flex; flex-wrap: wrap; gap: var(--space-2); margin-top: var(--space-2); }
.target-form { display: flex; flex-wrap: wrap; gap: var(--space-3); margin-top: var(--space-3); }
.target-form .form-group { margin: 0; }
.target-form .grow { flex: 1; min-width: 160px; }
.target-form .port { width: 110px; }
.target-form .full { flex-basis: 100%; margin: 0; }
.note { font-size: var(--fs-sm); padding: 6px 10px; border-radius: var(--radius); margin: var(--space-2) 0 0; }
</style>
