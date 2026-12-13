<template>
  <div class="page-group-manager">
    <CrudHeader :title="$t('nav.page_groups')" @add="crud.openAddDialog(resetForm)">
      <TemplatePicker place="appointments" @added="loadData" />
    </CrudHeader>

    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <th class="col-20">
              <ColumnHeaderFilter :title="$t('common.name')" v-model="columnFilters.name" :placeholder="$t('common.search')" />
            </th>
            <th class="col-20">
              <ColumnHeaderFilter :title="$t('master_data.category')" v-model="columnFilters.category" :placeholder="$t('common.search')" />
            </th>
            <th class="col-25">
              <ColumnHeaderFilter :title="$t('common.description')" v-model="columnFilters.description" :placeholder="$t('common.search')" />
            </th>
            <th v-if="showCreator" class="col-20">
              <ColumnHeaderFilter :title="$t('common.creator')" v-model="columnFilters.creator" :placeholder="$t('common.search')" />
            </th>
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="filteredItems.length === 0">
            <td :colspan="(crud.showIdColumn.value ? 6 : 5) - (showCreator ? 0 : 1)" class="empty-state">{{ $t('common.no_data') }}</td>
          </tr>
          <tr v-for="item in filteredItems" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><button type="button" class="name-link" data-testid="open-builder" :title="$t('flow.action')" @click="builderTarget = item"><strong>{{ item.name }}</strong></button></td>
            <td><span v-if="item.category" class="badge category-badge">{{ getCategoryName(item.category) }}</span><span v-else class="text-faint">-</span></td>
            <td>{{ item.description || '-' }}</td>
            <td v-if="showCreator">{{ item.creator || '-' }}</td>
            <td class="actions-cell">
              <TableActionButtons :item="item" show-copy show-preview show-build @build="builderTarget = item" @preview="previewTarget = { kind: 'page_group', id: item.id, name: item.name }" @edit="crud.openEditDialog(item.id, () => populateForm(item))" @copy="copyRecord(item)" @delete="confirmAndDelete(item.id)" />
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <BaseModal 
      :isOpen="crud.isDialogOpen.value" 
      :title="crud.dialogTitle.value"
      @close="crud.closeDialog"
      customClass="large-modal"
    >
      <form @submit.prevent="saveRecord">
        
        <div class="form-row form-columns">
          <div class="form-group flex-1">
            <label>{{ $t('common.name') }} *</label>
            <input type="text" v-model="formData.name" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.name }" />
            <BaseInputError :message="crud.fieldErrors.value.name" />
          </div>
          
          <div class="form-group flex-1">
            <label>{{ $t('master_data.category') }}</label>
            <BaseSearchSelect v-model="formData.category" category :options="categories" :placeholder="$t('views.events.select_category')" :nullLabel="$t('master_data.none')" :error="crud.fieldErrors.value.category" />
          </div>
        </div>

        <div class="form-group mb-1-5rem">
          <label>{{ $t('common.description') }}</label>
          <textarea v-model="formData.description" rows="2" class="form-control"></textarea>
        </div>

        <div class="form-group">
          <label style="font-weight: bold; font-size: var(--fs-lg); border-bottom: 1px solid var(--border); padding-bottom: 5px;">
            {{ $t('views.page_groups.assign_pages') }}
          </label>
          <BaseTransferList
            v-model="formData.pages"
            :options="availablePages"
            :leftTitle="$t('views.page_groups.available_pages')"
            :rightTitle="$t('views.page_groups.selected_pages')"
            :enableOrdering="true"
            :leftFilterFn="filterAvailableLogic"
            :rightFilterFn="filterSelectedLogic"
          >
            <template #list-item="{ item }">
              <span>{{ item.originalName || item.name }}</span>
              <span v-if="item.scope === 'ADMIN'" style="color: var(--danger-text); margin-left: 6px; font-size: 0.73em;">
                {{ getScopeLabel(item.scope) }} 
              </span>
              <span v-else-if="item.scope === 'SUBJECT'" style="color: var(--accent-text); margin-left: 6px;font-size: 0.73em;">
                {{ getScopeLabel(item.scope) }} 
              </span>
            </template>

            <template #left-filters>
              <BaseSearchSelect v-model="filterAvailable" :options="pageCategories" :placeholder="$t('views.metadata.search_category')" :nullLabel="$t('views.metadata.filter_category_all')" />
            </template>
            <template #right-filters>
              <BaseSearchSelect v-model="filterSelected" :options="pageCategories" :placeholder="$t('views.metadata.search_category')" :nullLabel="$t('views.metadata.filter_category_all')" />
            </template>
          </BaseTransferList>
        </div>

        <div class="modal-actions mt-2rem">
          <button type="button" class="btn-secondary" @click="crud.closeDialog">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary">{{ $t('actions.save') }}</button>
        </div>
      </form>
    </BaseModal>

    <RunnerPreview v-if="previewTarget" :target="previewTarget" @close="previewTarget = null" />
    <AppointmentBuilder v-if="builderTarget" :group="builderTarget" :can-edit="canEdit" @close="closeBuilder" />
  </div>
</template>

