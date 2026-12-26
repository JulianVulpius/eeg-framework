<template>
  <div class="flow" data-testid="flow-builder">
    <p v-if="error" class="note note-danger" role="alert" data-testid="flow-error">{{ error }}</p>
    <p v-if="loading" class="text-muted">{{ $t('common.loading') }}</p>

    <div v-else class="flow-columns">
      <div class="flow-structure">
        <p v-if="!pages.length" class="note note-info" data-testid="flow-empty">{{ $t(canEdit ? 'flow.empty' : 'preview.no_pages') }}</p>

        <section v-for="(page, pi) in pages" :key="page.id" class="flow-page" :class="{ active: groupId && pi === index }" :data-page="page.name">
          <header v-if="groupId" class="flow-page-head">
            <span class="flow-no" aria-hidden="true">{{ pi + 1 }}</span>
            <button type="button" class="flow-page-name" :aria-pressed="pi === index ? 'true' : 'false'" @click="index = pi">{{ page.name }}</button>
            <span v-if="canEdit" class="flow-tools">
              <button type="button" class="btn-icon" :disabled="pi === 0" :title="$t('flow.up')" :aria-label="`${$t('flow.up')}: ${page.name}`"
                      @click="movePage(page, -1)">
                <AppIcon name="chevronUp" />
              </button>
              <button type="button" class="btn-icon" :disabled="pi === pages.length - 1" :title="$t('flow.down')"
                      :aria-label="`${$t('flow.down')}: ${page.name}`" @click="movePage(page, 1)">
                <AppIcon name="chevronDown" />
              </button>
              <RowMenu :label="`${$t('list.more_actions')}: ${page.name}`" :actions="[
                { key: 'edit-page', icon: 'pencil', label: $t('records.page.edit'), run: () => editPage(page) },
                { key: 'remove-page', icon: 'x', label: $t('flow.remove_page'), run: () => removePage(page) }
              ]" />
            </span>
          </header>
          <p v-if="groupId && (page.scope !== 'ALL' || pageUses(page.id) > 1)" class="flow-badges">
            <span v-if="page.scope !== 'ALL'" class="badge badge-neutral">{{ $t(`views.pages.scope_${page.scope.toLowerCase()}`) }}</span>
            <span v-if="pageUses(page.id) > 1" class="badge badge-warning" :title="$t('flow.shared_hint')">
              {{ pageUses(page.id) === 2 ? $t('flow.shared_one') : $t('flow.shared', { n: pageUses(page.id) - 1 }) }}
            </span>
          </p>

          <ul class="flow-components">
            <li v-for="(comp, ci) in page.components" :key="comp.id" :data-component="comp.name">
              <AppIcon :name="kindIcon(comp.type)" :size="16" />
              <button v-if="canEdit" type="button" class="flow-comp-name" :title="$t('flow.edit_component')" data-testid="flow-edit-component"
                      @click="editComponent(comp)">
                {{ comp.name }}
              </button>
              <span v-else class="flow-comp-name">{{ comp.name }}</span>
              <button v-if="canEdit && opensQuestions(comp) && !comp.form.definitions?.length" type="button" class="btn-link flow-type"
                      data-testid="flow-add-questions" @click="openQuestions(comp)">
                {{ $t('flow.add_questions') }}
              </button>
              <span v-else class="flow-type">{{ typeName(comp.type) }}</span>
              <span v-if="canEdit" class="flow-tools">
                <button type="button" class="btn-icon" :disabled="ci === 0" :title="$t('flow.up')" :aria-label="`${$t('flow.up')}: ${comp.name}`"
                        @click="moveComponent(page, comp, -1)">
                  <AppIcon name="chevronUp" />
                </button>
                <button type="button" class="btn-icon" :disabled="ci === page.components.length - 1" :title="$t('flow.down')"
                        :aria-label="`${$t('flow.down')}: ${comp.name}`" @click="moveComponent(page, comp, 1)">
                  <AppIcon name="chevronDown" />
                </button>
                <RowMenu :label="`${$t('list.more_actions')}: ${comp.name}`" :actions="actionsOf(page, comp)" />
              </span>
            </li>
            <li v-if="!page.components.length" class="flow-none">{{ $t('preview.no_components') }}</li>
          </ul>

          <div v-if="canEdit" class="flow-add">
            <BaseSearchSelect :key="`${page.id}-${stamp}`" :options="componentOptions(page)" :placeholder="$t('flow.add_component')" required
                              data-testid="flow-add-component" @update:modelValue="addComponent(page, $event)" />
            <RowMenu :text="$t('flow.new_component')" :label="`${$t('flow.new_component')}: ${page.name}`" testid="flow-new-component"
                     :actions="kindActions(page)" />
          </div>
        </section>

        <div v-if="canEdit && groupId" class="flow-add flow-add-page">
          <form class="flow-new-page" @submit.prevent="createPage">
            <input v-model="newPageName" type="text" class="form-control" maxlength="120" :placeholder="$t('flow.new_page_name')"
                   :aria-label="$t('flow.new_page_name')" data-testid="flow-new-page-name" />
            <button type="submit" class="btn-secondary btn-sm" :disabled="!newPageName.trim()" data-testid="flow-new-page">
              <AppIcon name="plus" /> {{ $t('flow.new_page') }}
            </button>
          </form>
          <BaseSearchSelect v-if="pageOptions.length" :key="`page-${stamp}`" :options="pageOptions" :placeholder="$t('flow.add_page')" required
                            data-testid="flow-add-page" @update:modelValue="addPage" />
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

    <PageDialog v-if="pageTarget" :page="pageTarget" @close="pageTarget = null" @saved="pageSaved" />
    <ComponentDialog v-if="target" :component="target.component" :kind="target.kind" :types="types" :uses="target.uses" adding @close="target = null"
                     @saved="componentSaved" />
  </div>
