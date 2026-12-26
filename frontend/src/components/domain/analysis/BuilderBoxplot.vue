<template>
  <figure ref="figure" class="builder-boxplot" :data-testid="means ? 'builder-means' : 'builder-boxplot'">
    <svg ref="picture" class="plot" :viewBox="`0 0 ${WIDTH} ${HEIGHT}`" role="img" :aria-label="label" preserveAspectRatio="xMidYMid meet">
      <g class="axis">
        <template v-for="tick in ticks" :key="tick">
          <line :x1="LEFT" :x2="WIDTH - RIGHT" :y1="y(tick)" :y2="y(tick)" class="grid" />
          <text :x="LEFT - 8" :y="y(tick)" class="tick" text-anchor="end" dominant-baseline="middle">{{ format(tick) }}</text>
        </template>
        <line :x1="LEFT" :x2="LEFT" :y1="TOP" :y2="HEIGHT - BOTTOM" class="rule" />
        <line :x1="LEFT" :x2="WIDTH - RIGHT" :y1="HEIGHT - BOTTOM" :y2="HEIGHT - BOTTOM" class="rule" />
        <text v-if="yTitle" :transform="`translate(14 ${(TOP + HEIGHT - BOTTOM) / 2}) rotate(-90)`" class="title" text-anchor="middle">{{ yTitle }}</text>
        <text v-if="xTitle" :x="(LEFT + WIDTH - RIGHT) / 2" :y="HEIGHT - 6" class="title" text-anchor="middle">{{ xTitle }}</text>
      </g>
      <text v-for="(name, i) in chart.labels" :key="`l${i}`" :x="bandStart(i) + band / 2" :y="HEIGHT - BOTTOM + 16" class="tick" text-anchor="middle">
        {{ short(name) }}<title>{{ name }}</title>
      </text>
      <g v-for="box in drawn" :key="`${box.x}|${box.series}`" class="box" :style="{ color: box.color }" data-testid="boxplot-box">
        <title>{{ describe(box) }}</title>
        <template v-if="means">
          <line :x1="box.cx" :x2="box.cx" :y1="y(box.high)" :y2="y(box.low)" class="whisker" />
          <line :x1="box.cx - box.w / 5" :x2="box.cx + box.w / 5" :y1="y(box.high)" :y2="y(box.high)" class="whisker" />
          <line :x1="box.cx - box.w / 5" :x2="box.cx + box.w / 5" :y1="y(box.low)" :y2="y(box.low)" class="whisker" />
          <circle :cx="box.cx" :cy="y(box.mean)" r="5" class="mean" />
        </template>
        <template v-else>
        <line :x1="box.cx" :x2="box.cx" :y1="y(box.high)" :y2="y(box.q3)" class="whisker" />
        <line :x1="box.cx" :x2="box.cx" :y1="y(box.q1)" :y2="y(box.low)" class="whisker" />
        <line :x1="box.cx - box.w / 4" :x2="box.cx + box.w / 4" :y1="y(box.high)" :y2="y(box.high)" class="whisker" />
        <line :x1="box.cx - box.w / 4" :x2="box.cx + box.w / 4" :y1="y(box.low)" :y2="y(box.low)" class="whisker" />
        <rect :x="box.cx - box.w / 2" :y="y(box.q3)" :width="box.w" :height="Math.max(1, y(box.q1) - y(box.q3))" class="body" />
        <line :x1="box.cx - box.w / 2" :x2="box.cx + box.w / 2" :y1="y(box.median)" :y2="y(box.median)" class="median" />
        <circle v-for="(value, k) in box.outliers.slice(0, 40)" :key="k" :cx="box.cx" :cy="y(value)" r="3" class="outlier" />
        </template>
      </g>
    </svg>
    <figcaption v-if="legend.length > 1" class="legend">
      <span v-for="entry in legend" :key="entry.name" class="legend-item">
        <span class="swatch" :style="{ background: entry.color }"></span>{{ entry.name }}
      </span>
    </figcaption>
    <button type="button" class="btn-link chart-save" data-testid="chart-save" @click="save">
      <AppIcon name="download" /> {{ $t('builder.chart.save_image') }}
    </button>
  </figure>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import { niceTicks } from '@/utils/analysis'
import { imageFileName, registerPicture, standaloneSvg, svgCopyToPng } from '@/utils/files/chartImage'
import { withLightTheme } from '@/utils/ui/chartTheme'
import { downloadBlob } from '@/utils/files/files'

