<template>
  <div class="lr-start" data-testid="labrecorder-start-box">
    <template v-if="info?.can_start">
      <button type="button" class="btn btn-secondary btn-sm" :disabled="busy || !control" data-testid="labrecorder-start" @click="start">
        <AppIcon name="record" /> {{ busy ? $t('lsl.labrecorder.starting') : $t('lsl.labrecorder.start') }}
      </button>
      <small class="text-muted">{{ $t('lsl.labrecorder.start_hint') }}</small>
    </template>
    <small v-else-if="info && !info.local" class="text-muted">{{ $t('lsl.labrecorder.remote') }}</small>
    <small v-else class="text-muted"><IconText :text="$t('lsl.labrecorder.not_found')" /></small>
    <p v-if="problem" class="note note-danger m-0">{{ problem }}</p>
  </div>
</template>

<script setup>
import IconText from '@/components/ui/IconText.vue'
import { ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import { engineError, lslApi } from '@/services/engineApi'

defineProps({
  info: { type: Object, default: null },
  control: { type: Boolean, default: true }
})
const emit = defineEmits(['started'])
const { t } = useI18n()
const busy = ref(false)
const problem = ref('')

const start = async () => {
  busy.value = true
  problem.value = ''
  try {
    const result = await lslApi.startLabRecorder()
    if (!result.reachable) problem.value = t('lsl.labrecorder.no_answer')
    emit('started', result)
  } catch (error) {
    problem.value = engineError(error, t('lsl.labrecorder.failed'))
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.lr-start { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2); margin-top: var(--space-1); }
</style>
