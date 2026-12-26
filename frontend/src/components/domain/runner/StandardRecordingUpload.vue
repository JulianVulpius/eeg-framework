<template>
  <div class="recording-upload card">
    <h2 class="mb-10"><AppIcon name="upload" :size="20" /> {{ $t('views.runner.upload_title') }}</h2>
    <p v-if="devices.loading.value" class="text-muted">{{ $t('views.runner.loading_device_context') }}</p>

    <form v-else @submit.prevent>
      <RecordingDevice v-model="setup" :devices="devices" :session="props" />

      <div class="form-group">
        <label>{{ $t('views.runner.upload_type') }} *</label>
        <select v-model="kind" class="form-control" @change="categoryProblem = ''">
          <option value="EEG">{{ $t('views.runner.upload_type_eeg') }}</option>
          <option value="HEART_RATE">{{ $t('views.runner.upload_type_hr') }}</option>
          <option value="LSL">{{ $t('views.runner.upload_type_lsl') }}</option>
          <option value="GENERIC">{{ $t('views.runner.upload_type_generic') }}</option>
        </select>
      </div>

      <div v-if="kind === 'GENERIC'" class="form-group">
        <label>{{ $t('views.runner.upload_generic_category') }} *</label>
        <BaseSearchSelect v-model="category" :options="categories" :placeholder="$t('views.runner.upload_generic_category_placeholder')" />
        <BaseInputError :message="categoryProblem" />
      </div>

      <div class="form-group">
        <label>{{ $t('views.runner.upload_file') }}</label>
        <p v-if="present" class="note note-success" data-testid="upload-present">{{ $t('views.runner.upload_present', { name: present }) }}</p>
        <div><FileField :key="present" @change="onFile" /></div>
        <p v-if="foreign" class="note note-warning" role="alert" data-testid="foreign-name">{{ $t('lsl.incoming.foreign', foreign) }}</p>
      </div>
      <TextField v-model="ownName" :label="$t('views.runner.upload_custom_name')" :placeholder="$t('views.runner.upload_custom_name_placeholder')" />
      <TextField v-model="description" :label="$t('views.runner.upload_desc')" :placeholder="$t('views.runner.upload_desc_placeholder')" rows="3" />
    </form>

    <WarningModal :isOpen="!!skipping" :title="$t('views.runner.upload_skip_title')" :message="$t('views.runner.upload_skip_message')"
                  :confirmText="$t('views.runner.upload_skip_confirm')" :hideCancel="false" @confirm="skipping?.(true)" @cancel="skipping?.(false)" />
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import RecordingDevice from '@/components/domain/runner/RecordingDevice.vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import FileField from '@/components/ui/FileField.vue'
import TextField from '@/components/ui/TextField.vue'
import WarningModal from '@/components/ui/WarningModal.vue'
import api, { reportApiError } from '@/services/api'
import { useAppointmentDevices } from '@/composables/useAppointmentDevices'
import { useCategories } from '@/composables/useCategories'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { foreignName } from '@/utils/files/recordingMatch'
import { isSame } from '@/utils/values'

const props = defineProps({
  componentId: { type: [String, Number], required: true },
  repeat: { type: Number, default: 0 },
  sessionId: { type: [String, Number], required: true },
  eventId: { type: [String, Number], default: null },
  pageGroupId: { type: [String, Number], default: null },
  eventGroupId: { type: [String, Number], default: null }
})

const { t } = useI18n()
const { showWarning } = useGlobalModal()
const devices = useAppointmentDevices(props)
const categories = useCategories('generic-recording')

const setup = ref(null)
const kind = ref('EEG')
const category = ref(null)
const categoryProblem = ref('')
const file = ref(null)
const foreign = ref(null)
const ownName = ref('')
const description = ref('')

const present = ref('')
const loadPresent = async () => {
  try {
    const { data } = await api.get('recordings/', { params: { session: props.sessionId }, silentErrors: true })
    const own = data.find(entry => isSame(entry.component, props.componentId) && (entry.repeat || 0) === props.repeat)
    present.value = own?.file_name || ''
  } catch (error) { console.warn('The file that is already there is not known:', error) }
}

onMounted(() => {
  devices.load()
  loadPresent()
})

const onFile = async (event) => {
  const picked = event.target.files[0] || null
  file.value = picked
  foreign.value = null
  if (!picked) return
  try {
    const { data } = await api.post('lsl/match/', { session: props.sessionId, files: [{ name: picked.name }] },
      { hideToast: true, silentErrors: true })
    const named = foreignName(data.files[0]?.named, data.subject)
    if (named && file.value === picked) foreign.value = { named, own: data.subject }
  } catch {}
}

const skipping = ref(null)
const mayGoOnWithoutFile = async () => {
  const answer = await new Promise(resolve => { skipping.value = resolve })
  skipping.value = null
  return answer
}

const uploadName = () => {
  const name = ownName.value.trim()
  return name ? `${name}.${file.value.name.split('.').pop()}` : file.value.name
}

const formData = () => {
  const data = new FormData()
  data.append('file', file.value, uploadName())
  const fields = {
    session: props.sessionId, component: props.componentId, repeat: props.repeat, recording_type: kind.value,
    device_instance: setup.value, description: description.value, category: kind.value === 'GENERIC' ? category.value : null
  }
  for (const [name, value] of Object.entries(fields)) if (value !== null && value !== '') data.append(name, value)
  return data
}

const submit = async () => {
  categoryProblem.value = ''
  if (file.value && devices.planned.value.length && !setup.value) {
    showWarning(t('views.runner.warning_select_configure_device'), t('views.runner.warning_device_missing'))
    throw new Error('no device is set up')
  }
  if (kind.value === 'GENERIC' && !category.value) {
    categoryProblem.value = t('views.runner.upload_error_no_category')
    throw new Error('no category is chosen')
  }
  if (!file.value) {
    if (present.value || await mayGoOnWithoutFile()) return
    throw new Error('no file is chosen')
  }
  try {
    const { data } = await api.post('recordings/', formData(), { headers: { 'Content-Type': 'multipart/form-data' } })
    present.value = data.file_name || uploadName()
    file.value = null
    foreign.value = null
  } catch (error) {
    reportApiError(error)
    throw error
  }
}

defineExpose({ submit })
</script>
