<template>
  <BaseModal :isOpen="true" :title="$t('flow.title', { name: group.name })" customClass="flow-modal" :confirm-discard="false" @close="$emit('close')">
    <div class="flow" data-testid="flow-builder">
      <p class="flow-hint">{{ $t('flow.hint') }}</p>
      <p v-if="error" class="note note-danger" role="alert" data-testid="flow-error">{{ error }}</p>
      <p v-if="loading" class="text-muted">{{ $t('common.loading') }}</p>

      <div v-else class="flow-columns">
        <div class="flow-structure">
          <p v-if="!pages.length" class="note note-info" data-testid="flow-empty">{{ $t('flow.empty') }}</p>

          <section v-for="(page, pi) in pages" :key="page.id" class="flow-page" :class="{ active: pi === index }" :data-page="page.name">
            <header class="flow-page-head">
              <span class="flow-no" aria-hidden="true">{{ pi + 1 }}</span>
              <button type="button" class="flow-page-name" :aria-pressed="pi === index" @click="index = pi">{{ page.name }}</button>
              <span v-if="canEdit" class="flow-tools">
                <button type="button" class="btn-icon" :disabled="busy || pi === 0" :title="$t('flow.up')" :aria-label="`${$t('flow.up')}: ${page.name}`" @click="movePage(pi, -1)"><AppIcon name="chevronUp" /></button>
                <button type="button" class="btn-icon" :disabled="busy || pi === pages.length - 1" :title="$t('flow.down')" :aria-label="`${$t('flow.down')}: ${page.name}`" @click="movePage(pi, 1)"><AppIcon name="chevronDown" /></button>
                <button type="button" class="btn-icon" :disabled="busy" :title="$t('flow.remove_page')" :aria-label="`${$t('flow.remove_page')}: ${page.name}`" data-testid="flow-remove-page" @click="removePage(pi)"><AppIcon name="x" /></button>
              </span>
            </header>
            <p v-if="page.scope !== 'ALL' || pageUses(page.id) > 1" class="flow-badges">
              <span v-if="page.scope === 'ADMIN'" class="badge secondary-badge">{{ $t('views.pages.scope_admin') }}</span>
              <span v-else-if="page.scope === 'SUBJECT'" class="badge secondary-badge">{{ $t('views.pages.scope_subject') }}</span>
              <span v-if="pageUses(page.id) > 1" class="badge badge-warning" :title="$t('flow.shared_hint')">{{ pageUses(page.id) === 2 ? $t('flow.shared_one') : $t('flow.shared', { n: pageUses(page.id) - 1 }) }}</span>
            </p>

            <ul class="flow-components">
              <li v-for="(comp, ci) in page.components" :key="comp.id" :data-component="comp.name">
                <span class="badge category-badge">{{ typeName(comp.type) }}</span>
                <span class="flow-comp-name">{{ comp.name }}</span>
                <span v-if="canEdit" class="flow-tools">
                  <button type="button" class="btn-icon" :title="$t('flow.edit_component')" :aria-label="`${$t('flow.edit_component')}: ${comp.name}`" data-testid="flow-edit-component" @click="editComponent(comp)"><AppIcon name="pencil" /></button>
                  <button type="button" class="btn-icon" :disabled="busy || ci === 0" :title="$t('flow.up')" :aria-label="`${$t('flow.up')}: ${comp.name}`" @click="moveComponent(page, ci, -1)"><AppIcon name="chevronUp" /></button>
                  <button type="button" class="btn-icon" :disabled="busy || ci === page.components.length - 1" :title="$t('flow.down')" :aria-label="`${$t('flow.down')}: ${comp.name}`" @click="moveComponent(page, ci, 1)"><AppIcon name="chevronDown" /></button>
                  <button type="button" class="btn-icon" :disabled="busy" :title="$t('flow.remove_component')" :aria-label="`${$t('flow.remove_component')}: ${comp.name}`" data-testid="flow-remove-component" @click="removeComponent(page, ci)"><AppIcon name="x" /></button>
                </span>
              </li>
              <li v-if="!page.components.length" class="flow-none">{{ $t('preview.no_components') }}</li>
            </ul>

            <div v-if="canEdit" class="flow-add">
              <select class="form-control" :aria-label="$t('flow.add_component')" :disabled="busy" data-testid="flow-add-component" @change="addComponent(page, $event)">
                <option value="">{{ $t('flow.add_component') }}</option>
                <option v-for="option in componentOptions(page)" :key="option.id" :value="option.id">{{ option.name }}</option>
              </select>
              <button type="button" class="btn-secondary btn-sm" :disabled="busy" data-testid="flow-new-component" @click="openNew(page)"><AppIcon name="plus" /> {{ $t('flow.new_component') }}</button>
            </div>
          </section>

          <div v-if="canEdit" class="flow-add flow-add-page">
            <select class="form-control" :aria-label="$t('flow.add_page')" :disabled="busy" data-testid="flow-add-page" @change="addPage">
              <option value="">{{ $t('flow.add_page') }}</option>
              <option v-for="option in pageOptions" :key="option.id" :value="option.id">{{ option.name }}</option>
            </select>
            <form class="flow-new-page" @submit.prevent="createPage">
              <input v-model="newPageName" type="text" class="form-control" maxlength="120" :placeholder="$t('flow.new_page_name')" :aria-label="$t('flow.new_page_name')" data-testid="flow-new-page-name" />
              <button type="submit" class="btn-secondary btn-sm" :disabled="busy || !newPageName.trim()" data-testid="flow-new-page"><AppIcon name="plus" /> {{ $t('flow.new_page') }}</button>
            </form>
          </div>
        </div>

        <div class="flow-preview" data-testid="flow-preview">
          <template v-if="current">
            <div class="flow-preview-head"><AppIcon name="eye" :size="14" /> {{ $t('flow.preview_of', { name: current.name }) }}</div>
            <PreviewPage :key="`${current.id}-${stamp}`" :page="current" />
          </template>
          <p v-else class="text-muted">{{ $t('flow.preview_empty') }}</p>
        </div>
      </div>

      <div class="modal-actions">
        <button type="button" class="btn-primary" data-testid="flow-done" @click="$emit('close')">{{ $t('flow.done') }}</button>
      </div>
    </div>

    <BaseModal v-if="newFor" :isOpen="true" :title="$t('flow.new_component_for', { name: newFor.name })" :confirm-discard="false" @close="newFor = null">
      <form data-testid="flow-new-form" @submit.prevent="createComponent">
        <fieldset class="flow-kind">
          <legend>{{ $t('flow.kind') }}</legend>
          <label class="radio-row"><input v-model="draft.kind" type="radio" value="TEXT_BLOCK" /> {{ $t('flow.kind_text') }}</label>
          <label class="radio-row"><input v-model="draft.kind" type="radio" value="METADATA_FORM" :disabled="!forms.length" /> {{ $t('flow.kind_form') }}</label>
        </fieldset>
        <div class="form-group">
          <label for="flow-new-name">{{ $t('common.name') }} *</label>
          <input id="flow-new-name" v-model="draft.name" type="text" class="form-control" maxlength="120" />
        </div>
        <div v-if="draft.kind === 'TEXT_BLOCK'" class="form-group">
          <label for="flow-new-text">{{ $t('flow.text') }} *</label>
          <textarea id="flow-new-text" v-model="draft.text" rows="5" class="form-control"></textarea>
          <small class="hint-text">{{ $t('flow.text_hint') }}</small>
        </div>
        <div v-else class="form-group">
          <label for="flow-new-form-pick">{{ $t('flow.form') }} *</label>
          <select id="flow-new-form-pick" v-model="draft.form" class="form-control">
            <option :value="null">{{ $t('actions.select') }}</option>
            <option v-for="form in forms" :key="form.id" :value="form.id">{{ form.name }}</option>
          </select>
        </div>
        <p class="hint-text">{{ $t('flow.other_kinds') }}</p>
        <p v-if="draftError" class="note note-danger" role="alert">{{ draftError }}</p>
        <div class="modal-actions">
          <button type="button" class="btn-secondary" @click="newFor = null">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary" :disabled="busy || !draftReady" data-testid="flow-new-save">{{ $t('flow.create') }}</button>
        </div>
      </form>
    </BaseModal>
  </BaseModal>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import api, { apiErrorMessage } from '@/services/api'
