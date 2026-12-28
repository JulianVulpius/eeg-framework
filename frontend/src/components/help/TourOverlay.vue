<template>
  <Teleport to="body">
    <div v-if="tour.active.value && tour.step.value" class="tour-layer" :class="{ 'is-centered': !box }">
      <div v-if="box" class="tour-spotlight" :style="spotlightStyle" aria-hidden="true"></div>
      <div v-else class="tour-dim" aria-hidden="true"></div>

      <section
        ref="card"
        class="tour-card"
        role="dialog"
        aria-modal="false"
        :aria-labelledby="titleId"
        :aria-describedby="bodyId"
        :style="cardStyle"
        tabindex="-1"
        @keydown.esc.stop="tour.finish(false)"
      >
        <header class="tour-head">
          <span class="tour-name">{{ $t(`tour.${tour.state.tour.id}.title`) }}</span>
          <span class="tour-count">{{ tour.state.index + 1 }} / {{ tour.state.tour.steps.length }}</span>
          <button type="button" class="btn-icon tour-close" :title="$t('tour.close')" :aria-label="$t('tour.close')" @click="tour.finish(false)">
            <AppIcon name="x" />
          </button>
        </header>
        <h2 :id="titleId" class="tour-title">{{ $t(keys.title, params) }}</h2>
        <p :id="bodyId" class="tour-body"><IconText :text="$t(keys.body, params)" /></p>
        <p v-if="tour.state.missing" class="tour-note">{{ $t('tour.target_missing') }}</p>
        <p v-if="waiting && tour.state.status === 'showing'" class="tour-wait" role="status">
          <span class="tour-pulse" aria-hidden="true"></span> {{ $t('tour.waiting') }}
        </p>
        <p v-else-if="tour.step.value.waitFor && tour.state.satisfied" class="tour-already" role="status" data-testid="tour-already-done">
          <AppIcon name="check" tone="ok" /> {{ $t('tour.already_done') }}
        </p>
        <footer class="tour-actions">
          <button type="button" class="btn-secondary btn-sm" :disabled="tour.state.index === 0" @click="tour.back()">
            <AppIcon name="arrowLeft" /> {{ $t('actions.back') }}
          </button>
          <button v-if="waiting" type="button" class="btn-link btn-sm" @click="tour.next()">{{ $t('tour.skip_step') }}</button>
          <template v-else-if="isLast && nextTour">
            <button type="button" class="btn-secondary btn-sm" @click="tour.next()">{{ $t('tour.finish') }}</button>
            <button type="button" class="btn-primary btn-sm tour-next-tour" data-testid="tour-next-tour" @click="tour.finishAndStart(nextTour.id)">
              {{ $t('tour.next_tour', { tour: $t(`tour.${nextTour.id}.title`) }) }} <AppIcon name="arrowRight" />
            </button>
          </template>
          <button v-else type="button" class="btn-primary btn-sm" :disabled="tour.state.status !== 'showing'" @click="tour.next()">
            {{ isLast ? $t('tour.finish') : $t('actions.next') }} <AppIcon name="arrowRight" />
          </button>
        </footer>
      </section>
      <p class="sr-only" aria-live="polite">{{ liveText }}</p>
    </div>
  </Teleport>
</template>

<script setup>
import IconText from '@/components/ui/IconText.vue'
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useTour } from '@/composables/help/useTour'
import AppIcon from '@/components/ui/AppIcon.vue'
import { placePopover, stepKeys, unionBox } from '@/utils/help/tours'

const tour = useTour()
const { t } = useI18n()
const card = ref(null)
const box = ref(null)
const cardPos = ref({ top: 0, left: 0, side: 'center' })
const titleId = 'tour-title'
const bodyId = 'tour-body'
let frame = null

const keys = computed(() => stepKeys(tour.state.tour.id, tour.step.value))
const params = computed(() => tour.step.value?.params ? tour.step.value.params({ practice: tour.state.practice }) : {})
const isLast = computed(() => tour.state.index === tour.state.tour.steps.length - 1)
const waiting = computed(() => Boolean(tour.step.value?.waitFor) && !tour.state.satisfied)
const nextTour = computed(() => tour.nextAfter(tour.state.tour?.id))
const liveText = computed(() => (tour.step.value && tour.state.status === 'showing'
  ? `${t(keys.value.title, params.value)}. ${t(keys.value.body, params.value)}`
  : ''))

const PAD = 6
const spotlightStyle = computed(() => box.value && {
  top: `${box.value.top - PAD}px`, left: `${box.value.left - PAD}px`,
  width: `${box.value.width + PAD * 2}px`, height: `${box.value.height + PAD * 2}px`
})
const cardStyle = computed(() => ({ top: `${cardPos.value.top}px`, left: `${cardPos.value.left}px` }))

