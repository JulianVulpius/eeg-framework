<template>
  <router-view />
  <ToastContainer />
  <ConfirmDeleteModal :isOpen="isConfirmOpen" :options="confirmOptions" @confirm="confirm" @cancel="cancelConfirm" />
  <LeaveQuestion />
  <WarningModal :isOpen="isWarningOpen" :title="$t(warningTitle || 'common.warning')" :message="warningMessage" @close="closeWarning" />
</template>

<script setup>
import ToastContainer from '@/components/ui/ToastContainer.vue'
import WarningModal from '@/components/ui/WarningModal.vue'
import ConfirmDeleteModal from '@/components/ui/ConfirmDeleteModal.vue'
import LeaveQuestion from '@/components/ui/LeaveQuestion.vue'
import { watch } from 'vue'
import { useAuth } from '@/composables/useAuth'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { setToastPreferences } from '@/composables/useToast'
import { applyPreferences } from '@/utils/accounts/preferences'

const {
  isWarningOpen, warningTitle, warningMessage, closeWarning,
  isConfirmOpen, confirmOptions, confirm, cancelConfirm
} = useGlobalModal()

const auth = useAuth()
watch(() => auth.user.value?.preferences || auth.labPreferences.value, (preferences) => {
  applyPreferences(preferences, document.documentElement)
  setToastPreferences(preferences)
}, { immediate: true, deep: true })
</script>
