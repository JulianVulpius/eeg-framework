<template>
  <BaseModal :isOpen="crud.isDialogOpen.value" :title="crud.dialogTitle.value" :customClass="wide ? 'large-modal' : ''" @close="crud.closeDialog">
    <form :data-testid="testid && `${testid}-dialog`" @submit.prevent="$emit('save')">
      <slot></slot>
      <BaseInputError :message="crud.fieldErrors.value.non_field_errors" />
      <div class="modal-actions">
        <button type="button" class="btn-secondary" @click="crud.closeDialog">{{ $t('actions.cancel') }}</button>
        <button type="submit" class="btn-primary" :disabled="busy || crud.sending.value" :data-testid="testid && `${testid}-save`">{{ saveLabel || $t('actions.save') }}</button>
      </div>
    </form>
  </BaseModal>
</template>

<script setup>
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseModal from '@/components/ui/BaseModal.vue'

defineProps({
  crud: { type: Object, required: true },
  wide: { type: Boolean, default: false },
  busy: { type: Boolean, default: false },
  saveLabel: { type: String, default: '' },
  testid: { type: String, default: undefined }
})
defineEmits(['save'])
</script>