import { componentTypeName } from '@/utils/componentTypes'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import PreviewPage from '@/components/domain/runner/PreviewPage.vue'

const props = defineProps({
  group: { type: Object, required: true },
  canEdit: { type: Boolean, default: true }
})
defineEmits(['close'])

const { t } = useI18n()
const router = useRouter()

const pages = ref([])
const index = ref(0)
const stamp = ref(0)
const loading = ref(true)
const busy = ref(false)
const error = ref('')
const libraryPages = ref([])
const libraryComponents = ref([])
const groups = ref([])
const types = ref([])
const forms = ref([])
const newPageName = ref('')
const newFor = ref(null)
const draft = reactive({ kind: 'TEXT_BLOCK', name: '', text: '', form: null })
const draftError = ref('')

const current = computed(() => pages.value[index.value] || null)
const typeName = (identifier) => componentTypeName(types.value.find(type => type.identifier === identifier) || { name: identifier }, t)
const pageUses = (id) => groups.value.filter(item => (item.pages || []).includes(id)).length
const pageOptions = computed(() => libraryPages.value.filter(page => !pages.value.some(used => used.id === page.id)))
const componentOptions = (page) => libraryComponents.value.filter(comp => !page.components.some(used => used.id === comp.id))
const draftReady = computed(() => !!draft.name.trim() && (draft.kind === 'TEXT_BLOCK' ? !!draft.text.trim() : !!draft.form))

