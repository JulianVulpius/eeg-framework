<template>
  <label v-if="auth.can('settings', 'view')" class="checkbox-option setting-switch" :for="`settings-${field}`">
    <input :id="`settings-${field}`" type="checkbox" :checked="on" :disabled="!auth.can('settings', 'edit') || busy || on === null"
           :data-testid="`setting-${field}`" @change="change" />
    <span>
      {{ $t(`settings.${field}`) }}
      <small class="hint-text"><IconText :text="$t(`settings.${field}_hint`)" /></small>
    </span>
  </label>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import IconText from '@/components/ui/IconText.vue'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useToast } from '@/composables/useToast'

const props = defineProps({ field: { type: String, required: true } })
const emit = defineEmits(['changed'])

const { t } = useI18n()
const auth = useAuth()
const { showToast } = useToast()
const on = ref(null)
const busy = ref(false)

const change = async (event) => {
  const wanted = event.target.checked
  busy.value = true
  try {
    const answer = (await api.put('admin/settings/', { [props.field]: wanted }, { hideToast: true })).data
    on.value = !!answer[props.field]
    await auth.refresh()
    showToast(t('settings.saved'), 'success')
    emit('changed', on.value)
  } catch (error) {
    event.target.checked = !!on.value
    reportApiError(error)
  } finally {
    busy.value = false
  }
}

onMounted(async () => {
  if (!auth.can('settings', 'view')) return
  try {
    on.value = !!(await api.get('admin/settings/')).data[props.field]
  } catch (error) {
    reportApiError(error)
  }
})
</script>

<style scoped>
.setting-switch { margin-bottom: var(--space-4); padding: var(--space-3) var(--space-4); border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--surface); }
.setting-switch input { margin-top: 4px; }
</style>
