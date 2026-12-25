<template>
  <div class="builder-chart-box">
    <div ref="box" class="builder-chart" data-testid="builder-chart" :data-kind="kind">
      <component :is="CHARTS[kind] || Bar" ref="drawn" :data="chartData" :options="options" role="img" :aria-label="label" />
    </div>
    <button v-if="saveable" type="button" class="btn-link chart-save" data-testid="chart-save" @click="save">
      <AppIcon name="download" /> {{ $t('builder.chart.save_image') }}
    </button>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { Bar, Line, Scatter } from 'vue-chartjs'
import {
  BarController, BarElement, CategoryScale, Chart as ChartJS, Colors, Legend, LinearScale, LineController, LineElement,
  PointElement, ScatterController, Tooltip
} from 'chart.js'
import { useChartColours } from '@/composables/useChartColours'
import { canvasCopy, copyToPng, imageFileName, registerPicture } from '@/utils/chartImage'
import { chartColours, themed, withLightTheme } from '@/utils/chartTheme'
import { downloadBlob } from '@/utils/files'

ChartJS.register(BarController, BarElement, CategoryScale, Colors, Legend, LinearScale, LineController, LineElement, PointElement,
  ScatterController, Tooltip)

const CHARTS = { scatter: Scatter, line: Line }

const props = defineProps({
  chart: { type: Object, required: true },
  kind: { type: String, default: 'bar' },
  label: { type: String, default: '' },
  yTitle: { type: String, default: '' },
  xTitle: { type: String, default: '' },
  saveable: { type: Boolean, default: true }
})

const box = ref(null)
const drawn = ref(null)
const colours = useChartColours()

const COLOURS = ['#3b82f6', '#f59e0b', '#10b981', '#ef4444', '#8b5cf6', '#14b8a6', '#ec4899', '#84cc16']
const scatterSets = () => props.chart.datasets.flatMap((set, index) => {
  const colour = COLOURS[index % COLOURS.length]
  const fit = props.chart.fits?.[index]
  const points = { label: set.label || props.yTitle, data: set.data, backgroundColor: `${colour}99`, borderColor: colour, pointRadius: 4 }
  if (!fit || fit.r === null || fit.from === fit.to) return [points]
  const at = (x) => ({ x, y: fit.intercept + fit.slope * x })
  return [points, { type: 'line', label: '', data: [at(fit.from), at(fit.to)], borderColor: colour, borderWidth: 1.5, borderDash: [6, 4],
    pointRadius: 0, fit: true }]
})

const chartData = computed(() => (props.kind === 'scatter' ? { datasets: scatterSets() } : {
  labels: props.chart.labels,
  datasets: props.chart.datasets.map(set => ({ ...set, label: set.label || props.yTitle, spanGaps: true,
    ...(props.kind === 'hist' ? { categoryPercentage: 1, barPercentage: 0.96 } : {}),
    ...(props.chart.labels.length > 60 ? { pointRadius: 0, borderWidth: 1.5 } : {}) }))
}))
const plainOptions = computed(() => ({
  responsive: true,
  maintainAspectRatio: false,
  animation: false,
  plugins: {
    legend: { display: props.chart.datasets.length > 1, labels: { filter: (item, data) => !data.datasets[item.datasetIndex]?.fit } },
    colors: { enabled: props.kind !== 'scatter', forceOverride: true }
  },
  scales: {
    x: { ...(props.kind === 'scatter' ? { type: 'linear' } : {}), title: { display: Boolean(props.xTitle), text: props.xTitle },
      ticks: { maxTicksLimit: 12 } },
    y: { beginAtZero: ['bar', 'hist'].includes(props.kind), title: { display: Boolean(props.yTitle), text: props.yTitle },
      ...(props.kind === 'hist' ? { ticks: { precision: 0 } } : {}) }
  }
}))
const options = computed(() => themed(plainOptions.value, colours.value))

const picture = () => {
  const chart = drawn.value?.chart
  if (!chart) return Promise.resolve(null)
  const light = withLightTheme(box.value, () => chartColours(box.value))
  chart.options = themed(plainOptions.value, light)
  chart.update('none')
  const copy = canvasCopy(chart.canvas)
  chart.options = options.value
  chart.update('none')
  return copyToPng(copy)
}
const save = async () => {
  const blob = await picture()
  if (blob) downloadBlob(blob, imageFileName(props.label))
}
onMounted(() => registerPicture(box.value, picture))
onBeforeUnmount(() => registerPicture(box.value, null))
</script>

<style scoped>
.builder-chart { position: relative; height: 18rem; margin-top: var(--space-3); }
.chart-save { font-size: var(--fs-sm); }
</style>
