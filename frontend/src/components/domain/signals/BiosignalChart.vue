<template>
  <div class="biosignal-chart">
    <div v-if="loading" class="text-muted chart-placeholder">{{ $t('common.loading') }}</div>
    <div v-else-if="error" class="text-danger chart-placeholder">{{ error }}</div>
    <div v-else-if="!data || !data.points.length" class="text-muted chart-placeholder">{{ $t('views.biosignal.no_samples') }}</div>
    <template v-else>
      <div class="chart-box">
        <Scatter :data="chartData" :options="chartOptions"
                 :aria-label="$t('views.biosignal.chart_label', { name: modalityName(stream.modality, $t) })" role="img" />
      </div>
      <p v-if="data.downsampled" class="chart-note">
        {{ $t('views.biosignal.downsampled', { shown: data.points.length, total: data.total_samples }) }}
      </p>
      <details v-if="data.markers.length" class="marker-list">
        <summary>{{ $t('views.biosignal.markers_count', { count: data.markers.length }) }}</summary>
        <table class="report-table">
          <thead>
            <tr>
              <th class="col-15">{{ $t('views.biosignal.marker_time') }}</th>
              <th class="col-25">{{ $t('views.report.run_playlist') }}</th>
              <th class="col-45">{{ $t('views.biosignal.marker') }}</th>
              <th class="col-15">{{ $t('common.status') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="marker in data.markers" :key="`${marker.run_id}-${marker.sequence}`">
              <td>{{ formatElapsed(marker.s) }}</td>
              <td>{{ marker.playlist || '-' }}</td>
              <td>{{ markerLabel(marker) }}</td>
              <td>{{ marker.status || '-' }}</td>
            </tr>
          </tbody>
        </table>
      </details>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { modalityName } from '@/utils/signals/modalities'
import { Scatter } from 'vue-chartjs'
import { Chart as ChartJS, LinearScale, PointElement, LineElement, LineController, ScatterController, Tooltip, Legend } from 'chart.js'
import api from '@/services/api'
import { useChartColours } from '@/composables/useChartColours'
import { shownNumber } from '@/utils/numberText'
import { buildChartData, formatElapsed, markerLabel } from '@/utils/signals/biosignal'
import { themed } from '@/utils/ui/chartTheme'
import { latestOnly } from '@/utils/latest'

ChartJS.register(LinearScale, PointElement, LineElement, LineController, ScatterController, Tooltip, Legend)

const props = defineProps({
  stream: { type: Object, required: true }
})

const { t } = useI18n()
const data = ref(null)
const loading = ref(false)
const error = ref('')

const ask = latestOnly()
const load = async () => {
  const isLatest = ask()
  loading.value = true
  error.value = ''
  try {
    const response = await api.get(`biosignal-streams/${props.stream.id}/data/`)
    if (isLatest()) data.value = response.data
  } catch {
    if (isLatest()) error.value = t('views.biosignal.load_error')
  } finally {
    if (isLatest()) loading.value = false
  }
}

const chartData = computed(() => buildChartData(data.value, {
  signalLabel: `${modalityName(props.stream.modality, t)}${props.stream.unit ? ` (${props.stream.unit})` : ''}`,
  markerLabelText: t('views.biosignal.markers')
}))

const colours = useChartColours()
const chartOptions = computed(() => themed({
  responsive: true,
  maintainAspectRatio: false,
  animation: false,
  showLine: false,
  scales: {
    x: {
      type: 'linear',
      title: { display: true, text: t('views.biosignal.axis_time') },
      ticks: { callback: (value) => formatElapsed(value) }
    },
    y: { title: { display: true, text: props.stream.unit || '' }, grid: { color: 'rgba(148, 163, 184, 0.25)' } }
  },
  plugins: {
    legend: { display: true, position: 'bottom' },
    tooltip: {
      callbacks: {
        title: (items) => (items.length ? formatElapsed(items[0].parsed.x) : ''),
        label: (item) => (item.raw && item.raw.label
          ? item.raw.label
          : `${shownNumber(item.parsed.y)} ${props.stream.unit || ''}`.trim())
      }
    }
  }
}, colours.value))

onMounted(load)
watch(() => props.stream.id, load)
</script>

<style scoped>
.chart-box { height: 280px; }
.chart-placeholder { padding: var(--space-4) 0; font-style: italic; }
.chart-note { font-size: var(--fs-xs); color: var(--text-muted); margin: var(--space-2) 0 0; }
.marker-list { margin-top: var(--space-3); }
.marker-list summary { cursor: pointer; font-size: var(--fs-sm); color: var(--text-2); }
</style>
