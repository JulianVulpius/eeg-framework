<template>
  <iframe
    v-if="srcdoc"
    :key="runKey"
    ref="frameEl"
    class="addon-iframe"
    :title="title"
    sandbox="allow-scripts"
    allow="fullscreen; autoplay"
    referrerpolicy="no-referrer"
    :srcdoc="srcdoc"
    :style="{ height: `${height}px` }"
    @load="focus"
  ></iframe>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { buildSrcdoc, isStalled, readFrameMessage } from '@/utils/addons/addonFrame'

const props = defineProps({
  code: { type: String, required: true },
  settings: { type: Object, default: () => ({}) },
  media: { type: Array, default: () => [] },
  mode: { type: String, default: 'run' },
  language: { type: String, default: 'de' },
  session: { type: Number, default: 0 },
  height: { type: Number, default: 480 },
  title: { type: String, default: '' }
})
const emit = defineEmits(['ready', 'save', 'complete', 'trigger', 'next', 'log', 'error', 'stalled', 'recovered'])

const frameEl = ref(null)
const runKey = ref(0)
const srcdoc = ref('')
let lastBeat = Date.now()
let beats = 0
let stalled = false
let watchTimer = null

const alive = () => {
  lastBeat = Date.now()
  beats += 1
  if (stalled) {
    stalled = false
    emit('recovered')
  }
}

const resetWatch = () => {
  lastBeat = Date.now()
  beats = 0
  if (stalled) {
    stalled = false
    emit('recovered')
  }
}

const checkWatch = () => {
  const visible = typeof document === 'undefined' || document.visibilityState !== 'hidden'
  if (!stalled && isStalled({ now: Date.now(), lastBeat, beats, visible })) {
    stalled = true
    emit('stalled')
  }
}

const onVisibility = () => {
  if (document.visibilityState === 'visible') lastBeat = Date.now()
}

const build = () => {
  srcdoc.value = buildSrcdoc(props.code, {
    settings: props.settings, media: props.media, language: props.language, mode: props.mode, session: props.session
  })
}

const onMessage = (event) => {
  if (!frameEl.value || event.source !== frameEl.value.contentWindow) return
  const message = readFrameMessage(event.data)
  if (!message) return
  alive()
  if (message.action === 'alive') return
  const { action, ...details } = message
  emit(action, details)
}

const sendTriggerResult = (id, result) => {
  frameEl.value?.contentWindow?.postMessage({ source: 'eeg-host', action: 'trigger-result', id, result }, '*')
}

const restart = () => {
  build()
  runKey.value++
  resetWatch()
}

const focus = () => {
  try { frameEl.value?.focus() } catch {}
}

const requestFullscreen = () => {
  const element = frameEl.value
  if (element?.requestFullscreen) element.requestFullscreen().then(focus).catch(() => {})
}

onMounted(() => {
  build()
  resetWatch()
  window.addEventListener('message', onMessage)
  document.addEventListener('visibilitychange', onVisibility)
  watchTimer = setInterval(checkWatch, 1000)
})
onBeforeUnmount(() => {
  window.removeEventListener('message', onMessage)
  document.removeEventListener('visibilitychange', onVisibility)
  clearInterval(watchTimer)
})

defineExpose({ sendTriggerResult, restart, focus, requestFullscreen })
</script>

<style scoped>
.addon-iframe {
  display: block; width: 100%; border: 1px solid var(--border); border-radius: var(--radius);
  background: #fff;
}
.addon-iframe:fullscreen { border: 0; border-radius: 0; height: 100% !important; }
</style>
