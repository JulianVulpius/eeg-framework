<template>
  <BaseModal :isOpen="!!session" :title="text('title', { name: session?.label })" :confirm-discard="false" @close="$emit('close')">
    <form @submit.prevent="assign">
      <BaseSearchSelect v-model="chosen" input-id="session-subject" :options="options" :label="text('who')"
                        :placeholder="$t('views.launcher.search_subject')" required />
      <p v-if="found?.problem" class="note note-warning" role="alert">{{ text(`problem_${found.problem}`) }}</p>
      <template v-else-if="found">
        <p class="note note-info" role="status">
          {{ text(found.swap ? 'will_swap' : 'will_move') }} {{ found.group ? text('other_group') : '' }}
        </p>
        <p v-if="found.links_end" class="note note-warning">{{ text('links_end') }}</p>
      </template>
      <p class="hint-text">{{ text('what_moves') }}</p>
      <div class="modal-actions">
        <button type="button" class="btn-secondary" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
        <button type="submit" class="btn-primary" :disabled="!found || !!found.problem || busy">{{ text(found?.swap ? 'swap' : 'move') }}</button>
      </div>
    </form>
  </BaseModal>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import { useFormatters } from '@/composables/useFormatters'
import { useToast } from '@/composables/useToast'
import api, { reportApiError } from '@/services/api'
import { latestOnly } from '@/utils/latest'
import { nameWithIdentifier } from '@/utils/participants/subjects'

const props = defineProps({
  session: { type: Object, default: null },
  subjects: { type: Array, required: true },
  assignments: { type: Array, required: true }
})
const emit = defineEmits(['close', 'saved'])

const { t } = useI18n()
const { formatDate } = useFormatters()
const { showToast } = useToast()

const chosen = ref(null)
const found = ref(null)
const busy = ref(false)

const identifierOf = (id) => props.subjects.find(person => person.id === id)?.identifier || ''
const options = computed(() => {
  const members = new Set(props.assignments.filter(entry => entry.event === props.session?.eventId).map(entry => entry.subject))
  return props.subjects.filter(person => members.has(person.id) && person.id !== props.session?.subjectId)
    .map(person => ({ id: person.id, name: nameWithIdentifier(person) }))
})
const text = (key, more) => t(`views.sessions.reassign.${key}`, {
  from: props.session?.raw.subject_identifier, to: identifierOf(chosen.value), appointment: props.session?.pageGroupName,
  group: found.value?.group, order: found.value?.order, date: formatDate(found.value?.swap?.start_datetime), ...more
})

watch(() => props.session, () => { chosen.value = null })
const isLatest = latestOnly()
watch(chosen, async (to) => {
  const current = isLatest()
  found.value = null
  if (!to) return
  try {
    const { data } = await api.get(`sessions/${props.session.id}/reassign/`, { params: { to } })
    if (current()) found.value = data
  } catch (error) { reportApiError(error) }
})

const assign = async () => {
  busy.value = true
  try {
    await api.post(`sessions/${props.session.id}/reassign/`, {
      to: chosen.value, from: props.session.subjectId, swap: found.value.swap?.id ?? null
    }, { hideToast: true })
    showToast(text('done'), 'success')
  } catch (error) {
    reportApiError(error)
    if (error.response?.status !== 409) return
  } finally {
    busy.value = false
  }
  emit('close')
  emit('saved')
}
</script>
