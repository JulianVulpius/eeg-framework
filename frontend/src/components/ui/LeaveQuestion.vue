<template>
  <BaseModal :isOpen="!!question" :title="$t('unsaved.title')" :confirm-discard="false" @close="stay">
    <p class="leave-text">{{ question?.text || $t('unsaved.text') }}</p>
    <div class="modal-actions">
      <button type="button" class="btn-secondary" :disabled="busy" data-testid="leave-stay" @click="stay">{{ $t('modal.keep_editing') }}</button>
      <button type="button" :class="question?.canSave ? 'btn-secondary' : 'btn-danger'" :disabled="busy" data-testid="leave-discard" @click="discard">
        {{ $t('modal.discard') }}
      </button>
      <button v-if="question?.canSave" type="button" class="btn-primary" :disabled="busy" data-testid="leave-save" @click="save">
        {{ $t('actions.save') }}
      </button>
    </div>
  </BaseModal>
</template>

<script setup>
import BaseModal from '@/components/ui/BaseModal.vue'
import { useLeaveQuestion } from '@/composables/useUnsaved'

const { question, busy, stay, discard, save } = useLeaveQuestion()
</script>

<style scoped>
.leave-text { margin: 0; }
</style>
