<template>
  <BaseModal :isOpen="!!session" :title="$t('views.history.notes_title', { name: session?.label })" @close="$emit('close')">
    <form @submit.prevent="save">
      <div class="form-group">
        <label for="session-notes">{{ $t('views.history.notes') }}</label>
        <textarea id="session-notes" v-model="text" rows="6" class="form-control" :placeholder="$t('views.history.notes_placeholder')"></textarea>
        <p v-if="hasBoth" class="hint-text" role="alert"><strong>{{ $t('views.history.notes_both') }}</strong></p>
        <p v-else class="hint-text"><IconText :text="$t('views.history.notes_hint')" /></p>
      </div>
      <div class="modal-actions">
        <button type="button" class="btn-secondary" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
        <button type="submit" class="btn-primary">{{ $t('actions.save') }}</button>
      </div>
    </form>
  </BaseModal>
</template>

<script setup>
import { ref, watch } from 'vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import IconText from '@/components/ui/IconText.vue'
import api, { reportApiError } from '@/services/api'

const props = defineProps({ session: { type: Object, default: null } })
const emit = defineEmits(['close', 'saved'])

const text = ref('')
const hasBoth = ref(false)
let stored = ''
watch(() => props.session, async (session) => {
  if (!session) return
  hasBoth.value = false
  text.value = stored = session.notes
  const { data } = await api.get(`sessions/${session.id}/`, { silentErrors: true }).catch(() => ({ data: session }))
  if (props.session?.id === session.id && text.value === session.notes) text.value = stored = data.notes
})

const changedElsewhere = async () => {
  const { notes } = (await api.get(`sessions/${props.session.id}/`)).data
  if ([stored, text.value].includes(notes)) return false
  text.value = [notes, text.value].filter(Boolean).join('\n')
  stored = notes
  return true
}

const save = async () => {
  try {
    hasBoth.value = await changedElsewhere()
    if (hasBoth.value) return
    await api.patch(`sessions/${props.session.id}/`, { notes: text.value })
    emit('close')
    emit('saved')
  } catch (error) { reportApiError(error) }
}
</script>
