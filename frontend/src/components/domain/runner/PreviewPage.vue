<template>
  <div class="preview-page">
    <p v-if="!page.components.length" class="note note-info">{{ $t('preview.no_components') }}</p>
    <div v-for="comp in page.components" :key="comp.id" class="component-wrapper" :data-preview-type="comp.type">
      <StandardTextBlock v-if="comp.type === 'TEXT_BLOCK'" :parameters="comp.parameters" />
      <StandardMetadataForm v-else-if="comp.type === 'METADATA_FORM'" :parameters="comp.parameters" :form="comp.form"
                            :componentId="comp.id" :sessionId="0" preview />
      <StandardGalleryBlock v-else-if="comp.type === 'MEDIA' && comp.gallery" :parameters="comp.parameters" :gallery="comp.gallery" active />
      <StandardMediaBlock v-else-if="comp.type === 'MEDIA'" :parameters="comp.parameters" :media="comp.media" active />
      <StandardDocumentBlock v-else-if="comp.type === 'DOCUMENT'" :parameters="comp.parameters" :media="comp.media"
                             :componentId="comp.id" :sessionId="0" :confirmedAt="null" active />
      <div v-else-if="comp.type === 'ADDON'" class="card preview-stand-in">
        <AppIcon name="puzzle" :size="20" />
        <div>
          <strong>{{ comp.name }}</strong>
          <p class="m-0 text-muted">{{ $t('preview.addon') }}</p>
        </div>
        <button type="button" class="btn-secondary btn-sm" data-testid="preview-addon-try" @click="tryAddon(comp)">
          {{ $t('preview.addon_try') }}
        </button>
      </div>
      <StandardPresentation v-else-if="comp.type === 'PRESENTATION'" :presentation="comp.presentation" preview />
      <div v-else-if="comp.type === 'DEVICE_SETUP' || comp.type === 'RECORDING_UPLOAD'" class="card preview-stand-in">
        <AppIcon :name="comp.type === 'DEVICE_SETUP' ? 'plug' : 'upload'" :size="20" />
        <div>
          <strong>{{ comp.name }}</strong>
          <p class="m-0 text-muted">{{ $t(comp.type === 'DEVICE_SETUP' ? 'preview.device_setup' : 'preview.recording_upload') }}</p>
        </div>
      </div>
      <div v-else class="card preview-stand-in">
        <AppIcon name="alert" tone="warn" /> {{ $t('views.runner.unknown_component') }}: {{ comp.type }}
      </div>
    </div>

    <AddonTestModal v-if="addon" :isOpen="true" :code="addon.code" :manifest="addon.manifest" :settings="addon.settings"
                    :mediaFiles="addon.media" @close="addon = null" />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { checkAddon } from '@/utils/addons/addons'
import AppIcon from '@/components/ui/AppIcon.vue'
import AddonTestModal from '@/components/domain/addons/AddonTestModal.vue'
import StandardTextBlock from '@/components/domain/runner/StandardTextBlock.vue'
import StandardMetadataForm from '@/components/domain/runner/StandardMetadataForm.vue'
import StandardMediaBlock from '@/components/domain/runner/StandardMediaBlock.vue'
import StandardDocumentBlock from '@/components/domain/runner/StandardDocumentBlock.vue'
import StandardGalleryBlock from '@/components/domain/runner/StandardGalleryBlock.vue'
import StandardPresentation from '@/components/domain/runner/StandardPresentation.vue'

defineProps({
  page: { type: Object, required: true }
})

const addon = ref(null)
const tryAddon = (component) => {
  const checked = checkAddon(component.parameters?.html || '')
  addon.value = {
    code: checked.code, manifest: checked.manifest, settings: component.parameters?.settings || {},
    media: (component.addon_media || []).map(file => ({ name: file.name, media_type: file.media_type, url: file.url }))
  }
}
</script>

<style scoped>
.preview-page { min-height: 120px; }
.component-wrapper { margin-bottom: 20px; }
.preview-stand-in { display: flex; align-items: center; gap: var(--space-3); padding: var(--space-4); }
.preview-stand-in > div { flex: 1; min-width: 0; }
</style>
