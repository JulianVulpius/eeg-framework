<template>
  <button type="button" class="signal-tile" :class="{ active, 'is-pulse': warm }" :aria-pressed="active">
    <span class="tile-head"><strong>{{ name }}</strong><span>{{ text }}</span></span>
    <svg viewBox="0 0 640 60" preserveAspectRatio="none" aria-hidden="true"><path :d="path" vector-effect="non-scaling-stroke" /></svg>
  </button>
</template>

<script setup>
defineProps({
  name: { type: String, required: true },
  text: { type: String, default: '' },
  path: { type: String, default: '' },
  active: { type: Boolean, default: false },
  warm: { type: Boolean, default: false }
})
</script>

<style scoped>
.signal-tile {
  flex: 1 1 170px; max-width: 320px; min-width: 0; height: 82px; display: flex; flex-direction: column; justify-content: space-between; gap: 6px;
  padding: 10px 14px; border: 0; border-radius: var(--radius-lg); box-shadow: 0 0 0 1px var(--stage-edge); background: var(--stage);
  color: var(--stage-text); font-family: inherit; text-align: left; cursor: pointer;
}
.signal-tile.active { box-shadow: 0 0 0 3px var(--accent); }
.tile-head { display: flex; justify-content: space-between; gap: 8px; font-size: var(--fs-sm); }
.tile-head span { color: var(--stage-muted); white-space: nowrap; }
.tile-head strong { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.signal-tile svg { width: 100%; height: 32px; }
.signal-tile path { fill: none; stroke: var(--signal-eeg); stroke-width: 1.8; }
.signal-tile.is-pulse path { stroke: var(--signal-pulse); }
</style>
