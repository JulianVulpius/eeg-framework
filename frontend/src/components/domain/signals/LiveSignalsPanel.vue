<template>
  <div class="signals-panel" data-testid="signals-panel">
    <p v-if="!kinds.length && !otherStreams.length" class="hint">{{ $t('signals.none_yet') }}</p>
    <div v-for="kind in kinds" :key="kind" class="signal-row">
      <div class="signal-now">
        <strong>
          {{ formatSample(values[kind], kind) }}
        </strong> <span>{{ kindName(kind) }} · {{ isLive(kind) ? kindUnit(kind) : $t('signals.silent') }}</span>
      </div>
      <svg viewBox="0 0 640 60" preserveAspectRatio="none" aria-hidden="true"><path :d="pathOf(kind)" vector-effect="non-scaling-stroke" /></svg>
    </div>
    <LiveSignalChart v-for="stream in otherStreams" :key="stream.key" plain :stream="stream" :buffer="buffers[stream.key]"
                     :tick="ticks[stream.key] || 0" :quality="qualities[stream.key] || null" />
    <router-link class="small-link" to="/sessions/devices">{{ $t('nav.devices') }}</router-link>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import LiveSignalChart from '@/components/domain/lsl/LiveSignalChart.vue'
import { useAuth } from '@/composables/useAuth'
import { useLiveSignals } from '@/composables/useLiveSignals'
import { useSignalKinds } from '@/composables/useSignalKinds'
import { formatSample, PULSE_KIND } from '@/utils/biosignal'
import { pulsePaths, pulseSpan, recentPoints, valueAxis } from '@/utils/pulse'

const auth = useAuth()
const { loadModalities, kindName, kindUnit } = useSignalKinds()
const { values, kinds, history, isLive, otherStreams, buffers, ticks, qualities, now } = useLiveSignals({
  withValues: !auth.isHidden('/sessions/heartrate'),
  withStreams: !auth.isHidden('/sessions/lsl') && auth.can('biosignals', 'view')
})

const pathOf = (kind) => {
  const spanS = Math.min(60, pulseSpan(history[kind], now.value))
  const points = recentPoints(history[kind], now.value, spanS)
  const { low, high } = valueAxis(points, kind === PULSE_KIND ? 30 : 0)
  return pulsePaths(points, { now: now.value, low, high, spanS, height: 60 }).line
}

onMounted(loadModalities)
</script>

<style scoped>
.signals-panel { display: grid; gap: var(--space-3); }
.signal-now strong { font-size: var(--fs-3xl); font-variant-numeric: tabular-nums; }
.signal-now span { color: var(--text-muted); font-size: var(--fs-sm); }
.signal-row svg { width: 100%; height: 44px; display: block; }
.signal-row path { fill: none; stroke: #c2410c; stroke-width: 1.8; }
.small-link { font-size: var(--fs-sm); }
</style>
