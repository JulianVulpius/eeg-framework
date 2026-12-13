<template>
  <div class="card" :class="{ 'is-locked': locked }">
    <h3 class="card-title">{{ $t('views.session_control.trigger_roles') }}</h3>

      <div class="form-group">
        <BaseSearchSelect v-model="roleStart" :options="options" :label="$t('views.session_control.role_start')" />
      </div>
      <div class="form-group mt-10">
        <BaseSearchSelect v-model="roleEnd" :options="options" :label="$t('views.session_control.role_end')" />
      </div>

      <template v-if="showTransitionRoles">
        <div class="form-group mt-10">
          <BaseSearchSelect v-model="roleTransStart" :options="options" :label="$t('views.session_control.role_trans_start')" />
        </div>
        <div class="form-group mt-10">
          <BaseSearchSelect v-model="roleTransEnd" :options="options" :label="$t('views.session_control.role_trans_end')" />
        </div>
      </template>

      <template v-if="showPauseRoles">
        <div class="form-group mt-10">
          <BaseSearchSelect v-model="rolePauseStart" :options="options" :label="$t('views.session_control.role_pause_start')" />
        </div>
        <div class="form-group mt-10">
          <BaseSearchSelect v-model="rolePauseEnd" :options="options" :label="$t('views.session_control.role_pause_end')" />
        </div>
      </template>
  </div>
</template>

<script setup>
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'

defineProps({
  options: { type: Array, default: () => [] },
  showTransitionRoles: { type: Boolean, default: false },
  showPauseRoles: { type: Boolean, default: false },
  locked: { type: Boolean, default: false }
})

const roleStart = defineModel('roleStart')
const roleEnd = defineModel('roleEnd')
const roleTransStart = defineModel('roleTransStart')
const roleTransEnd = defineModel('roleTransEnd')
const rolePauseStart = defineModel('rolePauseStart')
const rolePauseEnd = defineModel('rolePauseEnd')
</script>

<style scoped>
.is-locked { opacity: 0.7; pointer-events: none; }
</style>