const avoidBox = (target, rect) => {
  const list = rect && target?.querySelector?.('[role="listbox"]')
  const open = list && list.getBoundingClientRect()
  if (!open || !(open.width || open.height)) return rect
  return unionBox(rect, open)
}

const dialogBeside = (target) => {
  const dialog = document.querySelector('.modal-content')
  if (!dialog || (target && (dialog.contains(target) || target.contains(dialog)))) return null
  return dialog.getBoundingClientRect()
}

const measure = () => {
  if (tour.state.target && !tour.state.target.isConnected) tour.findTargetAgain()
  const target = tour.state.target
  if (target && target.isConnected) {
    const rect = target.getBoundingClientRect()
    box.value = rect.width || rect.height ? {
      top: rect.top, left: rect.left, width: rect.width, height: rect.height, bottom: rect.bottom, right: rect.right
    } : null
  } else {
    box.value = null
  }
  const element = card.value
  if (element) {
    const pop = { width: element.offsetWidth, height: element.offsetHeight }
    const view = { width: window.innerWidth, height: window.innerHeight }
    const dialog = dialogBeside(target)
    cardPos.value = dialog
      ? placePopover(dialog, pop, view, 'left')
      : placePopover(avoidBox(target, box.value), pop, view, tour.step.value?.placement || 'bottom')
  }
  frame = requestAnimationFrame(measure)
}

const startLoop = () => {
  if (frame === null) frame = requestAnimationFrame(measure)
}
const stopLoop = () => {
  if (frame !== null) cancelAnimationFrame(frame)
  frame = null
}

watch(() => tour.active.value, (on) => {
  document.documentElement.classList.toggle('has-tour', on)
  if (on) startLoop()
  else stopLoop()
}, { immediate: true })
watch(() => [tour.state.index, tour.state.status], async ([, status]) => {
  if (status !== 'showing') return
  if (tour.step.value?.keepFocus) return
  await nextTick()
  card.value?.focus({ preventScroll: true })
})

onMounted(() => { if (tour.active.value) startLoop() })
onBeforeUnmount(stopLoop)
</script>

<style scoped>
.tour-layer { position: fixed; inset: 0; z-index: 2500; pointer-events: none; }
.tour-dim { position: fixed; inset: 0; background: rgba(15, 23, 42, 0.35); }
.tour-spotlight {
  position: fixed; border-radius: 10px; transition: all 160ms ease;
  box-shadow: 0 0 0 4px var(--accent), 0 0 0 9999px rgba(15, 23, 42, 0.45);
}
.tour-card {
  position: fixed; width: min(380px, calc(100vw - 16px)); pointer-events: auto;
  background: var(--surface); color: var(--text); border: 1px solid var(--border);
  border-radius: var(--radius-lg, 12px); box-shadow: 0 18px 40px rgba(0, 0, 0, 0.25);
  padding: var(--space-3) var(--space-4) var(--space-3);
}
.tour-card:focus { outline: 2px solid var(--accent); outline-offset: 2px; }
.tour-head { display: flex; align-items: center; gap: var(--space-2); font-size: var(--fs-xs); color: var(--text-muted); }
.tour-name { font-weight: var(--fw-semibold); flex: 1; }
.tour-count { font-variant-numeric: tabular-nums; }
.tour-close { margin-left: var(--space-1); }
.tour-title { font-size: var(--fs-lg); margin: var(--space-2) 0 var(--space-1); }
.tour-body { margin: 0; line-height: 1.5; white-space: pre-line; }
.tour-note { margin: var(--space-2) 0 0; font-size: var(--fs-sm); color: var(--warning-text); }
.tour-already { margin: var(--space-2) 0 0; font-size: var(--fs-sm); color: var(--success-text); font-weight: var(--fw-medium); }
.tour-wait { display: flex; align-items: center; gap: var(--space-2); margin: var(--space-2) 0 0; font-size: var(--fs-sm); color: var(--accent-text);
  }
.tour-pulse { width: 10px; height: 10px; border-radius: 50%; background: var(--accent); animation: tour-pulse 1.2s ease-in-out infinite; }
.tour-actions { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: var(--space-2); margin-top: var(--space-3);
  }
.tour-actions .btn-sm { max-width: 100%; }
.tour-next-tour { flex: 1 1 100%; justify-content: center; white-space: normal; text-align: center; height: auto; padding-block: var(--space-1); }
.btn-link { background: none; border: none; color: var(--accent-text); text-decoration: underline; cursor: pointer; padding: 4px; }
@keyframes tour-pulse { 0%, 100% { opacity: 0.35; transform: scale(0.85); } 50% { opacity: 1; transform: scale(1.1); } }
@media (prefers-reduced-motion: reduce) {
  .tour-spotlight { transition: none; }
  .tour-pulse { animation: none; }
}
</style>
