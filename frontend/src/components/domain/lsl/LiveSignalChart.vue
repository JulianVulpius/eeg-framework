<template>
  <div ref="wrap" class="live-chart" :class="{ 'is-fill': fill, 'is-plain': plain }">
    <div class="live-head">
      <strong>{{ stream.name }}</strong>
      <small class="text-muted">
        {{ stream.channels.length }} {{ $t('lsl.live.channels') }} ·
        {{ stream.nominal_srate > 0 ? `${stream.nominal_srate} Hz` : $t('lsl.irregular') }}
        <span v-if="stream.reduced"> · {{ $t('lsl.live.reduced') }}</span>
      </small>
      <span v-if="stale" class="badge badge-warning">{{ $t('lsl.live.no_data') }}</span>
      <span v-if="battery" class="badge" :class="BATTERY_BADGES[battery]">
        {{ $t('lsl.live.battery', { n: Math.round(quality.battery) }) }}
      </span>
    </div>
    <div v-if="quality && quality.channels && quality.channels.length && !fill && !plain" class="quality-row">
      <span class="quality-title">{{ $t('lsl.live.quality_title') }}</span>
      <span v-for="channel in quality.channels" :key="channel.index" class="quality-chip" :class="`q-${channel.status}`" :title="qualityDetail(channel, quality.line_hz)">
        <span class="q-dot"
              aria-hidden="true"></span>{{ channel.label }}: {{ $t(`lsl.live.q_${channel.status}`) }}<template v-if="channel.reason"> · {{ $t(`lsl.live.q_reason_${channel.reason}`) }}</template>
      </span>
      <span class="sr-only" role="status">{{ $t('lsl.live.quality_summary', qualityCounts(quality)) }}</span>
    </div>
    <div ref="box" class="canvas-box"><canvas ref="canvas" :aria-label="`${$t('lsl.live.title')}: ${stream.name}`" role="img"></canvas></div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { batteryLevel, LIVE_WINDOW_S, qualityCounts, qualityDetail } from '@/utils/lsl'
import { drawSignals } from '@/utils/signalDrawing'

const props = defineProps({
  stream: { type: Object, required: true },
  buffer: { type: Object, required: true },
  tick: { type: Number, default: 0 },
  windowS: { type: Number, default: LIVE_WINDOW_S },
  quality: { type: Object, default: null },
  fill: { type: Boolean, default: false },
  plain: { type: Boolean, default: false }
})
const BATTERY_BADGES = { ok: 'badge-success', low: 'badge-warning', critical: 'badge-danger' }
const battery = computed(() => batteryLevel(props.quality?.battery))

const wrap = ref(null)
const canvas = ref(null)
const box = ref(null)
const stale = ref(false)
let frame = null
let observer = null
let lastData = Date.now()

const laneHeight = () => {
  const n = Math.max(1, props.stream.channels.length)
  if (props.fill && box.value) return Math.max(18, Math.floor(box.value.clientHeight / n))
  if (n === 1) return 110
  return n > 6 ? 26 : 48
}

const color = (name, fallback) => {
  const value = getComputedStyle(canvas.value).getPropertyValue(name).trim()
  return value || fallback
}

const fitCanvas = (element, width, height, ratio) => {
  const [pixelWidth, pixelHeight] = [Math.round(width * ratio), Math.round(height * ratio)]
  if (element.width === pixelWidth && element.height === pixelHeight) return
  element.width = pixelWidth
  element.height = pixelHeight
  element.style.width = `${width}px`
  element.style.height = `${height}px`
}

const draw = () => {
  frame = null
  const element = canvas.value
  if (!element || !wrap.value) return
  const { channels, unit, reduced } = props.stream
  const ratio = window.devicePixelRatio || 1
  const width = box.value.clientWidth
  const height = Math.max(1, channels.length) * laneHeight()
  fitCanvas(element, width, height, ratio)
  const ctx = element.getContext('2d')
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0)
  ctx.clearRect(0, 0, width, height)
  drawSignals(ctx, {
    width, laneHeight: laneHeight(), channels, unit: unit && unit !== 'microvolts' ? ` ${unit}` : '',
    buffer: props.buffer, windowS: props.windowS, isReduced: Boolean(reduced),
    colours: { line: color('--accent', '#2563eb'), grid: color('--border', '#d0d7de'), text: color('--text-2', '#57606a') }
  })
}

const schedule = () => {
  if (frame === null) frame = requestAnimationFrame(draw)
}

watch(() => props.tick, () => {
  lastData = Date.now()
  stale.value = false
  schedule()
})

let staleTimer = null
onMounted(() => {
  observer = new ResizeObserver(schedule)
  observer.observe(box.value)
  schedule()
  staleTimer = setInterval(() => {
    stale.value = Date.now() - lastData > (props.stream.nominal_srate > 0 ? 3000 : 15000)
  }, 1000)
})
onBeforeUnmount(() => {
  if (frame !== null) cancelAnimationFrame(frame)
  if (observer) observer.disconnect()
  clearInterval(staleTimer)
})
</script>

<style scoped>
.live-chart { border: 1px solid var(--border); border-radius: var(--radius); padding: var(--space-3); background: var(--surface); }
.live-chart.is-plain { border: none; padding: 0; background: none; }
.live-chart.is-fill { position: absolute; inset: 0; display: flex; flex-direction: column; border: none; padding: var(--space-4) var(--space-5);
  background: none; }
.is-fill .canvas-box { flex: 1 1 auto; min-height: 0; overflow: hidden; }
.live-head { display: flex; align-items: baseline; gap: var(--space-3); flex-wrap: wrap; margin-bottom: var(--space-2); }
canvas { display: block; width: 100%; }
.quality-row { display: flex; flex-wrap: wrap; align-items: center; gap: 4px var(--space-2); margin-bottom: var(--space-2); font-size: var(--fs-xs); }
.quality-title { color: var(--text-muted); margin-right: var(--space-1); }
.quality-chip { display: inline-flex; align-items: center; gap: 4px; padding: 1px 8px; border-radius: 999px; border: 1px solid var(--border);
  background: var(--surface-2); }
.q-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--text-muted); }
.q-good .q-dot { background: var(--success, #16a34a); }
.q-check .q-dot { background: var(--warning, #d97706); }
.q-bad .q-dot { background: var(--danger, #dc2626); }
.q-bad { border-color: var(--danger, #dc2626); }
.text-muted { color: var(--text-muted); }
</style>