</template>

<script setup>
import { computed, defineAsyncComponent, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import PageDialog from '@/components/domain/studies/PageDialog.vue'
import PreviewPage from '@/components/domain/runner/PreviewPage.vue'
import RowMenu from '@/components/table/RowMenu.vue'
import api, { apiErrorMessage } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useSaveQueue } from '@/composables/useSaveQueue'
import { COMPONENT_KINDS, kindIcon, mayBuild } from '@/utils/studies/componentKinds'
import { componentTypeName } from '@/utils/studies/componentTypes'
import { withSwapped } from '@/utils/values'

const ComponentDialog = defineAsyncComponent(() => import('@/components/domain/studies/ComponentDialog.vue'))

const props = defineProps({
  groupId: { type: Number, default: null },
  pageId: { type: Number, default: null },
  canEdit: { type: Boolean, default: true }
})
const emit = defineEmits(['working', 'failed'])

const QUIET = { hideToast: true }
const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const auth = useAuth()

const pages = ref([])
const index = ref(0)
const stamp = ref(0)
const loading = ref(true)
const error = ref('')
const libraryPages = ref([])
const libraryComponents = ref([])
const groups = ref([])
const types = ref([])
const newPageName = ref('')
const pageTarget = ref(null)
const target = ref(null)

const current = computed(() => pages.value[index.value] || null)
const typeOf = (identifier) => types.value.find(type => type.identifier === identifier) || { name: identifier, identifier }
const typeName = (identifier) => componentTypeName(typeOf(identifier), t)
const pageUses = (id) => groups.value.filter(item => (item.pages || []).includes(id)).length
const componentUses = (id) => libraryPages.value.filter(page => (page.components || []).includes(id)).length
const placesOf = (id) => groups.value.filter(item => (item.pages || []).includes(id)).map(item => item.name).join(', ')
const pageOptions = computed(() => {
  const free = libraryPages.value.filter(page => !pages.value.some(used => used.id === page.id))
  const names = free.map(page => page.name)
  const twice = new Set(names.filter((name, at) => names.indexOf(name) !== at))
  return free.map(({ id, name }) => ({ id, name: twice.has(name) && placesOf(id) ? `${name} (${placesOf(id)})` : name }))
})
const componentOptions = (page) => libraryComponents.value.filter(component => !page.components.some(used => used.id === component.id))
  .map(component => {
    const type = types.value.find(entry => entry.id === component.component_type)
    return { id: component.id, name: type ? `${component.name} (${componentTypeName(type, t)})` : component.name }
  })
const kindsToAdd = computed(() => COMPONENT_KINDS.filter(kind => types.value.some(type => type.identifier === kind.id) && mayBuild(kind.id, auth)))
const kindActions = (page) => kindsToAdd.value.map(kind => ({
  key: `kind-${kind.id}`, icon: kind.icon, label: typeName(kind.id), run: () => { target.value = { page, component: null, kind: kind.id, uses: 0 } }
}))
const opensQuestions = (component) => component.type === 'METADATA_FORM' && component.form && auth.canOpen('/metadata/groups')
const openQuestions = (component) => router.push({ path: `/metadata/groups/${component.form.group_id}`, query: { from: route.fullPath } })
const actionsOf = (page, component) => [
  { key: 'edit-component', icon: 'pencil', label: t('flow.edit_component'), run: () => editComponent(component) },
  ...(opensQuestions(component) ? [{ key: 'edit-questions', icon: 'form', label: t('flow.edit_questions'), run: () => openQuestions(component) }] : []),
  { key: 'remove-component', icon: 'x', label: t('flow.remove_component'), run: () => removeComponent(page, component) }
]

const loadStructure = async () => {
  const params = props.groupId ? { page_group: props.groupId } : { page: props.pageId }
  pages.value = (await api.get('preview/', { params })).data.pages || []
  if (index.value >= pages.value.length) index.value = Math.max(0, pages.value.length - 1)
  stamp.value += 1
}

