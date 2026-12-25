<template>
  <div class="toast-container" :class="[`toast-${placement.vertical}`, `toast-${placement.horizontal}`]" data-testid="toasts">
    <TransitionGroup :name="`toast-slide-${placement.horizontal === 'center' ? placement.vertical : placement.horizontal}`" tag="div"
                     class="toast-stack">
      <div
        v-for="toast in ordered"
        :key="toast.id"
        class="toast"
        :class="`toast-${toast.type}`"
        :role="toast.type === 'error' ? 'alert' : 'status'"
        :aria-live="toast.type === 'error' ? 'assertive' : 'polite'"
        @mouseenter="pauseToast(toast.id)"
        @mouseleave="resumeToast(toast.id)"
        @focusin="pauseToast(toast.id)"
        @focusout="resumeToast(toast.id)"
      >
        <span class="toast-icon" aria-hidden="true">
          <svg viewBox="0 0 20 20" width="18" height="18">
            <template v-if="toast.type === 'success'"><path d="M5 10.5l3.2 3.2L15 6.8" /></template>
            <template v-else-if="toast.type === 'warning'"><path d="M10 6v5" /><circle cx="10" cy="14.2" r="0.6" /></template>
            <template v-else-if="toast.type === 'error'"><path d="M6.5 6.5l7 7M13.5 6.5l-7 7" /></template>
            <template v-else-if="toast.type === 'deleted'"><path d="M5.5 6.5h9M8.5 6.5V5h3v1.5M7 6.5l.6 8h4.8l.6-8" /></template>
            <template v-else><path d="M10 9v5" /><circle cx="10" cy="6.3" r="0.6" /></template>
          </svg>
        </span>
        <span class="toast-message">
          <IconText :text="toast.message" />
          <span v-if="toast.count > 1" class="toast-count">×{{ toast.count }}</span>
        </span>
        <button type="button" class="toast-close" :title="$t('actions.close')" :aria-label="$t('actions.close')" @click="removeToast(toast.id)">
          <svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true"><path d="M4 4l8 8M12 4l-8 8" /></svg>
        </button>
        <span
          :key="toast.round"
          class="toast-progress"
          :class="{ 'is-paused': toast.paused }"
          :style="{ animationDuration: `${toast.duration}ms` }"
          aria-hidden="true"
        ></span>
      </div>
    </TransitionGroup>
  </div>
</template>

<script setup>
import IconText from '@/components/ui/IconText.vue'
import { computed } from 'vue'
import { useToast } from '@/composables/useToast'
import { toastPlacement } from '@/utils/accounts/preferences'

const { toasts, preferences, removeToast, pauseToast, resumeToast } = useToast()
const placement = computed(() => toastPlacement(preferences.value.toast_position))
const ordered = computed(() => (placement.value.vertical === 'top' ? [...toasts.value].reverse() : toasts.value))
</script>