const loadStructure = async () => {
  const res = await api.get('preview/', { params: { page_group: props.group.id } })
  pages.value = res.data.pages || []
  if (index.value >= pages.value.length) index.value = Math.max(0, pages.value.length - 1)
  stamp.value += 1
}

const loadLibrary = async () => {
  const [resPages, resComponents, resGroups, resTypes, resForms] = await Promise.all([
    api.get('pages/'), api.get('components/'), api.get('page-groups/'), api.get('component-types/'), api.get('metadata/groups/')
  ])
  libraryPages.value = resPages.data
  libraryComponents.value = resComponents.data
  groups.value = resGroups.data
  types.value = resTypes.data
  forms.value = resForms.data
}

const change = async (work) => {
  if (busy.value) return false
  busy.value = true
  error.value = ''
  try {
    await work()
    await Promise.all([loadStructure(), loadLibrary()])
    return true
  } catch (problem) {
    error.value = apiErrorMessage(problem, t('errors.save_failed'))
    return false
  } finally {
    busy.value = false
  }
}

const savePages = (ids) => api.patch(`page-groups/${props.group.id}/`, { pages: ids })
const saveComponents = (page, ids) => api.patch(`pages/${page.id}/`, { components: ids })
const swapped = (list, at, step) => {
  const ids = list.map(item => item.id)
  const other = at + step
  ;[ids[at], ids[other]] = [ids[other], ids[at]]
  return ids
}

const movePage = async (at, step) => {
  if (await change(() => savePages(swapped(pages.value, at, step))) && index.value === at) index.value = at + step
}
const removePage = (at) => change(() => savePages(pages.value.filter((_, i) => i !== at).map(page => page.id)))
const addPage = (event) => {
  const id = Number(event.target.value)
  event.target.value = ''
  if (id) change(() => savePages([...pages.value.map(page => page.id), id])).then(ok => { if (ok) index.value = pages.value.length - 1 })
}
const createPage = async () => {
  const name = newPageName.value.trim()
  if (!name) return
  const ok = await change(async () => {
    const created = await api.post('pages/', { name, scope: 'ALL', category: null, description: '', components: [] })
    await savePages([...pages.value.map(page => page.id), created.data.id])
  })
  if (ok) {
    if (newPageName.value.trim() === name) newPageName.value = ''
    index.value = pages.value.length - 1
  }
}

const moveComponent = (page, at, step) => change(() => saveComponents(page, swapped(page.components, at, step)))
const removeComponent = (page, at) => change(() => saveComponents(page, page.components.filter((_, i) => i !== at).map(comp => comp.id)))
const addComponent = (page, event) => {
  const id = Number(event.target.value)
  event.target.value = ''
  if (id) change(() => saveComponents(page, [...page.components.map(comp => comp.id), id]))
}

const openNew = (page) => {
  Object.assign(draft, { kind: 'TEXT_BLOCK', name: '', text: '', form: null })
  draftError.value = ''
  newFor.value = page
}

const paragraphs = (text) => text.split(/\n\s*\n/).map(part => part.trim()).filter(Boolean)
  .map(part => `<p>${part.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/\n/g, '<br>')}</p>`).join('')

