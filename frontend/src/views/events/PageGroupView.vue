<template>
  <div class="page-group-manager">
    <CrudHeader :title="$t('nav.page_groups')" @add="crud.openAddDialog(resetForm)">
      <TemplatePicker place="appointments" @added="loadData" />
    </CrudHeader>

    <ListBar :list="list" />
    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <SortHeader class="col-20" :list="list" column="name" :title="$t('common.name')" />
            <SortHeader v-if="list.has('category')" class="col-20" :list="list" column="category" :title="$t('master_data.category')" />
            <SortHeader v-if="list.has('description')" class="col-25" :list="list" column="description" :title="$t('common.description')" />
            <SortHeader v-if="showCreator" class="col-20" :list="list" column="creator" :title="$t('common.creator')" />
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in list.rows.value" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><RowName :name="item.name" level="view" :title="$t('flow.action')" @open="build(item.id)" /></td>
            <td v-if="list.has('category')"><span v-if="item.category" class="badge category-badge">{{ getCategoryName(item.category) }}</span><span v-else class="text-faint">-</span></td>
            <td v-if="list.has('description')">{{ item.description || '-' }}</td>
            <td v-if="showCreator">{{ item.creator || '-' }}</td>
            <td class="actions-cell">
              <TableActionButtons :item="item" show-copy show-preview show-build :show-edit="false" @build="build(item.id)" @preview="previewTarget = { kind: 'page_group', id: item.id, name: item.name }" @copy="copyRecord(item)" @delete="confirmAndDelete(item.id)" />
            </td>
          </tr>
          <ListEnd :list="list" />
        </tbody>
      </table>
    </div>

    <BaseModal :isOpen="crud.isDialogOpen.value" :title="crud.dialogTitle.value" @close="crud.closeDialog">
      <form data-testid="appointment-dialog" @submit.prevent="saveRecord">
        <div class="form-group">
          <label for="appointment-name">{{ $t('common.name') }} *</label>
          <input id="appointment-name" v-model="formData.name" type="text" maxlength="120" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.name }" />
          <BaseInputError :message="crud.fieldErrors.value.name" />
        </div>
        <div class="form-group">
          <label>{{ $t('master_data.category') }}</label>
          <BaseSearchSelect v-model="formData.category" category="page-group" :options="categories" :placeholder="$t('views.events.select_category')" :nullLabel="$t('master_data.none')" :error="crud.fieldErrors.value.category" />
        </div>
        <div class="modal-actions">
          <button type="button" class="btn-secondary" @click="crud.closeDialog">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary" data-testid="appointment-save">{{ $t('flow.create_and_build') }}</button>
        </div>
      </form>
    </BaseModal>

    <RunnerPreview v-if="previewTarget" :target="previewTarget" @close="previewTarget = null" />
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
import CrudHeader from '@/components/ui/CrudHeader.vue'
import TemplatePicker from '@/components/domain/TemplatePicker.vue'

import ListBar from '@/components/table/ListBar.vue'
import ListEnd from '@/components/table/ListEnd.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import { useList } from '@/composables/useList'
import RunnerPreview from '@/components/domain/runner/RunnerPreview.vue'
import { useRouter } from 'vue-router'

const { t } = useI18n()
const crud = useCrud()
const previewTarget = ref(null)
const router = useRouter()
const build = (id) => router.push(`/events/page-groups/${id}`)
const { requireConfirmation } = useGlobalModal()

const items = ref([])
const showCreator = computed(() => hasSeveralCreators(items.value))
const categories = ref([])
const list = useList(items, {
  columns: {
    name: item => item.name,
    category: item => item.category ? getCategoryName(item.category) : null,
    description: item => item.description,
    creator: item => item.creator
  },
  facets: { category: 'master_data.category' }
})

const EMPTY = { name: '', category: null, description: '', pages: [] }
const formData = ref({ ...EMPTY })

const getCategoryName = (id) => {
  const cat = categories.value.find(c => c.id === id)
  return cat ? cat.name : '-'
}

const resetForm = () => { formData.value = { ...EMPTY } }

const loadData = async () => {
  try {
    const [groups, cats] = await Promise.all([api.get('page-groups/'), api.get('category/page-group/')])
    items.value = groups.data
    categories.value = cats.data
  } catch (error) { reportApiError(error) }
}

const saveRecord = async () => {
  crud.clearErrors()
  if (!formData.value.name.trim()) {
    crud.fieldErrors.value.name = t('errors.required_field')
    return
  }
  try {
    const { data } = await api.post('page-groups/', formData.value)
    crud.closeDialog()
    build(data.id)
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

onMounted(loadData)
</script>
