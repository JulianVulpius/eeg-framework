<template>
  <div class="pulse-stage" data-testid="pulse-stage">
    <div class="pulse-now">
      <span class="pulse-name" data-testid="hr-live-label">
        <AppIcon :name="isPulse ? 'heart' : 'waves'" :filled="isPulse" :size="22" /> {{ name }}
      </span>
      <strong class="pulse-value" :class="{ 'is-old': !live }" data-testid="hr-live-value">{{ formatSample(value, kind) }}</strong>
      <span class="pulse-unit">{{ live ? shownUnit : $t('signals.silent') }}</span>
      <dl v-if="stats" class="pulse-stats">
        <div><dt>{{ $t('signals.mean') }}</dt><dd>{{ formatSample(stats.mean, kind) }}</dd></div>
        <div><dt>{{ $t('signals.low') }}</dt><dd>{{ formatSample(stats.low, kind) }}</dd></div>
        <div><dt>{{ $t('signals.high') }}</dt><dd>{{ formatSample(stats.high, kind) }}</dd></div>
      </dl>
    </div>
    <div class="pulse-chart">
      <div class="pulse-plot">
        <svg viewBox="0 0 640 400" preserveAspectRatio="none" role="img"
             :aria-label="$t('signals.chart_label', { name, low: formatSample(stats?.low, kind), high: formatSample(stats?.high, kind) })">
          <path v-for="tick in axis.ticks" :key="tick" :d="`M0 ${lineY(tick)}H640`" class="pulse-grid" vector-effect="non-scaling-stroke" />
          <path :d="paths.area" class="pulse-area" />
          <path :d="paths.line" class="pulse-line" vector-effect="non-scaling-stroke" />
        </svg>
        <span v-for="tick in axis.ticks" :key="tick" class="pulse-tick" :style="{ top: `${lineY(tick) / 4}%` }">{{ shownNumber(tick) }}</span>
      </div>
      <div class="pulse-times"><span>{{ ago(span) }}</span><span>{{ ago(span / 2) }}</span><span>{{ $t('signals.just_now') }}</span></div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import { shownNumber } from '@/utils/numberText'
import { formatSample, PULSE_KIND } from '@/utils/signals/biosignal'
import { pulsePaths, pulseSpan, pulseStats, recentPoints, valueAxis } from '@/utils/signals/pulse'

const { t } = useI18n()
const props = defineProps({
  kind: { type: String, required: true },
  name: { type: String, default: '' },
  unit: { type: String, default: '' },
  value: { type: Number, default: null },
  points: { type: Array, default: () => [] },
  now: { type: Number, required: true },
  live: { type: Boolean, default: false }
})

const isPulse = computed(() => props.kind === PULSE_KIND)
const shownUnit = computed(() => (isPulse.value ? t('signals.beats') : props.unit))
const span = computed(() => pulseSpan(props.points, props.now))
const recent = computed(() => recentPoints(props.points, props.now, span.value))
const ago = (seconds) => (seconds < 60 ? t('signals.ago_seconds', { n: seconds }) : t('signals.ago_minutes', seconds / 60))
const stats = computed(() => pulseStats(recent.value))
const axis = computed(() => valueAxis(recent.value, isPulse.value ? 40 : 0))
const paths = computed(() => pulsePaths(recent.value, { now: props.now, spanS: span.value, low: axis.value.low, high: axis.value.high }))
const lineY = (tick) => 400 - ((tick - axis.value.low) / (axis.value.high - axis.value.low || 1)) * 400
</script>

<style scoped>
.pulse-stage { position: absolute; inset: 0; display: flex; gap: clamp(20px, 4vw, 48px); padding: clamp(18px, 3vw, 34px); container-type: size; }
.pulse-now { flex: 0 0 auto; min-width: 190px; display: flex; flex-direction: column; justify-content: center; }
.pulse-name { display: inline-flex; align-items: center; gap: 10px; font-size: var(--fs-lg); font-weight: var(--fw-semibold);
  color: var(--signal-pulse); }
.pulse-value { font-size: clamp(4rem, 30cqh, 8.5rem); line-height: 1.05; font-weight: 700; letter-spacing: -0.04em;
  font-variant-numeric: tabular-nums;
  }
.pulse-value.is-old { opacity: 0.45; }
.pulse-unit { color: var(--stage-muted); font-size: var(--fs-md); }
.pulse-stats { display: flex; gap: 24px; margin: clamp(12px, 6cqh, 34px) 0 0; }
.pulse-stats dt { font-size: var(--fs-sm); color: var(--stage-muted); }
.pulse-stats dd { margin: 0; font-size: 1.35rem; font-weight: 700; font-variant-numeric: tabular-nums; }
.pulse-chart { flex: 1 1 auto; min-width: 0; display: flex; flex-direction: column; }
.pulse-plot { position: relative; flex: 1 1 auto; min-height: 0; margin: 8px 44px 0 0; }
.pulse-plot svg { position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; }
.pulse-grid { stroke: var(--stage-line); stroke-width: 1; fill: none; }
.pulse-line { stroke: var(--signal-pulse); stroke-width: 3; stroke-linejoin: round; stroke-linecap: round; fill: none; }
.pulse-area { fill: var(--signal-pulse); fill-opacity: 0.16; }
.pulse-tick { position: absolute; left: calc(100% + 10px); transform: translateY(-50%); font-size: var(--fs-xs); color: var(--stage-muted);
  font-variant-numeric: tabular-nums; }
.pulse-times { display: flex; justify-content: space-between; margin: 12px 44px 0 0; font-size: var(--fs-xs); color: var(--stage-muted); }
@media (max-width: 700px) {
  .pulse-stage { flex-direction: column; gap: 12px; }
  .pulse-value { font-size: 4rem; }
  .pulse-stats { margin-top: 8px; }
}
</style>
