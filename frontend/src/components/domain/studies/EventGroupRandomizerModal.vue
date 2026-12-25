<template>
  <BaseModal :isOpen="isOpen" :title="$t('views.events.randomize_assignment')" width="800px" :confirm-discard="false" @close="$emit('close')">
    <div class="form-group">
      <h3 class="part-title">{{ $t('views.events.select_groups_to_randomize') }}</h3>
      <div class="group-choice" data-testid="random-groups">
        <label v-for="group in eventGroups" :key="group.id" class="checkbox-label">
          <input v-model="groups" type="checkbox" :value="group.id" /> {{ group.name }}
        </label>
      </div>
      <p v-if="groups.length < 2" class="hint">{{ $t('views.events.need_at_least_two_groups') }}</p>
    </div>
    <h3 class="part-title">{{ $t('views.events.subjects_to_randomize') }}</h3>
    <BaseTransferList
      v-model="chosen" :options="people" :leftTitle="$t('views.events.available_subjects')" :rightTitle="$t('views.events.selected_subjects')"
      :enableOrdering="false"
    />
    <div class="modal-actions">
      <button type="button" class="btn-secondary" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
      <button type="button" class="btn-primary" :disabled="groups.length < 2 || !chosen.length" data-testid="random-run" @click="run">
        <AppIcon name="dice" /> {{ $t('views.events.randomize_btn') }}
      </button>
    </div>
  </BaseModal>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseTransferList from '@/components/ui/BaseTransferList.vue'
import { allocateToGroups } from '@/utils/random'

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  eventGroups: { type: Array, default: () => [] },
  rows: { type: Array, default: () => [] }
})
const emit = defineEmits(['close', 'randomized'])

const groups = ref([])
const chosen = ref([])
const people = computed(() => props.rows.map(row => ({ id: row.subject, name: row.name ? `${row.identifier} (${row.name})` : row.identifier })))

watch(() => props.isOpen, (open) => {
  if (!open) return
  groups.value = props.eventGroups.map(group => group.id)
  chosen.value = props.rows.filter(row => !row.groups.length).map(row => row.subject)
})

const run = () => {
  const allocation = new Map(allocateToGroups(chosen.value, groups.value).map(({ subject, group }) => [subject, group]))
  emit(
    'randomized',
    props.rows
      .filter((row) => allocation.has(row.subject))
      .map((row) => [row.subject, [...row.groups.filter((id) => !groups.value.includes(id)), allocation.get(row.subject)]])
  )
  emit('close')
}
</script>

<style scoped>
.part-title { margin: 0 0 var(--space-2); font-size: var(--fs-base); font-weight: var(--fw-semibold); }
.group-choice { display: flex; flex-wrap: wrap; gap: var(--space-2) var(--space-4); }
.checkbox-label { display: inline-flex; align-items: center; gap: var(--space-2); margin: 0; font-weight: normal; }
</style>
