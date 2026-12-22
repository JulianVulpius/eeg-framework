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
      <span v-if="battery" class="badge" :class="battery === 'ok' ? 'badge-success' : (battery === 'low' ? 'badge-warning' : 'badge-danger')">
        {{ $t('lsl.live.battery', { n: Math.round(quality.battery) }) }}
      </span>
    </div>
    <div v-if="quality && quality.channels && quality.channels.length && !fill && !plain" class="quality-row">
      <span class="quality-title">{{ $t('lsl.live.quality_title') }}</span>
      <span v-for="c in quality.channels" :key="c.index" class="quality-chip" :class="`q-${c.status}`" :title="qualityDetail(c, quality.line_hz)">
        <span class="q-dot" aria-hidden="true"></span>{{ c.label }}: {{ $t(`lsl.live.q_${c.status}`) }}<template v-if="c.reason"> · {{ $t(`lsl.live.q_reason_${c.reason}`) }}</template>
      </span>
      <span class="sr-only" role="status">{{ $t('lsl.live.quality_summary', qualityCounts(quality)) }}</span>
    </div>
    <div ref="box" class="canvas-box"><canvas ref="canvas" :aria-label="`${$t('lsl.live.title')}: ${stream.name}`" role="img"></canvas></div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { batteryLevel, channelRange, LIVE_WINDOW_S, qualityCounts, qualityDetail } from '@/utils/lsl'

const props = defineProps({
  stream: { type: Object, required: true },
  buffer: { type: Object, required: true },
  tick: { type: Number, default: 0 },
  windowS: { type: Number, default: LIVE_WINDOW_S },
  quality: { type: Object, default: null },
  fill: { type: Boolean, default: false },
  plain: { type: Boolean, default: false }
})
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

const draw = () => {
  frame = null
  const el = canvas.value
  if (!el || !wrap.value) return
  const n = props.stream.channels.length
  const ratio = window.devicePixelRatio || 1
  const width = box.value.clientWidth
  const height = Math.max(1, n) * laneHeight()
  if (el.width !== Math.round(width * ratio) || el.height !== Math.round(height * ratio)) {
    el.width = Math.round(width * ratio)
    el.height = Math.round(height * ratio)
    el.style.width = `${width}px`
    el.style.height = `${height}px`
  }
  const ctx = el.getContext('2d')
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0)
  ctx.clearRect(0, 0, width, height)

  const line = color('--accent', '#2563eb')
  const grid = color('--border', '#d0d7de')
  const text = color('--text-2', '#57606a')
  const labelWidth = 64
  const valueWidth = 72
  const plotLeft = labelWidth
  const plotWidth = Math.max(10, width - labelWidth - valueWidth)
  const buffer = props.buffer
  const latest = buffer.latest
  const start = latest === null ? 0 : latest - props.windowS
  const xOf = (t) => plotLeft + ((t - start) / props.windowS) * plotWidth
  ctx.font = '11px system-ui, sans-serif'
  ctx.textBaseline = 'middle'

  for (let ch = 0; ch < n; ch++) {
    const top = ch * laneHeight()
    const h = laneHeight()
    ctx.strokeStyle = grid
    ctx.lineWidth = 1
    ctx.beginPath()
    ctx.moveTo(plotLeft, top + h - 0.5)
    ctx.lineTo(plotLeft + plotWidth, top + h - 0.5)
    ctx.stroke()
    ctx.fillStyle = text
    ctx.fillText(String(props.stream.channels[ch] || `ch${ch + 1}`).slice(0, 10), 4, top + h / 2)
    const last = buffer.last(ch)
    if (last !== null) {
      const unit = props.stream.unit && props.stream.unit !== 'microvolts' ? ` ${props.stream.unit}` : ''
      ctx.fillText(`${Math.abs(last) >= 100 ? Math.round(last) : last.toFixed(1)}${unit}`, plotLeft + plotWidth + 8, top + h / 2)
    }
    if (!buffer.size) continue
    const [low, high] = channelRange(buffer, ch)
    const yOf = (v) => top + 3 + (1 - (v - low) / (high - low)) * (h - 6)
    ctx.strokeStyle = line
    ctx.lineWidth = n === 1 ? 2 : 1
    ctx.beginPath()
    let open = false
    for (let i = 0; i < buffer.size; i++) {
      const lo = buffer.min[i]?.[ch]
      const hi = buffer.max[i]?.[ch]
      if (lo === null || lo === undefined || hi === null || hi === undefined) { open = false; continue }
      const x = xOf(buffer.t[i])
      if (props.stream.reduced) {
        if (!open) { ctx.moveTo(x, yOf(lo)); open = true } else ctx.lineTo(x, yOf(lo))
        ctx.lineTo(x, yOf(hi))
      } else if (!open) { ctx.moveTo(x, yOf(hi)); open = true } else ctx.lineTo(x, yOf(hi))
    }
    ctx.stroke()
    if (!props.stream.reduced && n === 1) {
      ctx.fillStyle = line
      for (let i = 0; i < buffer.size; i++) {
        const v = buffer.max[i]?.[ch]
        if (v === null || v === undefined) continue
        ctx.beginPath()
        ctx.arc(xOf(buffer.t[i]), yOf(v), 2.5, 0, Math.PI * 2)
        ctx.fill()
      }
    }
  }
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
.live-chart.is-fill { position: absolute; inset: 0; display: flex; flex-direction: column; border: none; padding: var(--space-4) var(--space-5); background: none; }
.is-fill .canvas-box { flex: 1 1 auto; min-height: 0; overflow: hidden; }
.live-head { display: flex; align-items: baseline; gap: var(--space-3); flex-wrap: wrap; margin-bottom: var(--space-2); }
canvas { display: block; width: 100%; }
.quality-row { display: flex; flex-wrap: wrap; align-items: center; gap: 4px var(--space-2); margin-bottom: var(--space-2); font-size: var(--fs-xs); }
.quality-title { color: var(--text-muted); margin-right: var(--space-1); }
.quality-chip { display: inline-flex; align-items: center; gap: 4px; padding: 1px 8px; border-radius: 999px; border: 1px solid var(--border); background: var(--surface-2); }
.q-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--text-muted); }
.q-good .q-dot { background: var(--success, #16a34a); }
.q-check .q-dot { background: var(--warning, #d97706); }
.q-bad .q-dot { background: var(--danger, #dc2626); }
.q-bad { border-color: var(--danger, #dc2626); }
.text-muted { color: var(--text-muted); }
</style>
