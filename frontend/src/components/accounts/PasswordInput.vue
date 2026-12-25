<template>
  <div class="password-input">
    <input
      :id="id" :value="modelValue" :type="visible ? 'text' : 'password'" :autocomplete="autocomplete" :required="required"
      class="form-control"
      spellcheck="false" autocapitalize="off" @input="$emit('update:modelValue', $event.target.value)"
    />
    <button
      type="button" class="btn-icon password-eye" :aria-pressed="visible ? 'true' : 'false'"
      :aria-label="visible ? $t('auth.hide_password') : $t('auth.show_password')"
      :title="visible ? $t('auth.hide_password') : $t('auth.show_password')" data-testid="password-eye"
      @click="visible = !visible"
    >
      <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"
           stroke-linejoin="round" aria-hidden="true">
        <path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="3" />
        <path v-if="visible" d="M3 3l18 18" />
      </svg>
    </button>
  </div>
</template>

<script setup>
import { ref } from 'vue'

defineProps({
  modelValue: { type: String, default: '' },
  id: { type: String, default: undefined },
  autocomplete: { type: String, default: 'current-password' },
  required: { type: Boolean, default: false }
})
defineEmits(['update:modelValue'])
const visible = ref(false)
</script>

<style scoped>
.password-input { position: relative; display: flex; align-items: center; }
.password-input .form-control { padding-right: 2.75rem; width: 100%; }
.password-eye { position: absolute; right: var(--space-1); top: 50%; transform: translateY(-50%); }
</style>
