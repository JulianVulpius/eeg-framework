<template>
  <button
    type="button" class="btn-icon" data-testid="quick-search-open"
    :title="$t('search.open')" :aria-label="$t('search.open')" @click="open"
  >
    <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">
      <circle cx="11" cy="11" r="7" /><path d="M20 20l-3.5-3.5" />
    </svg>
  </button>

  <BaseModal :isOpen="isOpen" :title="$t('search.title')" @close="close">
    <input
      id="quick-search-input" v-model="query" type="search" class="form-control" autocomplete="off"
      role="combobox" aria-autocomplete="list" aria-controls="quick-search-results"
      :aria-expanded="results.length ? 'true' : 'false'"
      :aria-activedescendant="results.length ? `quick-search-option-${active}` : undefined"
      :placeholder="$t('search.placeholder')" :aria-label="$t('search.placeholder')"
      @keydown.down.prevent="move(1)" @keydown.up.prevent="move(-1)" @keydown.enter.prevent="go(results[active])"
    />
    <ul v-if="results.length" id="quick-search-results" class="quick-results" role="listbox" :aria-label="$t('search.results')">
      <li
        v-for="(entry, index) in results" :id="`quick-search-option-${index}`" :key="`${entry.kind}-${entry.label}-${index}`"
        role="option" :aria-selected="index === active ? 'true' : 'false'"
        :class="['quick-result', { 'is-active': index === active }]"
        @click="go(entry)" @mousemove="active = index"
      >
        <span class="quick-kind" :class="`kind-${entry.kind}`">{{ kindLabels[entry.kind] }}</span>
        <span class="quick-label">{{ entry.label }}</span>
        <span v-if="entry.context" class="quick-context">{{ entry.context }}</span>
      </li>
    </ul>
    <p v-else-if="query.trim()" class="empty-state" role="status">{{ $t('search.no_results', { q: query.trim() }) }}</p>
    <p v-else class="hint">{{ $t('search.start_hint') }}</p>
    <p class="hint quick-keys"><IconText :text="$t('search.keys')" /></p>
  </BaseModal>
</template>

<script setup>
import IconText from '@/components/ui/IconText.vue'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import api from '@/services/api'
import BaseModal from '@/components/ui/BaseModal.vue'
import { extraPages } from '@/config/menuConfig.js'
import { useAuth } from '@/composables/useAuth'
import { useTour } from '@/composables/useTour'
import { pageEntries, recordEntries, searchEntries } from '@/utils/quickSearch'

const props = defineProps({
  menu: { type: Array, default: () => [] },
  quickActions: { type: Array, default: () => [] }
})

const RELOAD_AFTER_MS = 60000
const QUIET = { hideToast: true, silentErrors: true }

const { t } = useI18n()
const router = useRouter()
const auth = useAuth()
const tour = useTour()

const isOpen = ref(false)
const query = ref('')
const active = ref(0)
const records = ref([])
let loadedAt = 0

const kindLabels = computed(() => ({
  page: t('search.kind_page'), study: t('search.kind_study'), subject: t('search.kind_subject'), device: t('search.kind_device')
}))
const pages = computed(() => pageEntries({
  menu: props.menu, quickActions: props.quickActions, extraPages, t, canOpen: auth.offers
}))
const results = computed(() => searchEntries([...pages.value, ...records.value], query.value))
watch(results, () => { active.value = 0 })

const list = (data) => (Array.isArray(data) ? data : (data?.results || []))
const loadRecords = async () => {
  if (Date.now() - loadedAt < RELOAD_AFTER_MS) return
  loadedAt = Date.now()
  const [studies, subjects, devices] = await Promise.all([
    auth.canOpen('/events') ? api.get('events/', QUIET).then(r => list(r.data)).catch(() => []) : [],
    auth.canOpen('/masterdata/subjects') ? api.get('subjects/', QUIET).then(r => list(r.data)).catch(() => []) : [],
    auth.canOpen('/masterdata/device-models') ? api.get('device-models/', QUIET).then(r => list(r.data)).catch(() => []) : []
  ])
  records.value = recordEntries({
    studies, subjects, devices, studyContext: '', subjectContext: '', deviceContext: ''
  })
}

const open = () => {
  query.value = ''
  active.value = 0
  isOpen.value = true
  loadRecords()
}
const close = () => { isOpen.value = false }
const move = (step) => {
  if (!results.value.length) return
  active.value = (active.value + step + results.value.length) % results.value.length
  document.getElementById(`quick-search-option-${active.value}`)?.scrollIntoView({ block: 'nearest' })
}
const go = (entry) => {
  if (!entry) return
  close()
  router.push(entry.route)
}

const onGlobalKey = (event) => {
  if (!(event.ctrlKey || event.metaKey) || event.altKey || event.shiftKey || String(event.key).toLowerCase() !== 'k') return
  if (event.target?.closest?.('.ql-editor')) return
  if (isOpen.value) {
    event.preventDefault()
    close()
    return
  }
  if (tour.active.value || (globalThis.__eegModalStack || []).length) return
  event.preventDefault()
  open()
}
onMounted(() => window.addEventListener('keydown', onGlobalKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onGlobalKey))
</script>

<style scoped>
.quick-results { list-style: none; margin: var(--space-3) 0 0; padding: 0; max-height: 50vh; overflow-y: auto; }
.quick-result {
  display: flex; align-items: baseline; gap: var(--space-2); padding: 8px 10px; border-radius: var(--radius); cursor: pointer;
}
.quick-result.is-active { background: var(--accent-subtle); }
.quick-kind {
  flex: none; min-width: 64px; font-size: var(--fs-xs, 11px); text-transform: uppercase; letter-spacing: 0.04em; color: var(--text-muted);
}
.quick-label { font-weight: 600; color: var(--text); overflow-wrap: anywhere; }
.quick-context { margin-left: auto; font-size: var(--fs-sm); color: var(--text-muted); white-space: nowrap; }
.quick-keys { margin: var(--space-3) 0 0; }
</style>