const props = defineProps({
  chart: { type: Object, required: true },
  label: { type: String, default: '' },
  yTitle: { type: String, default: '' },
  xTitle: { type: String, default: '' }
})
const { t, locale } = useI18n()

const figure = ref(null)
const picture = ref(null)
const makePicture = () => (picture.value
  ? svgCopyToPng(withLightTheme(figure.value, () => standaloneSvg(picture.value)))
  : Promise.resolve(null))
const save = async () => {
  const blob = await makePicture()
  if (blob) downloadBlob(blob, imageFileName(props.label))
}
onMounted(() => registerPicture(figure.value, makePicture))
onBeforeUnmount(() => registerPicture(figure.value, null))

const WIDTH = 720
const HEIGHT = 300
const LEFT = 62
const RIGHT = 12
const TOP = 12
const BOTTOM = 44
const COLORS = ['#3b82f6', '#f59e0b', '#10b981', '#ef4444', '#8b5cf6', '#14b8a6', '#ec4899', '#84cc16']

const means = computed(() => props.chart.kind === 'means')
const ticks = computed(() => {
  const values = props.chart.boxes.flatMap(box => (means.value ? [box.low, box.high] : [box.min, box.max]))
  return values.length ? niceTicks(Math.min(...values), Math.max(...values)) : [0, 1]
})
const y = (value) => {
  const low = ticks.value[0]
  const high = ticks.value[ticks.value.length - 1]
  return HEIGHT - BOTTOM - ((value - low) / (high - low || 1)) * (HEIGHT - BOTTOM - TOP)
}
const band = computed(() => (WIDTH - LEFT - RIGHT) / Math.max(1, props.chart.labels.length))
const bandStart = (index) => LEFT + index * band.value
const colorOf = (index) => COLORS[index % COLORS.length]
const legend = computed(() => props.chart.series.map((name, index) => ({ name: name || props.yTitle, color: colorOf(index) })))

const drawn = computed(() => {
  const count = Math.max(1, props.chart.series.length)
  const slot = (band.value * 0.8) / count
  const width = Math.min(70, slot * 0.8)
  return props.chart.boxes.map(box => {
    const place = props.chart.labels.indexOf(box.x)
    const series = props.chart.series.indexOf(box.series)
    return { ...box, w: width, cx: bandStart(place) + band.value * 0.1 + slot * (series + 0.5), color: colorOf(series) }
  })
})

const format = (value) => new Intl.NumberFormat(locale.value, { maximumFractionDigits: 3 }).format(Number(value))
const short = (name) => {
  const room = Math.max(4, Math.floor(band.value / 7))
  return name.length > room ? `${name.slice(0, room - 1)}…` : name
}
const describe = (box) => (means.value ? t(`builder.chart.means_title.${props.chart.error === 'ci' ? 'ci' : 'se'}`, {
  name: [box.x, box.series].filter(Boolean).join(' · '), n: box.n, mean: format(box.mean), low: format(box.low), high: format(box.high)
}) : t('builder.chart.box_title', {
  name: [box.x, box.series].filter(Boolean).join(' · '), n: box.n, median: format(box.median), q1: format(box.q1), q3: format(box.q3),
  min: format(box.min), max: format(box.max)
}))
</script>

<style scoped>
.builder-boxplot { margin: var(--space-3) 0 0; }
.plot { width: 100%; height: auto; max-height: 22rem; display: block; }
.grid { stroke: var(--border); stroke-width: 1; }
.rule { stroke: var(--text-muted); stroke-width: 1; }
.tick, .title { fill: var(--text-muted); font-size: 12px; }
.title { fill: var(--text); }
.whisker { stroke: currentColor; stroke-width: 1.5; }
.body { fill: currentColor; fill-opacity: 0.25; stroke: currentColor; stroke-width: 1.5; }
.median { stroke: currentColor; stroke-width: 3; }
.mean { fill: currentColor; stroke: none; }
.outlier { fill: none; stroke: currentColor; stroke-width: 1.5; }
.legend { display: flex; flex-wrap: wrap; gap: var(--space-3); justify-content: center; font-size: var(--fs-sm); color: var(--text-muted);
  margin-top: var(--space-1); }
.legend-item { display: inline-flex; align-items: center; gap: 6px; }
.swatch { width: 12px; height: 12px; border-radius: 2px; display: inline-block; }
.chart-save { font-size: var(--fs-sm); display: block; }
</style>
