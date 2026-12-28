<template>
  <BaseModal :isOpen="true" :title="$t('presentation_flow.title')" @close="$emit('close')">
    <form data-testid="flow-dialog" @submit.prevent="$emit('save', flowOf(form))">
      <p class="hint-text">{{ $t('presentation_flow.intro') }}</p>
      <PresentationOptions v-model="form" :shortest="shortest" />
      <div class="modal-actions">
        <button v-if="flow" type="button" class="btn-secondary leave-open" data-testid="flow-open" @click="$emit('save', null)">
          {{ $t('presentation_flow.leave_open') }}
        </button>
        <button type="button" class="btn-secondary" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
        <button type="submit" class="btn-primary" data-testid="flow-save">{{ $t('presentation_flow.set') }}</button>
      </div>
    </form>
  </BaseModal>
</template>

<script setup>
import { ref } from 'vue'
import PresentationOptions from '@/components/domain/presentation/PresentationOptions.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import { flowOf } from '@/utils/sessions/presentationFlow'

const props = defineProps({
  flow: { type: Object, default: null },
  shortest: { type: Number, default: Infinity }
})
defineEmits(['close', 'save'])

const form = ref(flowOf(props.flow))
</script>

<style scoped>
.leave-open { margin-right: auto; }
</style>