const createComponent = async () => {
  const page = newFor.value
  const type = types.value.find(item => item.identifier === draft.kind)
  if (!page || !type || !draftReady.value) return
  const parameter = draft.kind === 'TEXT_BLOCK'
    ? { text: paragraphs(draft.text) }
    : { metadata_group_id: draft.form, show_title: true, scale_matrix: false }
  draftError.value = ''
  const ok = await change(async () => {
    const created = await api.post('components/', {
      name: draft.name.trim(), component_type: type.id, category: null, description: '', parameter: JSON.stringify(parameter)
    })
    await saveComponents(page, [...page.components.map(comp => comp.id), created.data.id])
  })
  if (ok) newFor.value = null
  else {
    draftError.value = error.value
    error.value = ''
  }
}

const editComponent = (comp) => router.push({ path: '/events/components', query: { edit: comp.id, back: props.group.id } })

onMounted(async () => {
  try {
    await Promise.all([loadStructure(), loadLibrary()])
  } catch (problem) {
    error.value = apiErrorMessage(problem, t('preview.failed'))
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.flow-hint { margin: 0 0 var(--space-4); color: var(--text-2); font-size: var(--fs-sm); }
.flow-columns { display: grid; grid-template-columns: minmax(320px, 5fr) minmax(320px, 6fr); gap: var(--space-5); align-items: start; }
.flow-structure { display: flex; flex-direction: column; gap: var(--space-3); min-width: 0; }
.flow-page { border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface); padding: var(--space-3); }
.flow-page.active { border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent-subtle); }
.flow-page-head { display: flex; align-items: center; gap: var(--space-2); }
.flow-badges { display: flex; flex-wrap: wrap; gap: var(--space-2); margin: var(--space-2) 0 0 32px; }
.flow-no {
  display: inline-flex; align-items: center; justify-content: center; width: 24px; height: 24px; flex-shrink: 0;
  border-radius: 50%; background: var(--accent); color: var(--on-accent); font-size: var(--fs-sm); font-weight: var(--fw-bold);
}
.flow-page-name {
  flex: 1; min-width: 0; text-align: left; background: none; border: none; padding: 2px 0; cursor: pointer;
  font: inherit; font-weight: var(--fw-semibold); color: var(--text); overflow-wrap: break-word;
}
.flow-page-name:hover { color: var(--accent-text); }
.flow-tools { display: inline-flex; gap: 2px; margin-left: auto; flex-shrink: 0; }
.flow-components { list-style: none; margin: var(--space-3) 0; padding: 0; display: flex; flex-direction: column; gap: var(--space-1); }
.flow-components li {
  display: flex; align-items: center; gap: var(--space-2); padding: 4px var(--space-2);
  border-radius: var(--radius); background: var(--surface-2); font-size: var(--fs-sm);
}
.flow-comp-name { flex: 1; min-width: 0; overflow-wrap: anywhere; }
.flow-none { color: var(--text-muted); font-style: italic; }
.flow-add { display: flex; gap: var(--space-2); align-items: center; flex-wrap: wrap; }
.flow-add select { flex: 1; min-width: 160px; }
.flow-add-page { padding: var(--space-3); border: 1px dashed var(--border-strong); border-radius: var(--radius); }
.flow-new-page { display: flex; gap: var(--space-2); flex: 1 1 100%; }
.flow-new-page input { flex: 1; min-width: 0; }
.flow-preview { position: sticky; top: 0; min-width: 0; border: 1px solid var(--border); border-radius: var(--radius); padding: var(--space-4); background: var(--surface-2); }
.flow-preview-head { display: flex; align-items: center; gap: var(--space-2); margin-bottom: var(--space-3); color: var(--text-muted); font-size: var(--fs-sm); }
.flow-kind { border: none; padding: 0; margin: 0 0 var(--space-3); }
.flow-kind legend { font-weight: var(--fw-semibold); margin-bottom: var(--space-2); font-size: var(--fs-sm); color: var(--text-2); }
.radio-row { display: flex; gap: 8px; align-items: center; font-weight: normal; margin-bottom: var(--space-2); cursor: pointer; }
@media (max-width: 900px) {
  .flow-columns { grid-template-columns: 1fr; }
  .flow-preview { position: static; }
}
</style>
