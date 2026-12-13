<template>
  <div class="image-box-container">
    <div class="upload-controls">
      <input type="file" accept="image/*" @change="onFileChange" ref="fileInput" class="hidden" />
      
      <div v-if="selectedFile" class="pending-upload">
        <div class="mini-preview" v-if="localPreviewUrl">
          <img :src="localPreviewUrl" alt="Local Preview" />
        </div>

        <span class="file-name" :title="selectedFile.name">{{ selectedFile.name }}</span>
        
        <div class="btn-group">
          <button class="btn-primary btn-sm" @click="upload" :disabled="isUploading">
            {{ isUploading ? $t('common.uploading') : $t('actions.save') }}
          </button>
          <button type="button" class="btn-secondary btn-sm" @click="cancelSelection" :disabled="isUploading" :aria-label="$t('actions.cancel')" :title="$t('actions.cancel')"><AppIcon name="x" /></button>
        </div>
      </div>
      
      <button v-else class="btn-secondary" @click="$refs.fileInput.click()">
        {{ $t('actions.select_image') }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import api from '@/services/api'
import { useGlobalModal } from '@/composables/useGlobalModal'

const props = defineProps({
  eventName: { type: String, default: 'general' }
})
const emit = defineEmits(['success'])
const { t } = useI18n()
const { showWarning } = useGlobalModal()

const fileInput = ref(null)
const selectedFile = ref(null)
const localPreviewUrl = ref(null)
const isUploading = ref(false)

const onFileChange = (e) => {
  const file = e.target.files[0]
  if (file) {
    selectedFile.value = file
    localPreviewUrl.value = URL.createObjectURL(file)
  }
}

const cancelSelection = () => {
  selectedFile.value = null
  localPreviewUrl.value = null
  if (fileInput.value) fileInput.value.value = ''
}

const upload = async () => {
  if (!selectedFile.value) return
  isUploading.value = true

  const formData = new FormData()
  formData.append('file', selectedFile.value)
  formData.append('media_type', 'IMAGE')
  formData.append('original_filename', selectedFile.value.name)
  formData.append('event_name', props.eventName)

  try {
    const res = await api.post('media/assets/', formData, { headers: { 'Content-Type': 'multipart/form-data' } })
    emit('success', res.data.id) 
    
    selectedFile.value = null
    localPreviewUrl.value = null
    if (fileInput.value) fileInput.value.value = ''
  } catch (error) {
    console.error('upload failed', error)
    showWarning(t('common.error_saving'), t('common.error'))
  } finally { isUploading.value = false }
}
</script>

<style scoped>
.image-box-container {
  width: 100%;
  height: 100%;
  min-height: 220px;
  border-radius: var(--radius-lg);
  border: 1px dashed var(--border-strong);
  background: var(--surface);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 15px;
}
.upload-controls { display: flex; flex-direction: column; align-items: center; justify-content: center; width: 100%; }
.pending-upload { display: flex; flex-direction: column; gap: 10px; align-items: center; width: 100%; }
.mini-preview { width: 120px; height: 100px; background: var(--surface-3); border-radius: var(--radius-sm); overflow: hidden; }
.mini-preview img { width: 100%; height: 100%; object-fit: cover; }
.file-name { font-size: var(--fs-sm); color: var(--text); max-width: 200px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.btn-group { display: flex; gap: 8px; }
</style>