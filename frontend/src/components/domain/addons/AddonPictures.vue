<template>
  <figure class="addon-pictures" data-testid="addon-pictures">
    <div v-if="pictures.length > 1" class="picture-bar">
      <button type="button" class="btn-secondary btn-sm" :disabled="at === 0" :aria-label="$t('builder.pictures.previous')" @click="at -= 1">
        <AppIcon name="arrowLeft" />
      </button>
      <select v-model.number="at" class="form-control" :aria-label="$t('builder.pictures.choose')" data-testid="addon-picture-choice">
        <option v-for="(picture, index) in pictures" :key="index" :value="index">{{ titleOf(picture, index) }}</option>
      </select>
      <button type="button" class="btn-secondary btn-sm" :disabled="at >= pictures.length - 1" :aria-label="$t('builder.pictures.next')"
              data-testid="addon-picture-next" @click="at += 1">
        <AppIcon name="arrowRight" />
      </button>
      <span class="hint-text">{{ at + 1 }} / {{ pictures.length }}</span>
    </div>
    <template v-if="shown">
      <BuilderChart v-if="shown.chart" :key="at" :chart="shown.chart" :kind="shown.chart.kind" :label="titleOf(shown, at)"
                    :yTitle="shown.chart.yTitle" :xTitle="shown.chart.xTitle" />
      <img v-else :src="shown.src" :alt="titleOf(shown, at)" class="addon-picture" />
      <figcaption>
        <span>{{ titleOf(shown, at) }}</span>
        <a v-if="shown.src" :href="shown.src" :download="fileName(shown)" class="btn-secondary btn-sm no-underline">
          <AppIcon name="download" /> {{ $t('builder.pictures.save') }}
        </a>
      </figcaption>
    </template>
  </figure>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import BuilderChart from '@/components/domain/analysis/BuilderChart.vue'
import { imageFileName } from '@/utils/files/chartImage'

const props = defineProps({ pictures: { type: Array, required: true } })
const { t } = useI18n()

const at = ref(0)
watch(() => props.pictures, () => { at.value = Math.min(at.value, Math.max(0, props.pictures.length - 1)) })
const shown = computed(() => props.pictures[at.value] || null)
const titleOf = (picture, index) => [picture.label, picture.name].filter(Boolean).join(': ') || t('builder.pictures.number', { n: index + 1 })
const EXTENSIONS = { 'image/svg+xml': 'svg', 'image/jpeg': 'jpg', 'image/webp': 'webp' }
const fileName = (picture) => imageFileName(titleOf(picture, at.value), EXTENSIONS[/^data:([^;,]+)/.exec(picture.src)?.[1]] || 'png')
</script>

<style scoped>
.addon-pictures { margin: var(--space-3) 0 0; display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--space-2); }
.picture-bar { display: flex; flex-wrap: wrap; gap: var(--space-2); align-items: center; }
.picture-bar select { max-width: 24rem; flex: 1 1 12rem; }
.addon-picture { max-width: 100%; height: auto; background: #fff; border: 1px solid var(--border); border-radius: var(--radius-sm); }
.addon-pictures figcaption { display: flex; flex-wrap: wrap; gap: var(--space-3); align-items: center; justify-content: space-between;
  color: var(--text-muted); font-size: var(--fs-sm); }
</style>
