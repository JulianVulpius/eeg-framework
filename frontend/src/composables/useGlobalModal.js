import { ref } from 'vue'

const isWarningOpen = ref(false)
const warningTitle = ref('')
const warningMessage = ref('')

const isConfirmOpen = ref(false)
const confirmOptions = ref({})
let confirmActionCallback = null

export function useGlobalModal() {
  const showWarning = (message, title = 'common.warning') => {
    warningTitle.value = title
    warningMessage.value = message
    isWarningOpen.value = true
  }

  const closeWarning = () => {
    isWarningOpen.value = false
  }

  const requireConfirmation = (actionCallback, options = {}) => {
    confirmActionCallback = actionCallback
    confirmOptions.value = options || {}
    isConfirmOpen.value = true
  }

  const confirm = async (context = {}) => {
    if (confirmActionCallback) {
      await confirmActionCallback(context)
    }
    isConfirmOpen.value = false
    confirmActionCallback = null
    confirmOptions.value = {}
  }

  const cancelConfirm = () => {
    isConfirmOpen.value = false
    confirmActionCallback = null
    confirmOptions.value = {}
  }

  return {
    isWarningOpen, warningTitle, warningMessage, showWarning, closeWarning,
    isConfirmOpen, confirmOptions, requireConfirmation, confirm, cancelConfirm
  }
}
