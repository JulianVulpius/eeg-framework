<template>
  <BaseModal :isOpen="true" :title="$t('add_subjects.title')" @close="$emit('close')">
    <form data-testid="add-subjects" @submit.prevent="save">
      <BaseTabs v-if="mayCreate" v-model="mode" :tabs="modes" :label="$t('add_subjects.title')" idPrefix="add-subjects" class="modes" />

      <div id="add-subjects-panel">
        <template v-if="mode === 'existing'">
          <p v-if="limited" class="note note-info" data-testid="add-subjects-own-study">{{ $t('add_subjects.own_study') }}</p>
          <p v-else-if="!free.length" class="note note-info">{{ $t(subjects.length ? 'add_subjects.all_in' : 'add_subjects.none_yet') }}</p>
          <template v-if="free.length">
            <input v-model="text" type="text" class="form-control" :placeholder="$t('common.search')" :aria-label="$t('common.search')"
                   data-testid="add-subjects-search" />
            <label class="row all">
              <input type="checkbox" :checked="allShown" data-testid="add-subjects-all" @change="toggleAll($event.target.checked)" />
              {{ $t('add_subjects.all', shown.length) }}
            </label>
            <ul class="people">
              <li v-for="person in shown" :key="person.id">
                <label class="row">
                  <input v-model="chosen" type="checkbox" :value="person.id" />
                  <strong>{{ person.identifier }}</strong> <span class="text-muted">{{ fullName(person) }}</span>
                </label>
              </li>
            </ul>
          </template>
        </template>
        <template v-else>
          <div class="form-row">
            <div class="form-group flex-1">
              <label for="series-first">{{ $t('add_subjects.first') }} *</label>
              <input id="series-first" v-model="first" type="text" class="form-control" autocomplete="off" />
            </div>
            <div class="form-group flex-1">
              <label for="series-count">{{ $t('add_subjects.count') }} *</label>
              <input id="series-count" v-model.number="count" type="number" min="1" class="form-control" />
            </div>
          </div>
          <p v-if="taken.length" class="note note-warning">{{ $t('add_subjects.taken', { names: taken.slice(0, 5).join(', ') }) }}</p>
          <p v-else-if="series.length" class="hint-text" data-testid="series-preview">
            {{ series.length === 1 ? $t('add_subjects.series_one', { first: series[0] })
              : $t('add_subjects.series', { first: series[0], last: series[series.length - 1] }) }}
          </p>
          <p v-else class="hint-text">{{ $t('add_subjects.needs_number') }}</p>
          <p v-if="count > MAX" class="note note-info" data-testid="series-limit">{{ $t('add_subjects.too_many', { max: MAX }) }}</p>
        </template>
      </div>
      <p v-if="mayImport" class="hint-text">
        {{ $t('add_subjects.from_list') }} <router-link :to="{ path: '/sessions/import', query: { kind: 'subjects', event: eventId } }"
                            data-testid="add-subjects-import">{{ $t('add_subjects.from_list_link') }}</router-link>
      </p>

      <fieldset class="group-choice">
        <legend>{{ $t('add_subjects.group') }}</legend>
        <label v-if="eventGroups.length" class="row"><input v-model="way" type="radio" value="fixed" /> {{ $t('add_subjects.fixed') }}
          <select v-model="group" class="form-control" :disabled="way !== 'fixed'" :aria-label="$t('views.events.target_group')"
                  data-testid="add-subjects-group">
            <option v-for="entry in eventGroups" :key="entry.id" :value="entry.id">{{ entry.name }}</option>
          </select>
        </label>
        <label v-if="eventGroups.length > 1" class="row">
          <input v-model="way" type="radio" value="random" data-testid="add-subjects-random" />
          {{ $t('add_subjects.random', { n: eventGroups.length }) }}
        </label>
        <label class="row"><input v-model="way" type="radio" value="none" /> {{ $t('add_subjects.later') }}</label>
      </fieldset>

      <p v-if="problem" class="note note-danger" role="alert">{{ problem }}</p>
      <div class="modal-actions">
        <button type="button" class="btn-secondary" :disabled="busy" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
        <button type="submit" class="btn-primary" :disabled="busy || !amount" data-testid="add-subjects-save">
          {{ busy ? $t('stimulus_bulk.saving', { n: Math.min(done + 1, amount), total: amount }) : $t('add_subjects.save', amount) }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseTabs from '@/components/ui/BaseTabs.vue'
import api, { apiErrorMessage } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useFreeIdentifier } from '@/composables/useFreeIdentifier'
import { useToast } from '@/composables/useToast'
import { allocateToGroups } from '@/utils/random'
import { identifierSeries, nextIdentifier } from '@/utils/participants/subjectSeries'
import { fullName } from '@/utils/participants/subjects'

