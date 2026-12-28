<template>
  <figure class="media-block card">
    <div v-if="!media || !media.url" class="text-muted">{{ $t('views.runner.media_missing') }}</div>

    <img
      v-else-if="media.media_type === 'IMAGE'"
      :src="getAbsoluteUrl(media.url)"
      :alt="media.alt_text || parameters.caption || media.name"
      class="media-image"
    />

    <audio
      v-else-if="media.media_type === 'AUDIO'"
      ref="player"
      :src="getAbsoluteUrl(media.url)"
      controls
      :controlslist="mustFinish ? 'noplaybackrate' : null"
      preload="metadata"
      class="media-audio"
      v-on="playing"
    ></audio>

    <video
      v-else-if="media.media_type === 'VIDEO'"
      ref="player"
      :src="getAbsoluteUrl(media.url)"
      controls
      :controlslist="mustFinish ? 'noplaybackrate' : null"
      playsinline
      preload="metadata"
      class="media-video"
      v-on="playing"
    ></video>

    <figcaption v-if="parameters.caption" class="media-caption">{{ parameters.caption }}</figcaption>

    <p v-if="waitText" class="media-wait" role="status" aria-live="polite">{{ waitText }}</p>
    <BaseInputError :message="errorText" />
  </figure>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import { useFormatters } from '@/composables/useFormatters'
import { holdAwake, releaseAwake } from '@/composables/useIdleLogout'

const props = defineProps({
  parameters: { type: Object, default: () => ({}) },
  media: { type: Object, default: null },
  active: { type: Boolean, default: true }
})

const { t } = useI18n()
const { getAbsoluteUrl } = useFormatters()

const player = ref(null)
const ended = ref(false)
const secondsLeft = ref(0)
const errorText = ref('')
let timer = null

const isTimed = computed(() => props.media?.media_type === 'IMAGE' && (props.parameters.min_seconds || 0) > 0)
const mustFinish = computed(() => ['AUDIO', 'VIDEO'].includes(props.media?.media_type) && props.parameters.require_complete)

const waitText = computed(() => {
  if (isTimed.value && secondsLeft.value > 0) return t('views.runner.media_wait_seconds', { seconds: secondsLeft.value })
  if (mustFinish.value && !ended.value) return t('views.runner.media_play_to_end')
  return ''
})

const awakeKey = `media-${Math.random()}`
const onEnded = () => {
  releaseAwake(awakeKey)
  ended.value = true
  errorText.value = ''
}

const SEEK_TOLERANCE_S = 0.5
let furthest = 0
const onProgress = ({ target: element }) => { if (!element.seeking) furthest = Math.max(furthest, element.currentTime) }
const onSeek = ({ target: element }) => {
  const isAhead = element.currentTime > furthest + SEEK_TOLERANCE_S
  if (isAhead && mustFinish.value && !ended.value) element.currentTime = furthest
}
const playing = {
  play: () => holdAwake(awakeKey), pause: () => releaseAwake(awakeKey), ended: onEnded, timeupdate: onProgress, seeking: onSeek
}

const submit = async () => {
  errorText.value = ''
  if (isTimed.value && secondsLeft.value > 0) {
    errorText.value = t('views.runner.media_wait_seconds', { seconds: secondsLeft.value })
    throw new Error('media still showing')
  }
  if (mustFinish.value && !ended.value) {
    errorText.value = t('views.runner.media_play_to_end')
    throw new Error('media not finished')
  }
  if (player.value && !player.value.paused) player.value.pause()
}

defineExpose({ submit })

let started = false
const startWaiting = () => {
  if (started || !isTimed.value) return
  started = true
  holdAwake(awakeKey)
  secondsLeft.value = props.parameters.min_seconds
  timer = setInterval(() => {
    secondsLeft.value = Math.max(0, secondsLeft.value - 1)
    if (secondsLeft.value > 0) return
    clearInterval(timer)
    releaseAwake(awakeKey)
  }, 1000)
}

const onShown = (shown) => {
  if (shown) {
    startWaiting()
    if (props.parameters.autoplay && player.value && player.value.paused && !ended.value) {
      player.value.play().catch(() => {})
    }
  } else if (player.value && !player.value.paused) {
    player.value.pause()
  }
}
watch(() => props.active, onShown, { flush: 'post' })
onMounted(() => onShown(props.active))

onUnmounted(() => {
  releaseAwake(awakeKey)
  clearInterval(timer)
  if (player.value && !player.value.paused) player.value.pause()
})
</script>

<style scoped>
.media-block { margin: 0; display: flex; flex-direction: column; align-items: center; gap: var(--space-3); }
.media-image { max-width: 100%; max-height: 65vh; object-fit: contain; border-radius: var(--radius); }
.media-video { width: 100%; max-height: 65vh; border-radius: var(--radius); background: #000; }
.media-audio { width: 100%; }
.media-caption { color: var(--text-2); text-align: center; white-space: pre-wrap; }
.media-wait { font-size: var(--fs-sm); color: var(--text-muted); margin: 0; }
</style>
