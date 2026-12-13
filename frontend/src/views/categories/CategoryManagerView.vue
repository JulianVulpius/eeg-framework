<template>
  <div class="category-manager">
    <CrudHeader :title="$t('nav.categories')" @add="crud.openAddDialog(resetForm)">
      <label class="kind-picker">
        <span>{{ $t('categories_info.kind') }}</span>
        <select class="form-control" data-testid="category-kind" :value="`/categories/${categoryType}`" @change="router.push($event.target.value)">
          <option v-for="page in kinds" :key="page.route" :value="page.route">{{ $t(page.labelKey) }}</option>
        </select>
      </label>
    </CrudHeader>

    <p class="page-lead" data-testid="category-hint">
      <IconText :text="$t(infoKey)" />
      <template v-if="use?.route">
        {{ ' ' }}<router-link :to="use.route" data-testid="category-hint-link"><AppIcon name="arrowRight" /> {{ $t(use.labelKey) }}</router-link>
      </template>
      <template v-if="note"><br><IconText :text="note" /></template>
    </p>

    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <th class="col-40">
              <ColumnHeaderFilter :title="$t('common.name')" v-model="columnFilters.name" :placeholder="$t('common.search')" />
            </th>
            <th class="col-40">
              <ColumnHeaderFilter :title="$t('common.description')" v-model="columnFilters.description" :placeholder="$t('common.search')" />
            </th>
            <th class="col-10" :title="$t('categories_info.used_hint')">{{ $t('categories_info.used') }}</th>
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="filteredItems.length === 0">
            <td :colspan="crud.showIdColumn.value ? 5 : 4" class="empty-state">{{ $t('common.no_data') }}</td>
          </tr>
          <tr v-for="item in filteredItems" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><strong>{{ item.name }}</strong></td>
            <td>{{ item.description }}</td>
            <td data-testid="category-used">{{ item.used ?? '–' }}</td>
            <td class="actions-cell">
              <TableActionButtons 
                @edit="crud.openEditDialog(item.id, () => populateForm(item))" 
                @delete="confirmAndDelete(item.id)" 
              />
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <BaseModal :isOpen="crud.isDialogOpen.value" :title="crud.dialogTitle.value" @close="crud.closeDialog">
      <form @submit.prevent="saveRecord">
        <div class="form-group">
          <label>{{ $t('common.name') }} *</label>
          <input type="text" v-model="formData.name" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.name }" :placeholder="$t('modal.name_placeholder')" />
          <BaseInputError :message="crud.fieldErrors.value.name" />
        </div>
        <div class="form-group">
          <label>{{ $t('common.description') }}</label>
          <textarea v-model="formData.description" rows="4" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.description }" :placeholder="$t('modal.desc_placeholder')"></textarea>
          <BaseInputError :message="crud.fieldErrors.value.description" />
        </div>
        <div class="modal-actions">
          <button type="button" class="btn-secondary" @click="crud.closeDialog">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary">{{ $t('actions.save') }}</button>
        </div>
      </form>
    </BaseModal>

    </div>
</template>

<script setup>
import IconText from '@/components/ui/IconText.vue'
import { ref, watch, onMounted, computed } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import api, { reportApiError } from '@/services/api'
import { categoryPages } from '@/config/menuConfig.js'
import { useAuth } from '@/composables/useAuth'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'

import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import ColumnHeaderFilter from '@/components/table/ColumnHeaderFilter.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import { categoryInfoKey, categoryUse } from '@/utils/categoryInfo'

const { t, te } = useI18n()
const props = defineProps({ categoryType: { type: String, required: true } })

const items = ref([])
const crud = useCrud()
const { requireConfirmation } = useGlobalModal()

const columnFilters = ref({ name: '', description: '' })

const filteredItems = computed(() => {
  return items.value.filter(item => {
    if (columnFilters.value.name && !item.name.toLowerCase().includes(columnFilters.value.name.toLowerCase())) return false
    if (columnFilters.value.description && (!item.description || !item.description.toLowerCase().includes(columnFilters.value.description.toLowerCase()))) return false
    return true
  })
})

const router = useRouter()
const auth = useAuth()
const kinds = computed(() => categoryPages.filter(page => auth.offers(page.route) || page.route === `/categories/${props.categoryType}`))
const infoKey = computed(() => categoryInfoKey(props.categoryType))
const use = computed(() => categoryUse(props.categoryType))
const note = computed(() => (te(`${infoKey.value}_note`) ? t(`${infoKey.value}_note`) : ''))
const formData = ref({ name: '', description: '' })

const resetForm = () => { formData.value = { name: '', description: '' } }
const populateForm = (item) => { formData.value = { name: item.name, description: item.description } }

const loadData = async () => {
  try {
    const response = await api.get(`category/${props.categoryType}/`, { params: { used: 1 } })
    items.value = response.data
  } catch (error) { reportApiError(error) }
}

const saveRecord = async () => {
  crud.clearErrors()
  if (!formData.value.name || formData.value.name.trim() === '') {
    crud.fieldErrors.value.name = t('errors.required_field')
    return
  }

  try {
    if (crud.isEditing.value) {
      await api.put(`category/${props.categoryType}/${crud.editingId.value}/`, formData.value)
    } else {
      await api.post(`category/${props.categoryType}/`, formData.value)
    }
    crud.closeDialog()
    loadData()
  } catch (error) { 
    crud.handleFormError(error, t)
  }
}

const confirmAndDelete = (id) => {
  requireConfirmation(async () => {
    try {
      await api.delete(`category/${props.categoryType}/${id}/`)
      loadData()
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `category/${props.categoryType}/${id}/delete-preview/` })
}

onMounted(loadData)
watch(() => props.categoryType, loadData)
</script>

<style scoped>
.kind-picker { display: flex; align-items: center; gap: var(--space-2); font-weight: var(--fw-medium); white-space: nowrap; }
.kind-picker select { min-width: 14rem; }
</style>
