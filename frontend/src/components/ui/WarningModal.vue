<template>
  <BaseModal 
    :isOpen="isOpen" 
    :title="title || $t('common.warning')" 
    @close="handleClose"
  >
    <div class="dialog-message is-warning">
      <div class="dialog-message-icon"><AppIcon name="alert" :size="28" /></div>
      <p class="dialog-message-text">{{ message }}</p>
    </div>
    
    <div class="modal-actions">
      <button 
        v-if="!hideCancel" 
        type="button" 
        class="btn-secondary" 
        @click="handleClose"
      >
        {{ cancelText || $t('actions.cancel') }}
      </button>
      <button 
        type="button" 
        class="btn-warning" 
        @click="handleConfirm"
      >
        {{ confirmText || 'OK' }}
      </button>
    </div>
  </BaseModal>
</template>

<script setup>
import BaseModal from './BaseModal.vue'
import AppIcon from '@/components/ui/AppIcon.vue'

defineProps({
  isOpen: { type: Boolean, required: true },
  title: { type: String, default: '' },
  message: { type: String, required: true },
  cancelText: { type: String, default: '' },
  confirmText: { type: String, default: '' },
  hideCancel: { type: Boolean, default: true }
})

const emit = defineEmits(['cancel', 'confirm', 'close'])

const handleClose = () => {
  emit('cancel')
  emit('close')
}

const handleConfirm = () => {
  emit('confirm')
  emit('close')
}
</script>
