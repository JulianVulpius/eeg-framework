<template>
  <BaseModal :isOpen="isOpen" :title="$t('lsl.viewer.title', { file: recording?.name || '' })" :confirmDiscard="false" customClass="large-modal"
             @close="$emit('close')">
    <p class="hint m-0">{{ $t('lsl.viewer.intro') }}</p>

    <form class="viewer-settings" @submit.prevent="load">
      <div class="form-group">
        <label for="xdf-stream">{{ $t('lsl.viewer.stream') }}</label>
        <select id="xdf-stream" v-model="streamId" class="form-control" @change="onStreamChange">
          <option v-for="stream in streams" :key="stream.id" :value="stream.id">{{ streamLabel(stream, $t('lsl.irregular')) }}</option>
        </select>
      </div>
      <div v-if="overview && overview.marker_streams.length > 1" class="form-group">
        <label for="xdf-markers">{{ $t('lsl.viewer.marker_stream') }}</label>
        <select id="xdf-markers" v-model="markerStreamId" class="form-control" @change="load">
          <option v-for="stream in overview.marker_streams" :key="stream.id" :value="stream.id">{{ stream.name }}</option>
        </select>
      </div>
      <button type="submit" class="btn-secondary" :disabled="loading"><AppIcon name="refresh" /> {{ $t('lsl.viewer.reload') }}</button>
      <button type="button" class="btn-secondary" :disabled="loading || !overview || downloading" @click="download">
        <AppIcon name="download" /> {{ $t('lsl.viewer.download') }}
      </button>
    </form>

    <fieldset v-if="overview && overview.stream.channel_count > 1" class="channel-pick">
      <legend>{{ $t('lsl.viewer.channels', { max: MAX_CHANNELS }) }}</legend>
      <label v-for="(name, i) in overview.stream.channels" :key="i" class="channel-option">
        <input type="checkbox" :checked="picked.includes(i)" :disabled="loading || (!picked.includes(i) && picked.length >= MAX_CHANNELS)"
               @change="onToggle(i)" />
        {{ name }}
      </label>
    </fieldset>

    <div v-if="overview && shown" class="window-bar" role="group" :aria-label="$t('lsl.viewer.window')">
      <button type="button" class="btn-secondary btn-sm" :disabled="loading || atStart" :title="$t('lsl.viewer.pan_left')"
              :aria-label="$t('lsl.viewer.pan_left')" @click="pan(-0.5)">
        <AppIcon name="chevronLeft" />
      </button>
      <button type="button" class="btn-secondary btn-sm" :disabled="loading || atMinimum" :title="$t('lsl.viewer.zoom_in')"
              :aria-label="$t('lsl.viewer.zoom_in')" @click="zoom(0.5)">
        <AppIcon name="plus" />
      </button>
      <button type="button" class="btn-secondary btn-sm" :disabled="loading || whole" :title="$t('lsl.viewer.zoom_out')"
              :aria-label="$t('lsl.viewer.zoom_out')" @click="zoom(2)">
        <AppIcon name="minus" />
      </button>
      <button type="button" class="btn-secondary btn-sm" :disabled="loading || atEnd" :title="$t('lsl.viewer.pan_right')"
              :aria-label="$t('lsl.viewer.pan_right')" @click="pan(0.5)">
        <AppIcon name="chevronRight" />
      </button>
      <button type="button" class="btn-secondary btn-sm" :disabled="loading || whole" @click="resetWindow">{{ $t('lsl.viewer.whole') }}</button>
      <form class="window-form" @submit.prevent="applyInput">
        <label for="xdf-from">{{ $t('lsl.viewer.from') }}</label>
        <input id="xdf-from" v-model.number="windowInput.start" type="number" step="0.1" class="form-control" />
        <label for="xdf-to">{{ $t('lsl.viewer.to') }}</label>
        <input id="xdf-to" v-model.number="windowInput.end" type="number" step="0.1" class="form-control" />
        <button type="submit" class="btn-secondary btn-sm" :disabled="loading">{{ $t('lsl.viewer.show') }}</button>
      </form>
      <span class="hint m-0" aria-live="polite">
        {{ $t('lsl.viewer.window_info', { from: formatSeconds(shown.start, 2), to: formatSeconds(shown.end, 2) }) }}
      </span>
    </div>

    <p v-if="loading" class="loading-state">{{ $t('lsl.viewer.loading') }}</p>
    <p v-else-if="error" class="note note-danger" role="alert">{{ error }}</p>

    <template v-else-if="overview">
      <p v-if="overview.missing_samples" class="note note-warning">{{ $t('lsl.viewer.damaged', { n: overview.missing_samples }) }}</p>
      <div v-for="(series, i) in overview.series" :key="series.channel" class="channel-chart">
        <div class="channel-label">{{ series.label }}</div>
        <div class="chart-box">
          <Line
            :data="{ datasets: channelDatasets(overview, i, colors) }"
            :options="chartOptions(i === overview.series.length - 1)"
            :plugins="[markerPlugin]"
            role="img"
            :aria-label="$t('lsl.viewer.chart_label', { channel: series.label, stream: overview.stream.name })"
          />
        </div>
      </div>
      <p class="hint">{{ $t('lsl.viewer.legend', { markers: overview.markers.length }) }}</p>

      <h3 class="segments-title">{{ $t('lsl.viewer.segments_title') }}</h3>
      <p class="hint m-0">{{ overview.markers.length ? $t('lsl.viewer.segments_hint') : $t('lsl.viewer.no_markers') }}</p>
      <div class="table-wrap">
        <table class="report-table">
          <thead>
            <tr>
              <th>#</th>
              <th>{{ $t('lsl.viewer.marker') }}</th>
              <th>{{ $t('lsl.viewer.time') }}</th>
              <th>{{ $t('lsl.viewer.duration') }}</th>
              <th v-for="series in overview.series" :key="series.channel" class="num">Ø {{ series.label }}</th>
              <th><span class="sr-only">{{ $t('lsl.viewer.zoom_segment') }}</span></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="segment in overview.segments" :key="segment.index">
              <td>{{ segment.index }}</td>
              <td>
                <span v-if="segment.marker === null" class="text-muted">{{ $t('lsl.viewer.before_first') }}</span>
                <template v-else><code>{{ segment.marker }}</code><small v-if="segment.label" class="d-block">{{ segment.label }}</small></template>
              </td>
              <td class="mono">{{ $t('common.range', { from: formatSeconds(segment.start_s), to: formatSeconds(segment.end_s) }) }}</td>
              <td class="mono">{{ formatSeconds(segmentDuration(segment)) }}</td>
              <td v-for="(mean, k) in segment.mean" :key="k" class="mono num">{{ formatValue(mean) }}</td>
              <td>
                <button type="button" class="btn-secondary btn-sm" :disabled="loading || segmentDuration(segment) <= 0"
                        :title="$t('lsl.viewer.zoom_segment')" :aria-label="$t('lsl.viewer.zoom_segment_n', { n: segment.index })"
                        @click="zoomToSegment(segment)"><AppIcon name="search" /></button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-if="overview.segments_truncated" class="hint">{{ $t('lsl.viewer.segments_truncated') }}</p>

      <section v-if="bandsPossible" class="bands-section" aria-labelledby="bands-title">
        <h3 id="bands-title" class="segments-title">{{ $t('lsl.bands.title') }}</h3>
        <p class="hint m-0">{{ $t('lsl.bands.intro') }}</p>
        <p v-if="lab.custom.value" class="hint m-0" data-testid="bands-own-hint"><IconText :text="$t('lsl.bands.own_hint')" /></p>
        <div class="viewer-settings">
          <div class="form-group narrow">
            <label for="band-window">{{ $t('lsl.bands.window') }}</label>
            <select id="band-window" v-model.number="bandWindow" class="form-control" :disabled="bandsLoading">
              <option v-for="window in BAND_WINDOWS" :key="window" :value="window">{{ $t('lsl.bands.window_option', { s: window, hz: 1 / window }) }}</option>
            </select>
          </div>
          <button type="button" class="btn-primary" :disabled="bandsLoading || loading" @click="loadBands">
            {{ bandsLoading ? $t('lsl.bands.computing') : $t('lsl.bands.compute') }}
          </button>
          <template v-if="bands">
            <div class="form-group narrow">
              <label for="band-key">{{ $t('lsl.bands.band') }}</label>
              <select id="band-key" v-model="bandKey" class="form-control">
                <option v-for="band in shownBands" :key="band.key" :value="band.key">{{ bandName(band, $t) }} ({{ bandRange(band, $t) }})</option>
              </select>
            </div>
            <fieldset class="scale-pick">
              <legend>{{ $t('lsl.bands.scale') }}</legend>
              <label>
                <input v-model="bandRelative" type="radio" name="band-scale" :value="true" />
                {{ $t(bands.custom_bands ? 'lsl.bands.relative_own' : 'lsl.bands.relative') }}
              </label>
              <label>
                <input v-model="bandRelative" type="radio" name="band-scale" :value="false" />
                {{ $t('lsl.bands.absolute', { unit: bands.unit || $t('lsl.bands.unit_squared') }) }}
              </label>
            </fieldset>
            <button type="button" class="btn-secondary" :disabled="bandsDownloading" @click="downloadBands">
              <AppIcon name="download" /> {{ $t('lsl.bands.download') }}
            </button>
          </template>
        </div>
        <p v-if="bandsError" class="note note-danger" role="alert">{{ bandsError }}</p>
        <template v-if="bands">
          <div class="table-wrap">
            <table class="report-table">
              <caption class="sr-only">{{ $t('lsl.bands.caption', { band: bandName(shownBands.find(b => b.key === bandKey), $t) }) }}</caption>
              <thead>
                <tr>
                  <th>#</th>
                  <th>{{ $t('lsl.viewer.marker') }}</th>
                  <th>{{ $t('lsl.viewer.time') }}</th>
                  <th v-for="(label, k) in bands.labels" :key="k" class="num">{{ label }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="segment in bands.segments" :key="segment.index">
                  <td>{{ segment.index }}</td>
                  <td>
                    <span v-if="segment.marker === null" class="text-muted">{{ $t('lsl.viewer.before_first') }}</span>
                    <template v-else>
                      <code>{{ segment.marker }}</code><small v-if="segment.label" class="d-block">{{ segment.label }}</small>
                    </template>
                  </td>
                  <td class="mono">{{ $t('common.range', { from: formatSeconds(segment.start_s), to: formatSeconds(segment.end_s) }) }}</td>
                  <td v-for="(label, k) in bands.labels" :key="k" class="mono num" :title="segment.windows ? '' : $t('lsl.bands.too_short')">
                    {{ formatBand(bandValue(segment, k, bandKey, bandRelative, shownBands), bandRelative) }}
                  </td>
                </tr>
                <tr class="total-row">
                  <td colspan="3">{{ $t('lsl.bands.whole') }}</td>
                  <td v-for="(label, k) in bands.labels" :key="k" class="mono num">
                    {{ formatBand(bandValue(bands.whole, k, bandKey, bandRelative, shownBands), bandRelative) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <p class="hint">{{ $t('lsl.bands.hint', { window: bands.window_s, resolution: bands.resolution_hz }) }}</p>
          <p v-if="bands.segments_truncated" class="hint">{{ $t('lsl.viewer.segments_truncated') }}</p>
        </template>
      </section>
    </template>
  </BaseModal>
</template>

<script setup>
import IconText from '@/components/ui/IconText.vue'
import { computed, reactive, ref, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import { Line } from 'vue-chartjs'
import { Chart as ChartJS, Filler, LinearScale, LineController, LineElement, PointElement, Tooltip } from 'chart.js'
import api, { apiErrorMessage, reportApiError } from '@/services/api'
import BaseModal from '@/components/ui/BaseModal.vue'
import { streamLabel } from '@/utils/lsl'
import { downloadBlob } from '@/utils/files'
import { latestOnly } from '@/utils/latest'
import {
  MAX_CHANNELS, MIN_WINDOW_S, axisDecimals, channelDatasets, channelParam, clampWindow, defaultStream,
  formatSeconds, formatValue, fullRange, isFullWindow, numericStreams, panWindow, segmentDuration,
  segmentWindow, shownWindow, toggleChannel, windowParams, zoomWindow
} from '@/utils/xdfViewer'
import {
  BAND_WINDOWS, DEFAULT_BAND_WINDOW, bandList, bandName, bandParams, bandRange, bandValue, canComputeBands, formatBand
} from '@/utils/eegBands'
import { useBands } from '@/composables/useBands'
import { useChartColours } from '@/composables/useChartColours'
import { theme } from '@/composables/useTheme'
import { themed } from '@/utils/chartTheme'

ChartJS.register(LinearScale, PointElement, LineElement, LineController, Filler, Tooltip)

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  recording: { type: Object, default: null }
})
defineEmits(['close'])

const { t, te } = useI18n()
const streams = computed(() => numericStreams(props.recording?.lsl?.streams))
const streamId = ref(null)
const markerStreamId = ref(null)
const picked = ref([])
const overview = ref(null)
const loading = ref(false)
const downloading = ref(false)
const error = ref('')
const windowRange = ref(null)
const windowInput = reactive({ start: null, end: null })
const bands = ref(null)
const bandsLoading = ref(false)
const bandsDownloading = ref(false)
const bandsError = ref('')
const bandWindow = ref(DEFAULT_BAND_WINDOW)
const bandKey = ref('alpha')
const bandRelative = ref(true)
const lab = useBands()
const bandsPossible = computed(() => canComputeBands(overview.value?.stream, lab.bands.value))
const shownBands = computed(() => bandList(bands.value))

const full = computed(() => fullRange(overview.value))
const shown = computed(() => shownWindow(overview.value))
const whole = computed(() => isFullWindow(shown.value, full.value))
const atStart = computed(() => !shown.value || shown.value.start - full.value.start <= 0.001)
const atEnd = computed(() => !shown.value || full.value.end - shown.value.end <= 0.001)
const atMinimum = computed(() => !shown.value || shown.value.end - shown.value.start <= MIN_WINDOW_S + 0.0001)

const cssVar = (name, fallback) => {
  if (typeof window === 'undefined') return fallback
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback
}
const themeColours = useChartColours()
const colors = computed(() => ({
  theme: theme.value,
  line: cssVar('--accent', '#3b82f6'),
  band: 'rgba(100, 116, 139, 0.22)',
  marker: cssVar('--warning', '#d97706'),
  grid: 'rgba(148, 163, 184, 0.25)'
}))

const markerPlugin = {
  id: 'xdfMarkers',
  afterDatasetsDraw(chart) {
    const markers = overview.value?.markers || []
    const { ctx, chartArea, scales } = chart
    if (!markers.length || !scales.x) return
    ctx.save()
    ctx.strokeStyle = colors.value.marker
    ctx.lineWidth = 1
    ctx.setLineDash([4, 3])
    for (const marker of markers) {
      const x = scales.x.getPixelForValue(marker.rel)
      if (x < chartArea.left || x > chartArea.right) continue
      ctx.beginPath()
      ctx.moveTo(x, chartArea.top)
      ctx.lineTo(x, chartArea.bottom)
      ctx.stroke()
    }
    ctx.restore()
  }
}

const chartOptions = (showAxis) => themed({
  responsive: true,
  maintainAspectRatio: false,
  animation: false,
  parsing: false,
  normalized: true,
  scales: {
    x: {
      type: 'linear',
      min: shown.value?.start,
      max: shown.value?.end,
      ticks: { display: showAxis, callback: (value) => formatSeconds(value, axisDecimals(shown.value)), maxTicksLimit: 10 },
      grid: { color: colors.value.grid }
    },
    y: { ticks: { maxTicksLimit: 3 }, grid: { color: colors.value.grid } }
  },
  plugins: {
    legend: { display: false },
    tooltip: {
      filter: (item) => item.datasetIndex === 2,
      callbacks: {
        title: (items) => (items.length ? formatSeconds(items[0].parsed.x, axisDecimals(shown.value) + 1) : ''),
        label: (item) => `${item.dataset.label}: ${formatValue(item.parsed.y)}`
      }
    }
  }
}, themeColours.value)

const params = () => ({
  stream: streamId.value,
  channels: channelParam(picked.value) || undefined,
  markers: markerStreamId.value || undefined
})

const askBands = latestOnly()
const resetBands = () => {
  askBands()
  bands.value = null
  bandsError.value = ''
  bandsLoading.value = false
}

const bandQuery = () => bandParams({
  stream: streamId.value, channels: picked.value, markers: markerStreamId.value, window: bandWindow.value
})

const bandErrorText = (problem) => {
  const code = problem?.response?.data?.error_code
  return code && te(`lsl.bands.error_${code}`) ? t(`lsl.bands.error_${code}`) : apiErrorMessage(problem, t('common.error_loading'))
}

const loadBands = async () => {
  if (!props.recording || streamId.value === null) return
  const isLatest = askBands()
  bandsLoading.value = true
  bandsError.value = ''
  try {
    const response = await api.get(`recordings/${props.recording.id}/xdf-bands/`, { params: bandQuery(), timeout: 300000 })
    if (!isLatest()) return
    bands.value = response.data
    if (!shownBands.value.some(band => band.key === bandKey.value)) {
      bandKey.value = (shownBands.value.find(band => band.key === 'alpha') || shownBands.value[0]).key
    }
  } catch (problem) {
    if (!isLatest()) return
    bands.value = null
    bandsError.value = bandErrorText(problem)
  } finally {
    if (isLatest()) bandsLoading.value = false
  }
}

const downloadBands = async () => {
  bandsDownloading.value = true
  try {
    const response = await api.get(`recordings/${props.recording.id}/xdf-bands/`, {
      params: { ...bandQuery(), download: 1 }, responseType: 'blob', timeout: 300000
    })
    const stem = (props.recording.name || 'recording').replace(/\.[^.]+$/, '')
    downloadBlob(response.data, `bandpower_${stem}_${bands.value?.stream?.name || 'stream'}.csv`)
  } catch (problem) {
    reportApiError(problem)
  } finally {
    bandsDownloading.value = false
  }
}

const selectionOf = (view) => view && JSON.stringify([view.stream?.id, view.marker_stream?.id, view.picked])
const askOverview = latestOnly()
const load = async () => {
  const isLatest = askOverview()
  if (!props.recording || streamId.value === null) return
  loading.value = true
  error.value = ''
  try {
    const query = { ...params(), ...windowParams(windowRange.value, full.value) }
    const response = await api.get(`recordings/${props.recording.id}/xdf-stream/`, { params: query, timeout: 120000 })
    if (!isLatest()) return
    if (selectionOf(bands.value) !== selectionOf(response.data)) resetBands()
    overview.value = response.data
    picked.value = response.data.picked
    markerStreamId.value = response.data.marker_stream?.id ?? null
    const win = shownWindow(response.data)
    windowInput.start = Math.round(win.start * 1000) / 1000
    windowInput.end = Math.round(win.end * 1000) / 1000
  } catch (problem) {
    if (!isLatest()) return
    overview.value = null
    error.value = apiErrorMessage(problem, t('common.error_loading'))
  } finally {
    if (isLatest()) loading.value = false
  }
}

const onStreamChange = () => {
  picked.value = []
  windowRange.value = null
  load()
}

const showWindow = (win) => {
  if (!full.value) return
  windowRange.value = isFullWindow(win, full.value) ? null : win
  load()
}
const zoom = (factor) => showWindow(zoomWindow(shown.value, full.value, factor))
const pan = (share) => showWindow(panWindow(shown.value, full.value, share))
const resetWindow = () => showWindow(full.value)
const zoomToSegment = (segment) => showWindow(segmentWindow(segment, full.value))
const applyInput = () => showWindow(clampWindow({ start: windowInput.start, end: windowInput.end }, full.value))

const onToggle = (channel) => {
  picked.value = toggleChannel(picked.value, channel)
  load()
}

const download = async () => {
  downloading.value = true
  try {
    const response = await api.get(`recordings/${props.recording.id}/xdf-stream/`, {
      params: { ...params(), download: 1 }, responseType: 'blob', timeout: 120000
    })
    const stem = (props.recording.name || 'recording').replace(/\.[^.]+$/, '')
    downloadBlob(response.data, `segments_${stem}_${overview.value?.stream?.name || 'stream'}.csv`)
  } catch (problem) {
    reportApiError(problem)
  } finally {
    downloading.value = false
  }
}

watch(() => [props.isOpen, props.recording?.id], ([open]) => {
  if (open) lab.loadBands()
  if (!open) return
  overview.value = null
  picked.value = []
  markerStreamId.value = null
  windowRange.value = null
  resetBands()
  streamId.value = defaultStream(props.recording?.lsl?.streams)?.id ?? null
  load()
}, { immediate: true })
</script>

<style scoped>
.viewer-settings { display: flex; align-items: flex-end; gap: var(--space-3); flex-wrap: wrap; margin: var(--space-3) 0; }
.viewer-settings .form-group { margin-bottom: 0; min-width: 220px; }
.channel-pick { border: 1px solid var(--border); border-radius: var(--radius); padding: var(--space-2) var(--space-3); margin: 0 0 var(--space-3);
  display: flex; flex-wrap: wrap; gap: 4px var(--space-3); }
.channel-pick legend { font-size: var(--fs-xs); color: var(--text-muted); padding: 0 4px; }
.channel-option { display: flex; align-items: center; gap: 4px; font-size: var(--fs-sm); font-weight: normal; cursor: pointer; }
.channel-chart { display: grid; grid-template-columns: 70px 1fr; align-items: center; gap: var(--space-2); }
.channel-label { font-size: var(--fs-xs); color: var(--text-2); text-align: right; word-break: break-all; }
.chart-box { height: 110px; }
.window-bar { display: flex; align-items: center; flex-wrap: wrap; gap: var(--space-2); margin: 0 0 var(--space-3); }
.window-form { display: flex; align-items: center; gap: var(--space-2); flex-wrap: wrap; }
.window-form label { margin: 0; font-size: var(--fs-sm); font-weight: normal; }
.window-form input { width: 7.5em; }
.segments-title { font-size: var(--fs-md); margin: var(--space-4) 0 var(--space-1); }
.table-wrap { max-height: 40vh; overflow: auto; margin-top: var(--space-2); }
.mono { font-variant-numeric: tabular-nums; white-space: nowrap; }
.num { text-align: right; }
.bands-section { border-top: 1px solid var(--border); margin-top: var(--space-4); }
.viewer-settings .form-group.narrow { min-width: 160px; }
.scale-pick { border: 0; padding: 0; margin: 0; display: flex; gap: var(--space-3); align-items: center; flex-wrap: wrap; }
.scale-pick legend { font-size: var(--fs-xs); color: var(--text-muted); padding: 0; margin-bottom: 2px; }
.scale-pick label { display: flex; align-items: center; gap: 4px; font-weight: normal; margin: 0; }
.total-row td { font-weight: var(--fw-semibold); border-top: 2px solid var(--border); }
</style>