const props = defineProps({
  eventId: { type: [String, Number], required: true },
  eventGroups: { type: Array, required: true },
  subjects: { type: Array, required: true },
  assignments: { type: Array, required: true }
})
const emit = defineEmits(['close', 'saved'])

const MAX = 200
const QUIET = { hideToast: true, silentErrors: true }
const { t } = useI18n()
const auth = useAuth()
const { showToast } = useToast()

const here = { event: props.eventId }
const limited = computed(() => auth.onlyOwnStudies('subjects'))
const mayCreate = computed(() => auth.can('subjects', 'edit') || auth.can('sessions', 'edit', here) ||
  (limited.value && auth.can('studies.subjects', 'edit', here)))
const mayImport = computed(() => auth.can('subjects', 'edit') && auth.can('import', 'edit'))
const inStudy = computed(() => new Set(props.assignments.map(entry => entry.subject)))
const free = computed(() => props.subjects.filter(person => !inStudy.value.has(person.id))
  .sort((a, b) => a.identifier.localeCompare(b.identifier, undefined, { numeric: true })))
const mode = ref(free.value.length || !mayCreate.value ? 'existing' : 'new')
const modes = computed(() => [{ key: 'existing', label: t('add_subjects.existing') }, { key: 'new', label: t('add_subjects.new') }])

const text = ref('')
const chosen = ref([])
const shown = computed(() => {
  const parts = text.value.toLowerCase().split(/\s+/).filter(Boolean)
  return free.value.filter(person => {
    const line = `${person.identifier} ${fullName(person)}`.toLowerCase()
    return parts.every(part => line.includes(part))
  })
})
const allShown = computed(() => shown.value.length > 0 && shown.value.every(person => chosen.value.includes(person.id)))
const toggleAll = (on) => {
  const ids = shown.value.map(person => person.id)
  chosen.value = on ? [...new Set([...chosen.value, ...ids])] : chosen.value.filter(id => !ids.includes(id))
}

const identifiers = new Map(props.subjects.map(person => [person.id, person.identifier]))
const first = ref(nextIdentifier([...identifiers.values()], props.assignments.map(entry => identifiers.get(entry.subject))))
const suggested = first.value
useFreeIdentifier()(suggested).then((free) => { if (first.value === suggested) first.value = free })
const count = ref(10)
const series = computed(() => identifierSeries(first.value, Math.min(MAX, count.value)))
const taken = computed(() =>
  series.value.filter((identifier) => props.subjects.some((person) => person.identifier.toLowerCase() === identifier.toLowerCase()))
)

const way = ref(props.eventGroups.length ? 'fixed' : 'none')
const group = ref(props.eventGroups[0]?.id ?? null)
const amount = computed(() => {
  if (mode.value === 'existing') return chosen.value.length
  return taken.value.length ? 0 : series.value.length
})
const busy = ref(false)
const done = ref(0)
const problem = ref('')

const save = async () => {
  if (busy.value || !amount.value) return
  busy.value = true
  problem.value = ''
  done.value = 0
  const wanted = mode.value === 'existing' ? chosen.value.map(id => ({ id })) : series.value.map(identifier => ({ identifier }))
  const places = way.value === 'random'
    ? allocateToGroups(wanted.map((_, i) => i), props.eventGroups.map(entry => entry.id))
    : wanted.map((_, i) => ({ subject: i, group: way.value === 'fixed' ? group.value : null }))
  try {
    for (const place of places) {
      const person = wanted[place.subject]
      const id = person.id ?? (await api.post('subjects/', { identifier: person.identifier }, QUIET)).data.id
      await api.post('event-management/subject-assignments/', { event: props.eventId, subject: id, group: place.group }, QUIET)
      done.value++
    }
    showToast(t('add_subjects.saved', done.value), 'success')
    emit('saved')
    emit('close')
  } catch (error) {
    const partly = done.value ? `${t('add_subjects.partly', done.value)} ` : ''
    problem.value = `${partly}${apiErrorMessage(error, t('errors.save_failed'))}`
    chosen.value = []
    if (mode.value === 'new' && done.value) {
      first.value = series.value[done.value]
      count.value -= done.value
    }
    emit('saved')
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.modes { margin-bottom: var(--space-4); }
.row { display: flex; align-items: center; gap: var(--space-2); margin: 0; font-weight: normal; cursor: pointer; }
.row.all { margin: var(--space-3) 0 var(--space-2); font-size: var(--fs-sm); color: var(--text-2); }
.people { list-style: none; margin: 0; padding: var(--space-2) var(--space-3); max-height: 260px; overflow-y: auto; border: 1px solid var(--border);
  border-radius: var(--radius); }
.people li { padding: 4px 0; }
.group-choice { border: none; margin: var(--space-5) 0 0; padding: 0; display: grid; gap: var(--space-2); }
.group-choice legend { margin-bottom: var(--space-2); font-weight: var(--fw-semibold); }
.group-choice select { width: auto; max-width: 240px; }
</style>
