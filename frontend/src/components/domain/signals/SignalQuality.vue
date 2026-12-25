<template>
  <div data-testid="signal-quality">
    <div v-for="entry in entries" :key="entry.key" class="quality">
      <h3 v-if="entries.length > 1">{{ entry.name }}</h3>
      <p v-if="battery(entry)" class="quality-battery" :class="`is-${battery(entry)}`">
        {{ $t('lsl.live.battery', { n: Math.round(entry.quality.battery) }) }}
      </p>
      <ul>
        <li v-for="channel in entry.quality.channels" :key="channel.index" :title="qualityDetail(channel, entry.quality.line_hz)">
          <strong>{{ channel.label }}</strong>
          <span :class="`q-${channel.status}`">{{ channel.reason ? $t(`signals.do_${channel.reason}`) : $t(`lsl.live.q_${channel.status}`) }}</span>
        </li>
      </ul>
      <span class="sr-only" role="status">{{ $t('lsl.live.quality_summary', qualityCounts(entry.quality)) }}</span>
    </div>
    <p class="hint">{{ $t('signals.quality_hint') }}</p>
  </div>
</template>

<script setup>
import { batteryLevel, qualityCounts, qualityDetail } from '@/utils/signals/lsl'

defineProps({ entries: { type: Array, required: true } })
const battery = (entry) => batteryLevel(entry.quality?.battery)
</script>

<style scoped>
.quality ul { list-style: none; margin: 0; padding: 0; }
.quality li { display: flex; justify-content: space-between; gap: var(--space-3); padding: 6px 0; border-top: 1px solid var(--border); }
.quality li:first-child { border-top: none; }
.quality span { font-weight: var(--fw-semibold); text-align: right; }
.q-good { color: var(--success-text); }
.q-check { color: var(--warning-text); }
.q-bad { color: var(--danger-text); }
.q-unknown { color: var(--text-muted); }
.quality-battery { margin: 0 0 var(--space-2); font-size: var(--fs-sm); color: var(--text-muted); }
.quality-battery.is-low { color: var(--warning-text); }
.quality-battery.is-critical { color: var(--danger-text); font-weight: var(--fw-semibold); }
</style>