<script setup>
import { hasSeveralCreators } from '@/utils/creators'
import { ref, onMounted, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import { useCopy } from '@/composables/useCopy'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'

import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import BaseTransferList from '@/components/ui/BaseTransferList.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import TemplatePicker from '@/components/domain/TemplatePicker.vue'

import TableActionButtons from '@/components/table/TableActionButtons.vue'
import RunnerPreview from '@/components/domain/runner/RunnerPreview.vue'
import AppointmentBuilder from '@/components/domain/event/AppointmentBuilder.vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuth } from '@/composables/useAuth'
import ColumnHeaderFilter from '@/components/table/ColumnHeaderFilter.vue'

const { t } = useI18n()
const crud = useCrud()
const previewTarget = ref(null)
const builderTarget = ref(null)
const route = useRoute()
const router = useRouter()
const auth = useAuth()
const canEdit = computed(() => auth.can('studies', 'edit'))
const closeBuilder = () => {
  builderTarget.value = null
  if (route.query.build) router.replace({ path: route.path })
  else loadData()
}
const { requireConfirmation } = useGlobalModal()

const items = ref([])
const showCreator = computed(() => hasSeveralCreators(items.value))
const categories = ref([])
const availablePages = ref([])
const pageCategories = ref([])

const filterAvailable = ref(null)
const filterSelected = ref(null)

const scopeOptions = computed(() => [
  { id: 'ALL', name: t('views.pages.scope_all') },
  { id: 'SUBJECT', name: t('views.pages.scope_subject') },
  { id: 'ADMIN', name: t('views.pages.scope_admin') }
])

const columnFilters = ref({
  name: '',
  category: '',
  description: '',
  creator: '' 
})

const filterAvailableLogic = (opt) => {
  if (!filterAvailable.value) return true
  return opt.category === filterAvailable.value
}

const filterSelectedLogic = (opt) => {
  if (!filterSelected.value) return true
  return opt.category === filterSelected.value
}

const filteredItems = computed(() => {
  return items.value.filter(item => {
    if (columnFilters.value.name && !item.name.toLowerCase().includes(columnFilters.value.name.toLowerCase())) return false
    if (columnFilters.value.category) {
      const cName = getCategoryName(item.category).toLowerCase()
      if (!cName.includes(columnFilters.value.category.toLowerCase())) return false
    }
    if (columnFilters.value.description && (!item.description || !item.description.toLowerCase().includes(columnFilters.value.description.toLowerCase()))) return false
    if (columnFilters.value.creator) {
      const creatorName = item.creator ? item.creator.toLowerCase() : ''
      if (!creatorName.includes(columnFilters.value.creator.toLowerCase())) return false
    }
    return true
  })
})

const formData = ref({
  name: '',
  category: null,
  description: '',
  pages: []
})

const getCategoryName = (id) => {
  const cat = categories.value.find(c => c.id === id)
  return cat ? cat.name : '-'
}

const getScopeLabel = (val) => {
  const scopeObj = scopeOptions.value.find(s => s.id === val)
  return scopeObj ? scopeObj.name : val
}

const resetForm = () => {
  formData.value = { name: '', category: null, description: '', pages: [] }
  filterAvailable.value = null
  filterSelected.value = null 
}

const populateForm = (item) => {
  formData.value = {
    name: item.name,
    category: item.category,
    description: item.description || '',
    pages: item.pages || []
  }
  filterAvailable.value = null
  filterSelected.value = null
}

const loadData = async () => {
  try {
    const [pgRes, catRes, pageRes, pageCatRes] = await Promise.all([
      api.get('page-groups/'),
      api.get('category/page-group/'),
      api.get('pages/'),
      api.get('category/page/')
    ])
    items.value = pgRes.data
    categories.value = catRes.data
    pageCategories.value = pageCatRes.data

    availablePages.value = pageRes.data.map(page => {
      const isSpecialScope = page.scope && page.scope !== 'ALL';
      return {
        ...page,
        originalName: page.name,
        name: isSpecialScope ? `${page.name} (${getScopeLabel(page.scope)})` : page.name
      }
    })
  } catch (error) { reportApiError(error) }
}

const saveRecord = async () => {
  crud.clearErrors()
  let hasError = false

  if (!formData.value.name) { crud.fieldErrors.value.name = t('errors.required_field'); hasError = true }
  
  if (hasError) return

  let created = null
  try {
    if (crud.isEditing.value) {
      await api.put(`page-groups/${crud.editingId.value}/`, formData.value)
    } else {
      created = (await api.post('page-groups/', formData.value)).data
    }
    crud.closeDialog()
    await loadData()
    if (created) builderTarget.value = items.value.find(item => item.id === created.id) || created
  } catch (error) {
    crud.handleFormError(error, t)
  }
}

const confirmAndDelete = (id) => {
  requireConfirmation(async () => {
    try {
      await api.delete(`page-groups/${id}/`)
      loadData()
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `page-groups/${id}/delete-preview/` })
}

const { copyRecord } = useCopy('page-groups', loadData)

onMounted(async () => {
  await loadData()
  const wanted = Number(route.query.build)
  if (wanted) builderTarget.value = items.value.find(item => item.id === wanted) || null
})
</script>
<style scoped>
.name-link { background: none; border: none; padding: 0; font: inherit; color: var(--text); cursor: pointer; text-align: left; }
.name-link:hover { color: var(--accent-text); text-decoration: underline; }
</style>
