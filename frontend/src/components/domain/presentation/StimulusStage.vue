<template>
  <div class="stimulus" data-testid="stimulus">
    <div v-if="photodiode" class="photodiode-sync"></div>
    <template v-if="item && !blank">
      <img v-if="item.type === 'IMAGE'" :key="`img-${index}`" ref="image" :src="item.file" :alt="item.name || ''" class="media-element" />
      <video v-else-if="item.type === 'VIDEO'" :key="`video-${index}`" ref="media" :src="item.file" autoplay playsinline class="media-element"
             @playing="$emit('playing')" @ended="$emit('ended')" @error="$emit('failed')"></video>
      <div v-else-if="item.type === 'CUSTOM'" class="custom-text">{{ item.description }}</div>
      <template v-else-if="item.type === 'AUDIO'">
        <AppIcon name="music" :size="48" class="audio-sign" />
        <audio :key="`audio-${index}`" ref="media" :src="item.file" autoplay class="hidden-audio" @playing="$emit('playing')" @ended="$emit('ended')"
               @error="$emit('failed')"></audio>
      </template>
    </template>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'

defineProps({
  item: { type: Object, default: null },
  index: { type: Number, default: 0 },
  blank: { type: Boolean, default: false },
  photodiode: { type: Boolean, default: false }
})
defineEmits(['playing', 'ended', 'failed'])

const image = ref(null)
const media = ref(null)
defineExpose({ image, media })
</script>

<style scoped>
.stimulus { position: relative; width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; background: #000; }
.media-element { max-width: 100%; max-height: 100%; object-fit: contain; }
.custom-text { color: #fff; font-size: 2.5rem; text-align: center; padding: 40px; }
.audio-sign { color: #64748b; }
.hidden-audio { display: none; }
.photodiode-sync { position: absolute; bottom: 0; right: 0; width: 80px; height: 80px; background-color: #ffffff; z-index: 100; }
</style>
