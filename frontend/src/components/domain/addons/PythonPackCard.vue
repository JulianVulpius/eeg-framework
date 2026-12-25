<template>
  <section class="python-pack" data-testid="python-pack" :data-installed="status?.installed ? 'yes' : 'no'">
    <p v-if="!status" class="loading-state m-0">{{ $t('common.loading') }}</p>
    <template v-else>
      <div class="pack-head">
        <span class="pack-title"><AppIcon :name="status.installed ? 'check' : 'download'" :tone="status.installed ? 'ok' : ''" />
          {{ $t(status.installed ? 'builder.python.installed' : 'builder.python.title') }}</span>
        <span class="hint-text">{{ libraries }}</span>
      </div>
      <p v-if="!status.installed" class="hint-text m-0">{{ $t('builder.python.intro', { size: megabytes(status.size) }) }}</p>
      <template v-if="running">
        <progress :max="status.job.total || 1" :value="status.job.done" :aria-label="$t('builder.python.title')"></progress>
        <p class="hint-text m-0" role="status">
          {{ $t('builder.python.downloading', { done: megabytes(status.job.done), total: megabytes(status.job.total) }) }}
        </p>
      </template>
      <p v-if="problem" class="error-text m-0" role="alert" data-testid="python-problem"><AppIcon name="alert" /> {{ problem }}</p>
      <div v-if="status.may_change || status.installed" class="pack-actions">
        <template v-if="status.may_change && !status.installed">
          <button v-if="!running" type="button" class="btn-primary" :disabled="busy" data-testid="python-download" @click="act('download')">
            <AppIcon name="download" /> {{ $t('builder.python.download', { size: megabytes(status.missing_size) }) }}
          </button>
          <button v-else type="button" class="btn-secondary" @click="act('cancel')">{{ $t('actions.cancel') }}</button>
          <label v-if="!running" class="btn-secondary file-button" :class="{ disabled: busy }">
            <AppIcon name="folderOpen" /> {{ $t('builder.python.from_file') }}
            <input type="file" class="sr-only" accept=".zip" :disabled="busy" data-testid="python-file" @change="upload" />
          </label>
        </template>
        <template v-if="status.installed">
          <a class="btn-secondary btn-sm no-underline" :href="exportUrl" download data-testid="python-export">
            <AppIcon name="download" /> {{ $t('builder.python.export') }}
          </a>
          <button v-if="status.may_change" type="button" class="btn-secondary btn-sm" :disabled="busy" data-testid="python-remove"
                  @click="act('remove')">
            {{ $t('builder.python.remove') }}
          </button>
        </template>
      </div>
      <p v-if="!status.may_change && !status.installed" class="hint-text m-0">{{ $t('builder.python.no_right') }}</p>
      <p v-if="busy" class="loading-state m-0">{{ $t('builder.python.checking') }}</p>
    </template>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import api from '@/services/api'
import { stopPythons } from '@/utils/addons/addonRunner'

const emit = defineEmits(['ready'])
const { t, te } = useI18n()

const status = ref(null)
const busy = ref(false)
const failure = ref('')
let timer = null

const megabytes = (bytes) => `${Math.round((Number(bytes) || 0) / 1e6)} MB`
const running = computed(() => status.value?.job.state === 'running')
const libraries = computed(() =>
  [`Python ${status.value.python}`, ...status.value.libraries.map((entry) => `${entry.name} ${entry.version}`)].join(' · ')
)
const exportUrl = `${api.defaults.baseURL}analysis/python/export/`
const words = (code) => (te(`builder.python.problems.${code}`) ? t(`builder.python.problems.${code}`) : t('builder.python.problems.other'))
const problem = computed(() => failure.value || (status.value?.job.state === 'failed' ? words(status.value.job.error) : ''))

const take = (data) => {
  const before = status.value?.installed
  status.value = data
  clearTimeout(timer)
  if (data.job.state === 'running') timer = setTimeout(load, 700)
  if (data.installed && before === false) emit('ready')
}
async function load () {
  try {
    take((await api.get('analysis/python/', { hideToast: true })).data)
  } catch {
    timer = setTimeout(load, 3000)
  }
}
const send = async (body, options = {}) => {
  busy.value = true
  failure.value = ''
  try {
    take((await api.post('analysis/python/change/', body, { timeout: 0, hideToast: true, ...options })).data)
  } catch (error) {
    failure.value = words(error?.response?.data?.code || 'other')
  } finally {
    busy.value = false
  }
}
const act = async (action) => {
  if (action === 'remove') stopPythons()
  await send({ action })
}
const upload = async (event) => {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  const body = new FormData()
  body.append('file', file)
  await send(body, { headers: { 'Content-Type': 'multipart/form-data' } })
}
onMounted(load)
onBeforeUnmount(() => clearTimeout(timer))
</script>

<style scoped>
.python-pack { display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--space-2); padding: var(--space-3); border: 1px solid var(--border);
  border-radius: var(--radius); background: var(--surface); }
.pack-head { display: flex; flex-wrap: wrap; gap: var(--space-1) var(--space-3); align-items: baseline; }
.pack-title { font-weight: var(--fw-semibold); display: inline-flex; gap: var(--space-2); align-items: center; }
.pack-actions { display: flex; flex-wrap: wrap; gap: var(--space-2); }
.python-pack progress { width: 100%; accent-color: var(--accent); }
.file-button { cursor: pointer; display: inline-flex; align-items: center; gap: var(--space-1); }
.file-button:focus-within { box-shadow: var(--focus-ring); }
.error-text { color: var(--danger-text); }
</style>
