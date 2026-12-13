<template>
  <div class="image-box-container">
    <div v-if="assetDetails" class="preview-content-wrapper">
      
      <div class="category-wrapper" v-if="mediaCategories && mediaCategories.length > 0">
        <BaseSearchSelect
          v-model="selectedCategory"
          :options="mediaCategories"
          :placeholder="$t('views.events.select_media_category') || 'Kategorie'"
          :nullLabel="$t('master_data.none')"
          @update:modelValue="updateCategory"
        />
      </div>

      <div class="preview-container" v-if="assetDetails.file_exists">
        <img :src="assetUrl" alt="Preview" class="preview-img" />
        <button class="delete-overlay-btn" @click="handleDelete" :title="$t('actions.delete_image')"><AppIcon name="trash" /></button>
      </div>

      <div class="preview-container error-state" v-else>
        <div class="error-content">
          <span class="error-icon"><AppIcon name="alert" tone="error" :size="32" /></span>
          <span class="error-text">{{ $t('common.file_not_found') }}</span>
        </div>
        <button class="delete-overlay-btn" @click="handleDelete" :title="$t('actions.delete_image')"><AppIcon name="trash" /></button>
      </div>

    </div>
    
    <div v-else class="loading-container">
      <span class="spinner-text">{{ $t('common.loading') }}...</span>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import api from '@/services/api'
import { useGlobalModal } from '@/composables/useGlobalModal'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'

const props = defineProps({
  assetId: { type: [Number, String], required: true },
  mediaCategories: { type: Array, default: () => [] } 
})
const emit = defineEmits(['deleted'])

const { t } = useI18n()
const { showWarning, requireConfirmation } = useGlobalModal()

const assetDetails = ref(null)
const assetUrl = ref(null)
const selectedCategory = ref(null)

const loadAsset = async (id) => {
  if (!id) return
  try {
    const res = await api.get(`media/assets/${id}/`)
    assetDetails.value = res.data
    selectedCategory.value = res.data.category 
    
    let url = res.data.file
    if (url && url.startsWith('/')) {
       const baseUrl = (import.meta.env.VITE_API_URL)
       url = baseUrl + url
    }
    assetUrl.value = url
  } catch (err) {
    console.error('loading the image failed', err)
    showWarning(t('common.error_loading'), t('common.error'))
  }
}

const updateCategory = async (newVal) => {
  try {
    await api.patch(`media/assets/${props.assetId}/`, { category: newVal || null })
  } catch (err) {
    console.error('saving the category failed', err)
    showWarning(t('common.error_saving'), t('common.error'))
  }
}

const handleDelete = () => {
  requireConfirmation(async () => {
    try {
      await api.delete(`media/assets/${props.assetId}/`)
      emit('deleted') 
      assetDetails.value = null
      assetUrl.value = null
    } catch (err) {
      console.error('deleting the image failed', err)
      showWarning(t('common.error_saving') || 'Delete failed', t('common.error'))
    }
  }, { previewUrl: `media/assets/${props.assetId}/delete-preview/` })
}

onMounted(() => loadAsset(props.assetId))
watch(() => props.assetId, (newId) => loadAsset(newId))
</script>

<style scoped>
.image-box-container { width: 100%; height: 100%; min-height: 220px; border-radius: var(--radius-lg); overflow: hidden; border: 1px solid var(--border); background: var(--surface); box-shadow: var(--shadow-sm); display: flex; flex-direction: column; padding: 15px; min-width: 0; }
.preview-content-wrapper { display: flex; flex-direction: column; gap: 15px; width: 100%; height: 100%; min-width: 0; }
.category-wrapper { width: 100%; min-width: 0; }
.preview-container { position: relative; flex: 1; display: flex; align-items: center; justify-content: center; background: var(--surface-2); border-radius: var(--radius); overflow: hidden; min-width: 0; }
.preview-img { max-width: 100%; max-height: 100%; object-fit: contain; }
.loading-container { display: flex; justify-content: center; align-items: center; height: 100%; color: var(--text-muted); font-weight: 500; font-size: var(--fs-base); }
.delete-overlay-btn { position: absolute; top: 8px; right: 8px; background: var(--danger); color: var(--on-accent); border: none; border-radius: var(--radius-sm); padding: 6px 10px; cursor: pointer; transition: all 0.2s; font-size: var(--fs-lg); z-index: 10; }
.delete-overlay-btn:hover { transform: scale(1.1); background: var(--danger-hover); }
.error-state { background: var(--warning-subtle); border: 1px dashed var(--danger); }
.error-content { display: flex; flex-direction: column; align-items: center; text-align: center; color: var(--danger-text); padding: 10px; }
.error-icon { display: inline-flex; color: var(--warning-text); margin-bottom: 5px; }
.error-text { font-size: var(--fs-sm); font-weight: 600; }
</style>