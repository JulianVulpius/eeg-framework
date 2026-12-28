<template>
  <section class="gallery-block card" :aria-label="parameters.caption || $t('views.runner.gallery')">
    <p v-if="parameters.caption" class="gallery-caption">{{ parameters.caption }}</p>
    <div v-if="!images.length" class="text-muted">{{ $t('views.runner.media_missing') }}</div>

    <template v-else-if="layout === 'grid'">
      <ul class="gallery-grid">
        <li v-for="(image, i) in images" :key="image.id">
          <button type="button" class="thumb" :aria-label="$t('views.runner.gallery_enlarge', { n: i + 1, name: label(image) })" @click="open(i)">
            <img :src="getAbsoluteUrl(image.url)" :alt="label(image)" loading="lazy" />
          </button>
        </li>
      </ul>
      <div v-if="enlarged !== null" class="lightbox" role="dialog" aria-modal="true" :aria-label="label(images[enlarged])"
           tabindex="-1" ref="lightbox" @click.self="enlarged = null" @keydown="onLightboxKey">
        <img :src="getAbsoluteUrl(images[enlarged].url)" :alt="label(images[enlarged])" class="lightbox-image" />
        <div class="lightbox-bar">
          <button type="button" class="btn-secondary btn-sm" :disabled="enlarged === 0" @click="open(enlarged - 1)">
            <AppIcon name="arrowLeft" /> {{ $t('actions.back') }}
          </button>
          <span>{{ enlarged + 1 }} / {{ images.length }}</span>
          <button type="button" class="btn-secondary btn-sm" :disabled="enlarged === images.length - 1" @click="open(enlarged + 1)">
            {{ $t('actions.next') }} <AppIcon name="arrowRight" />
          </button>
          <button type="button" class="btn-primary btn-sm" @click="enlarged = null">{{ $t('actions.close') }}</button>
        </div>
      </div>
    </template>

    <template v-else>
      <figure class="slide">
        <img :src="getAbsoluteUrl(images[index].url)" :alt="label(images[index])" class="slide-image" />
        <figcaption v-if="images[index].alt_text" class="slide-text">{{ images[index].alt_text }}</figcaption>
      </figure>
      <div class="slide-bar">
        <button type="button" class="btn-secondary btn-sm" :disabled="index === 0" @click="move(-1)">
          <AppIcon name="arrowLeft" /> {{ $t('actions.back') }}
        </button>
        <span aria-live="polite">{{ $t('views.runner.gallery_position', { n: index + 1, total: images.length }) }}</span>
        <button type="button" class="btn-secondary btn-sm" :disabled="index === images.length - 1" @click="move(1)">
          {{ $t('actions.next') }} <AppIcon name="arrowRight" />
        </button>
      </div>
      <p v-if="parameters.require_all_viewed && !allSeen" class="hint" role="status">
        {{ $t('views.runner.gallery_view_all', { seen, total: images.length }) }}
      </p>
    </template>
    <BaseInputError :message="errorText" />
  </section>
</template>

<script setup>
import { computed, nextTick, onUnmounted, ref, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import { useFormatters } from '@/composables/useFormatters'
import { holdAwake, releaseAwake } from '@/composables/useIdleLogout'
import { createSlideshow } from '@/utils/sessions/runnerMedia'

const props = defineProps({
  parameters: { type: Object, default: () => ({}) },
  gallery: { type: Array, default: () => [] },
  active: { type: Boolean, default: true }
})

const { t } = useI18n()
const { getAbsoluteUrl } = useFormatters()
const label = (image) => image?.alt_text || image?.name || ''

const images = computed(() => (props.gallery || []).filter(image => image && image.url))
const layout = computed(() => (props.parameters.layout === 'slideshow' ? 'slideshow' : 'grid'))
const errorText = ref('')

const show = createSlideshow(images.value.length)
const index = ref(0)
const seen = ref(show.seen)
const allSeen = computed(() => seen.value >= images.value.length)
let timer = null

const sync = () => {
  index.value = show.index
  seen.value = show.seen
  if (allSeen.value) errorText.value = ''
}
const move = (step) => {
  show.go(show.index + step)
  sync()
  restartTimer()
}
const awakeKey = `gallery-${Math.random()}`
const stopTimer = () => {
  clearInterval(timer)
  timer = null
  releaseAwake(awakeKey)
}
const restartTimer = () => {
  stopTimer()
  const seconds = Number(props.parameters.auto_advance_seconds) || 0
  if (layout.value !== 'slideshow' || !props.active || seconds <= 0) return
  holdAwake(awakeKey)
  timer = setInterval(() => {
    if (show.atEnd) {
      stopTimer()
      return
    }
    show.next()
    sync()
  }, seconds * 1000)
}
watch(() => props.active, restartTimer, { immediate: true })
onUnmounted(stopTimer)

const enlarged = ref(null)
const lightbox = ref(null)
const open = async (i) => {
  enlarged.value = Math.min(Math.max(i, 0), images.value.length - 1)
  await nextTick()
  lightbox.value?.focus()
}
const onLightboxKey = (event) => {
  if (event.key === 'Escape') enlarged.value = null
  else if (event.key === 'ArrowRight' && enlarged.value < images.value.length - 1) open(enlarged.value + 1)
  else if (event.key === 'ArrowLeft' && enlarged.value > 0) open(enlarged.value - 1)
}

const submit = async () => {
  enlarged.value = null
  if (layout.value === 'slideshow' && props.parameters.require_all_viewed && !allSeen.value) {
    errorText.value = t('views.runner.gallery_view_all', { seen: seen.value, total: images.value.length })
    throw new Error('not all images viewed')
  }
}

defineExpose({ submit })
</script>

<style scoped>
.gallery-block { display: flex; flex-direction: column; gap: var(--space-3); }
.gallery-caption { color: var(--text-2); white-space: pre-wrap; margin: 0; }
.gallery-grid { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
  gap: var(--space-3); }
.thumb { display: block; width: 100%; padding: 0; border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2);
  cursor: zoom-in; overflow: hidden; aspect-ratio: 4 / 3; }
.thumb img { width: 100%; height: 100%; object-fit: cover; display: block; }
.thumb:hover { border-color: var(--accent-border); }
.lightbox { position: fixed; inset: 0; z-index: 2000; background: var(--overlay); display: flex; flex-direction: column; align-items: center;
  justify-content: center; gap: var(--space-3); padding: var(--space-4); }
.lightbox-image { max-width: 95vw; max-height: 80vh; object-fit: contain; border-radius: var(--radius); background: var(--surface); }
.lightbox-bar, .slide-bar { display: flex; align-items: center; justify-content: center; gap: var(--space-3); flex-wrap: wrap; }
.lightbox-bar { background: var(--surface); padding: var(--space-2) var(--space-3); border-radius: var(--radius); }
.slide { margin: 0; display: flex; flex-direction: column; align-items: center; gap: var(--space-2); }
.slide-image { max-width: 100%; max-height: 60vh; object-fit: contain; border-radius: var(--radius); }
.slide-text { color: var(--text-2); font-size: var(--fs-sm); text-align: center; }
.slide-bar span { font-variant-numeric: tabular-nums; color: var(--text-2); font-size: var(--fs-sm); }
</style>