const loadLibrary = async () => {
  const [resPages, resComponents, resGroups, resTypes] = await Promise.all([
    api.get('pages/'), api.get('components/'), api.get('page-groups/'), api.get('component-types/')
  ])
  libraryPages.value = resPages.data
  libraryComponents.value = resComponents.data
  groups.value = resGroups.data
  types.value = resTypes.data
}
const loadAll = () => Promise.all([loadStructure(), loadLibrary()])

const { enqueue, busy } = useSaveQueue(async (problem) => {
  error.value = apiErrorMessage(problem, t('errors.save_failed'))
  await loadAll().catch(() => {})
})
watch(busy, value => emit('working', value))
watch(error, value => emit('failed', !!value))
const change = (work) => enqueue(async () => {
  error.value = ''
  await loadStructure()
  await work()
  await loadAll()
})

const idsOf = (list) => list.map(item => item.id)
const savePages = (ids) => api.patch(`page-groups/${props.groupId}/`, { pages: ids }, QUIET)
const pageNow = (page) => pages.value.find(entry => entry.id === page.id) || page
const saveComponents = (page, next) => api.patch(`pages/${page.id}/`, { components: next(idsOf(pageNow(page).components)) }, QUIET)
const moved = (ids, id, step) => withSwapped(ids, ids.indexOf(id), step)

const movePage = async (page, step) => {
  if (await change(() => savePages(moved(idsOf(pages.value), page.id, step)))) show(page)
}
const removePage = (page) => change(() => savePages(idsOf(pages.value).filter(id => id !== page.id)))
const addPage = async (id) => {
  if (id && await change(() => savePages([...idsOf(pages.value), id]))) index.value = pages.value.length - 1
}
let unplaced = null
const createPage = async () => {
  const name = newPageName.value.trim()
  if (!name) return
  newPageName.value = ''
  const ok = await change(async () => {
    if (unplaced?.name !== name || pageUses(unplaced.id)) {
      unplaced = (await api.post('pages/', { name, scope: 'ALL', category: null, description: '', components: [] }, QUIET)).data
    }
    await savePages([...idsOf(pages.value), unplaced.id])
    unplaced = null
  })
  if (ok) index.value = pages.value.length - 1
  else newPageName.value ||= name
}
const editPage = (page) => { pageTarget.value = { ...page, ...libraryPages.value.find(entry => entry.id === page.id) } }
const pageSaved = () => {
  pageTarget.value = null
  change(async () => {})
}

const show = (page) => { index.value = Math.max(0, pages.value.findIndex(entry => entry.id === page.id)) }
const changeComponents = async (page, next) => {
  await change(() => saveComponents(page, next))
  show(page)
}
const moveComponent = (page, component, step) => changeComponents(page, ids => moved(ids, component.id, step))
const removeComponent = (page, component) => changeComponents(page, ids => ids.filter(id => id !== component.id))
const addComponent = (page, id) => { if (id) changeComponents(page, ids => [...ids, id]) }
const editComponent = (component) => {
  const stored = libraryComponents.value.find(entry => entry.id === component.id)
  if (stored) target.value = { page: null, component: stored, kind: '', uses: componentUses(component.id) }
}
const componentSaved = async (component) => {
  const page = target.value?.page
  target.value = null
  if (page) {
    await change(() => saveComponents(page, ids => [...ids, component.id]))
    show(page)
  } else {
    change(async () => {})
  }
}

onMounted(async () => {
  try {
    await loadAll()
  } catch (problem) {
    error.value = apiErrorMessage(problem, t('preview.failed'))
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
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
.flow-comp-name { min-width: 0; text-align: left; background: none; border: none; padding: 2px 0; cursor: pointer; font: inherit; color: var(--text);
  overflow-wrap: anywhere; }
button.flow-comp-name:hover { color: var(--accent-text); text-decoration: underline; }
.flow-type { color: var(--text-muted); font-size: var(--fs-xs); white-space: nowrap; }
.flow-none { color: var(--text-muted); font-style: italic; }
.flow-add { display: flex; gap: var(--space-2); align-items: center; flex-wrap: wrap; }
.flow-add .custom-select-wrapper { flex: 1; min-width: 180px; }
.flow-add-page { padding: var(--space-3); border: 1px dashed var(--border-strong); border-radius: var(--radius); }
.flow-new-page { display: flex; gap: var(--space-2); flex: 1 1 100%; }
.flow-new-page input { flex: 1; min-width: 0; }
.flow-preview { position: sticky; top: var(--space-3); max-height: calc(100vh - var(--topbar-height) - 2 * var(--space-5)); overflow: auto;
  min-width: 0; border: 1px solid var(--border); border-radius: var(--radius); padding: var(--space-4); background: var(--surface-2); }
.flow-preview-head { display: flex; align-items: center; gap: var(--space-2); margin-bottom: var(--space-3); color: var(--text-muted);
  font-size: var(--fs-sm); }
@media (max-width: 900px) {
  .flow-columns { grid-template-columns: 1fr; }
  .flow-preview { position: static; max-height: none; }
}
</style>
