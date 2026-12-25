<template>
  <ol ref="list" class="strip" :aria-label="$t('desk.strip')" data-testid="stimulus-strip">
    <li v-for="(item, index) in items" :key="index" class="strip-item" :class="{ 'is-now': index === progress?.index }"
        :style="{ flexGrow: weight(item) }" :title="item.name" :aria-current="index === progress?.index ? 'step' : null">
      <div class="strip-pic">
        <img v-if="item.type === 'IMAGE' && item.file" :src="item.file" alt="" loading="lazy" decoding="async" />
        <span v-else-if="item.type === 'CUSTOM'" class="strip-text">{{ item.description }}</span>
        <AppIcon v-else :name="item.type === 'AUDIO' ? 'music' : 'film'" :size="22" />
        <span v-if="index === progress?.index" :key="progress.key" class="strip-head" aria-hidden="true"
              :class="{ 'is-paused': paused, 'is-still': !progress.seconds }" :style="{ animationDuration: `${progress.seconds}s` }"><i></i></span>
      </div>
      <div class="strip-line">
        <strong><AppIcon v-if="item.isUntimed" name="infinity" :label="$t('views.playlist.untimed')" :size="14" />
        <template v-else>{{ short(item.duration) }}</template></strong>
        <span v-if="codes[index]" class="strip-code"><AppIcon name="flag" :size="11" /> {{ codes[index] }}</span>
        <AppIcon v-if="item.hasOverlapWarning" name="alert" tone="warn" :size="13"
                 :label="$t('views.session_control.overlap_warning', { time: item.effectiveTransS })" />
      </div>
      <span class="sr-only">{{ item.name }}</span>
    </li>
  </ol>
</template>

<script setup>
import { nextTick, ref, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { formatElapsed } from '@/utils/signals/biosignal'

const props = defineProps({
  items: { type: Array, required: true },
  codes: { type: Array, default: () => [] },
  progress: { type: Object, default: null },
  paused: { type: Boolean, default: false }
})
const list = ref(null)

const weight = (item) => Math.min(8, Math.max(1, Math.sqrt(Number(item.duration) || 4)))
const short = (seconds) => {
  const value = Number(seconds) || 0
  return value < 60 ? `${Math.round(value * 10) / 10} s` : formatElapsed(value)
}

watch(() => props.progress?.index, async (index) => {
  if (index == null) return
  await nextTick()
  const element = list.value?.children[index]
  if (!element) return
  const box = list.value
  const left = element.offsetLeft - (box.clientWidth - element.offsetWidth) / 2
  if (box.scrollWidth > box.clientWidth) box.scrollLeft = left
})
</script>

<style scoped>
.strip { position: relative; display: flex; gap: 4px; margin: 0; padding: 3px 3px 4px; list-style: none; overflow-x: auto; flex-shrink: 0; }
.strip-item { flex: 1 0 58px; min-width: 58px; }
.strip-pic {
  position: relative; box-shadow: 0 0 0 1px var(--stage-edge); height: 56px; border-radius: 6px; background: var(--stage); color: var(--stage-muted);
  overflow: hidden;
  display: flex; align-items: center; justify-content: center;
}
.strip-pic img { width: 100%; height: 100%; object-fit: cover; }
.strip-text { padding: 0 6px; font-size: var(--fs-xs); line-height: 1.25; text-align: center; max-height: 40px; overflow: hidden;
  word-break: break-word; }
.strip-item.is-now .strip-pic { box-shadow: 0 0 0 3px var(--accent); }
.strip-head { position: absolute; inset: 0; animation: strip-run linear both; }
.strip-head i { position: absolute; inset: 0 auto 0 0; width: 3px; background: #ef4444; }
.strip-head.is-still { animation: none; }
:global([data-motion="reduced"] .strip-head) { display: none; }
.strip-head.is-paused { animation-play-state: paused; }
@keyframes strip-run { from { transform: translateX(0); } to { transform: translateX(calc(100% - 3px)); } }
.strip-line { display: flex; align-items: center; gap: 8px; margin-top: 4px; font-size: var(--fs-xs); color: var(--text-2); white-space: nowrap;
  overflow: hidden; }
.strip-code { display: inline-flex; align-items: center; gap: 3px; color: var(--text-muted); }
</style>
