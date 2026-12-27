<template>
  <div v-if="isOpen" class="modal-overlay" @click.self="$event.detail < 2 && requestClose()">
    <div
      ref="dialog"
      class="modal-content"
      :class="customClass"
      role="dialog"
      aria-modal="true"
      :aria-labelledby="titleId"
      tabindex="-1"
      @keydown="onKeydown"
      @click.capture="ignoreDoubleClick"
      @submit="onSubmit"
      @input="onEdit"
      @change="onEdit"
    >

      <div class="modal-header">
        <h2 :id="titleId">{{ title }}</h2>
        <button type="button" class="modal-close-x" :title="$t('actions.close')" :aria-label="$t('actions.close')" @click="requestClose">
          <AppIcon name="x" :size="18" />
        </button>
      </div>

      <div v-if="askDiscard" class="discard-bar" role="alert" data-testid="discard-bar">
        <span>{{ $t('modal.unsaved_question') }}</span>
        <span class="discard-actions">
          <button ref="keepButton" type="button" class="btn-secondary btn-sm" @click="keepEditing">{{ $t('modal.keep_editing') }}</button>
          <button type="button" class="btn-danger btn-sm" data-testid="discard-changes" @click="discard">{{ $t('modal.discard') }}</button>
        </span>
      </div>

      <div v-if="errorMessage" class="error-box" role="alert">
        <strong>{{ $t('common.error') }}:</strong> {{ errorMessage }}
      </div>

      <div class="modal-body">
        <slot></slot>
      </div>

      <div v-if="$slots.actions" class="modal-actions">
        <slot name="actions"></slot>
      </div>

    </div>
  </div>
</template>

<script setup>
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { holdUnsaved } from '@/composables/useUnsaved'
import { focusFirstInvalid } from '@/utils/ui/firstInvalid'
import { openDialogs } from '@/utils/ui/openDialogs'

const props = defineProps({
  isOpen: Boolean,
  title: String,
  errorMessage: { type: String, default: '' },
  customClass: { type: String, default: '' },
  confirmDiscard: { type: Boolean, default: true }
})
const emit = defineEmits(['close'])

const dirty = ref(false)
const sent = ref(false)
const askDiscard = ref(false)
const keepButton = ref(null)

const isHere = (element) => !!element && element.closest('[role="dialog"]') === dialog.value
const onEdit = (event) => {
  if (!props.confirmDiscard || !isHere(event.target) || !isHere(event.target.closest('form'))) return
  dirty.value = true
  sent.value = false
}
const onSubmit = () => {
  sent.value = true
  focusFirstInvalid(dialog.value)
}
const ignoreDoubleClick = (event) => {
  if (!event.target?.closest?.('.modal-actions .btn-primary, .modal-actions .btn-danger, button[type="submit"]')) return
  sent.value = true
  if (event.detail < 2) return
  event.preventDefault()
  event.stopPropagation()
}
const requestClose = async () => {
  if (!dirty.value) {
    emit('close')
    return
  }
  askDiscard.value = true
  await nextTick()
  keepButton.value?.focus()
}
const keepEditing = () => {
  askDiscard.value = false
  dialog.value?.focus()
}
const discard = () => {
  askDiscard.value = false
  dirty.value = false
  emit('close')
}

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
const titleId = `modal-title-${Math.random().toString(36).slice(2, 9)}`
const dialog = ref(null)
let returnFocusTo = null
let releases = []

const focusables = () => Array.from(dialog.value?.querySelectorAll(FOCUSABLE) || [])
  .filter(element => element.offsetParent !== null || element === document.activeElement)

const firstField = () => {
  const field = dialog.value.querySelector('.modal-body input:not([disabled]):not([type="hidden"]), .modal-body select, .modal-body textarea')
  const chosen = field?.type === 'radio' && [...dialog.value.querySelectorAll('input[type="radio"]:checked')].find(radio => radio.name === field.name)
  return chosen || field || dialog.value
}

const onStrayKey = (event) => { if (!props.confirmDiscard && event.target === document.body) onKeydown(event) }

const onOpen = async () => {
  dirty.value = false
  sent.value = false
  askDiscard.value = false
  returnFocusTo = document.activeElement
  openDialogs.push(titleId)
  document.addEventListener('keydown', onStrayKey)
  document.documentElement.classList.add('has-modal')
  releases = [
    holdUnsaved({ isDirty: () => dirty.value && !sent.value, discard }),
    holdUnsaved({ isDirty: () => dirty.value, onlyOnClose: true })
  ]
  await nextTick()
  if (dialog.value) firstField().focus()
}

const onClose = () => {
  releases.forEach(release => release())
  releases = []
  document.removeEventListener('keydown', onStrayKey)
  const index = openDialogs.lastIndexOf(titleId)
  if (index !== -1) openDialogs.splice(index, 1)
  if (!openDialogs.length) document.documentElement.classList.remove('has-modal')
  if (returnFocusTo && typeof returnFocusTo.focus === 'function' && document.contains(returnFocusTo)) {
    returnFocusTo.focus()
  }
  returnFocusTo = null
}

const onKeydown = (event) => {
  if (openDialogs[openDialogs.length - 1] !== titleId) return
  if (event.key === 'Escape') {
    event.stopPropagation()
    if (askDiscard.value) keepEditing()
    else requestClose()
    return
  }
  if (event.key === 'Tab') {
    const items = focusables()
    if (!items.length) { event.preventDefault(); return }
    const first = items[0]
    const last = items[items.length - 1]
    if (event.shiftKey && (document.activeElement === first || document.activeElement === dialog.value)) {
      event.preventDefault()
      last.focus()
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault()
      first.focus()
    }
  }
}

watch(() => props.isOpen, (open, wasOpen) => {
  if (open && !wasOpen) onOpen()
  else if (!open && wasOpen) onClose()
}, { immediate: true })

onBeforeUnmount(() => { if (props.isOpen) onClose() })

defineExpose({
  settled: (everything = true) => {
    sent.value = false
    if (everything) dirty.value = false
  }
})
</script>
