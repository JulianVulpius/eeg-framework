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
      @submit="sent = true"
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

const onEdit = (event) => {
  if (!props.confirmDiscard || !event.target?.closest?.('form')) return
  dirty.value = true
  sent.value = false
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
const openStack = BaseModalStack()
const titleId = `modal-title-${Math.random().toString(36).slice(2, 9)}`
const dialog = ref(null)
let returnFocusTo = null
let release = null

function BaseModalStack() {
  if (!globalThis.__eegModalStack) globalThis.__eegModalStack = []
  return globalThis.__eegModalStack
}

const focusables = () => Array.from(dialog.value?.querySelectorAll(FOCUSABLE) || [])
  .filter(el => el.offsetParent !== null || el === document.activeElement)

const onOpen = async () => {
  dirty.value = false
  sent.value = false
  askDiscard.value = false
  returnFocusTo = document.activeElement
  openStack.push(titleId)
  document.documentElement.classList.add('has-modal')
  release = holdUnsaved({ isDirty: () => dirty.value && !sent.value, discard })
  await nextTick()
  if (!dialog.value) return
  const field = dialog.value.querySelector('.modal-body input:not([disabled]):not([type="hidden"]), .modal-body select, .modal-body textarea')
  ;(field || dialog.value).focus()
}

const onClose = () => {
  release?.()
  release = null
  const index = openStack.lastIndexOf(titleId)
  if (index !== -1) openStack.splice(index, 1)
  if (!openStack.length) document.documentElement.classList.remove('has-modal')
  if (returnFocusTo && typeof returnFocusTo.focus === 'function' && document.contains(returnFocusTo)) {
    returnFocusTo.focus()
  }
  returnFocusTo = null
}

const onKeydown = (event) => {
  if (openStack[openStack.length - 1] !== titleId) return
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

defineExpose({ settled: () => { dirty.value = false } })
</script>
