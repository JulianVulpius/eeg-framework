<template>
  <div class="category-manager">
    <CrudHeader :title="$t('nav.subjects')" @add="crud.openAddDialog(resetForm)">
      <MetadataHeaderActions :meta="meta" />
    </CrudHeader>
    <p v-if="!showPersonal" class="page-lead"><AppIcon name="lock" /> {{ $t('subject_account.personal_hidden') }}</p>

    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <th class="col-20"><ColumnHeaderFilter :title="$t('master_data.identifier')" v-model="columnFilters.identifier" :placeholder="$t('common.search')" /></th>
            <template v-if="showPersonal">
              <th class="col-25"><ColumnHeaderFilter :title="$t('master_data.firstname')" v-model="columnFilters.firstname" :placeholder="$t('common.search')" /></th>
              <th class="col-25"><ColumnHeaderFilter :title="$t('master_data.lastname')" v-model="columnFilters.lastname" :placeholder="$t('common.search')" /></th>
              <th>{{ $t('master_data.birthday') }}</th>
            </template>
            <th>{{ $t('master_data.gender') }}</th>
            <th>{{ $t('subject_account.column') }}</th>
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="visibleItems.length === 0"><td :colspan="columnCount" class="empty-state">{{ $t('common.no_data') }}</td></tr>
          <tr v-for="item in visibleItems" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            
            <td>
              <div class="identifier-cell">
                <button 
                  @click="openInfoModal(item)" 
                  class="btn-icon info-btn" 
                  :title="$t('actions.manage_infos')"
                >
                  <AppIcon name="info" />
                </button>
                <strong>{{ item.identifier }}</strong>
              </div>
            </td>

            <template v-if="showPersonal">
              <td>{{ item.firstname }}</td>
              <td>{{ item.lastname }}</td>
              <td>{{ formatDate(item.birthday) }}</td>
            </template>
            <td>{{ getGenderLabel(item.gender) }}</td>
            <td>
              <span v-if="item.account" class="badge" :class="item.account.is_active ? 'badge-success' : 'badge-neutral'" :title="$t('subject_account.has_account')">
                <AppIcon name="key" /> {{ item.account.username }}
              </span>
              <span v-else class="text-muted">–</span>
            </td>
            <td class="actions-column">
              <div class="row-actions">
                <button
                  v-if="canManageAccounts" type="button" class="btn-icon"
                  :title="$t('subject_account.manage')" :aria-label="`${$t('subject_account.manage')}: ${item.identifier}`"
                  @click="openAccount(item)"
                ><AppIcon name="key" /></button>
                <TableActionButtons
                  :itemLabel="item.identifier"
                  :table-supports-metadata="meta.tableSupportsMetadata.value"
                  :has-metadata="!!meta.presence.value[item.id]"
                  :missing-forms="meta.missing.value[item.id] || []"
                  @edit="crud.openEditDialog(item.id, () => populateForm(item))"
                  @delete="confirmAndDelete(item.id)"
                  @view-metadata="meta.openView(item, item.identifier)"
                  @edit-metadata="meta.openEdit(item, item.identifier)"
                />
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <BaseModal :isOpen="crud.isDialogOpen.value" :title="crud.dialogTitle.value" @close="crud.closeDialog">
      <form @submit.prevent="saveRecord">
        <div class="form-group">
          <label>{{ $t('master_data.identifier') }} *</label>
          <input type="text" v-model="formData.identifier" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.identifier }" />
          <BaseInputError :message="crud.fieldErrors.value.identifier" />
        </div>
        
        <p v-if="showPersonal && !editPersonal" class="view-hint"><AppIcon name="lock" /> {{ $t('subject_account.personal_readonly') }}</p>
        <div v-if="showPersonal" class="form-group flex-gap-10">
          <div class="flex-1">
            <label>{{ $t('master_data.firstname') }}</label>
            <input type="text" v-model="formData.firstname" class="form-control" :disabled="!editPersonal" :class="{ 'input-invalid': crud.fieldErrors.value.firstname }" />
            <BaseInputError :message="crud.fieldErrors.value.firstname" />
          </div>
          <div class="flex-1">
            <label>{{ $t('master_data.lastname') }}</label>
            <input type="text" v-model="formData.lastname" class="form-control" :disabled="!editPersonal" :class="{ 'input-invalid': crud.fieldErrors.value.lastname }" />
            <BaseInputError :message="crud.fieldErrors.value.lastname" />
          </div>
        </div>

        <div v-if="showPersonal" class="form-group">
          <label>{{ $t('master_data.birthday') }}</label>
          <input type="date" v-model="formData.birthday" class="form-control" :disabled="!editPersonal" :class="{ 'input-invalid': crud.fieldErrors.value.birthday }" />
          <BaseInputError :message="crud.fieldErrors.value.birthday" />
        </div>

        <div class="form-group">
          <label>{{ $t('master_data.gender') }}</label>
          <select v-model="formData.gender" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.gender }">
            <option :value="null">{{ $t('master_data.none') }}</option>
            <option value="M">{{ $t('master_data.gender_male') }}</option>
            <option value="F">{{ $t('master_data.gender_female') }}</option>
            <option value="O">{{ $t('master_data.gender_other') }}</option>
          </select>
          <BaseInputError :message="crud.fieldErrors.value.gender" />
        </div>

        <div class="modal-actions">
          <button type="button" class="btn-secondary" @click="crud.closeDialog">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary">{{ $t('actions.save') }}</button>
        </div>
      </form>
    </BaseModal>

    <SubjectInfoModal 
      :isOpen="isInfoModalOpen" 
      :subject="selectedSubjectForInfo" 
      @close="isInfoModalOpen = false" 
    />
    <MetadataModals :meta="meta" />
    <SubjectAccountModal
      :isOpen="!!accountSubject"
      :subject="accountSubject"
      @close="accountSubject = null"
      @changed="onAccountChanged"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import api, { reportApiError } from '@/services/api'
import { useCrud } from '@/composables/useCrud'
import { useFormatters } from '@/composables/useFormatters'
import { useGlobalModal } from '@/composables/useGlobalModal'

import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import ColumnHeaderFilter from '@/components/table/ColumnHeaderFilter.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import SubjectInfoModal from '@/components/domain/subject/SubjectInfoModal.vue'
import SubjectAccountModal from '@/components/domain/subject/SubjectAccountModal.vue'
import MetadataHeaderActions from '@/components/domain/metadata/MetadataHeaderActions.vue'
import MetadataModals from '@/components/domain/metadata/MetadataModals.vue'
import { useAuth } from '@/composables/useAuth'
import { useManualMetadata } from '@/composables/useManualMetadata'

const { t } = useI18n()
const items = ref([])
const crud = useCrud()
const { requireConfirmation } = useGlobalModal()

const route = useRoute()
const columnFilters = ref({
  identifier: typeof route.query.search === 'string' ? route.query.search : '', firstname: '', lastname: ''
})

const isInfoModalOpen = ref(false)
const selectedSubjectForInfo = ref(null)

const auth = useAuth()
const showPersonal = computed(() => auth.can('personal_data', 'view'))
const editPersonal = computed(() => auth.can('personal_data', 'edit'))
const canManageAccounts = computed(() => auth.can('users', 'edit'))
const columnCount = computed(() => 4 + (crud.showIdColumn.value ? 1 : 0) + (showPersonal.value ? 3 : 0))

const accountSubject = ref(null)
const openAccount = (item) => { accountSubject.value = item }
const onAccountChanged = (subject) => {
  const index = items.value.findIndex(i => i.id === subject.id)
  if (index >= 0) items.value[index] = subject
  accountSubject.value = subject
}

const filteredItems = computed(() => {
  return items.value.filter(item => {
    if (columnFilters.value.identifier && !item.identifier.toLowerCase().includes(columnFilters.value.identifier.toLowerCase())) return false
    if (columnFilters.value.firstname && (!item.firstname || !item.firstname.toLowerCase().includes(columnFilters.value.firstname.toLowerCase()))) return false
    if (columnFilters.value.lastname && (!item.lastname || !item.lastname.toLowerCase().includes(columnFilters.value.lastname.toLowerCase()))) return false
    return true
  })
})

const meta = useManualMetadata('subjectprofile', items)
const visibleItems = computed(() => meta.applyFilter(filteredItems.value))

const formData = ref({ identifier: '', firstname: '', lastname: '', birthday: '', gender: null })

const resetForm = () => { formData.value = { identifier: '', firstname: '', lastname: '', birthday: '', gender: null } }
const populateForm = (item) => { formData.value = { identifier: item.identifier, firstname: item.firstname, lastname: item.lastname, birthday: item.birthday || '', gender: item.gender } }

const loadData = async () => {
  try {
    const response = await api.get('subjects/')
    items.value = response.data
  } catch (error) { reportApiError(error) }
}

const openInfoModal = (subject) => {
  selectedSubjectForInfo.value = subject
  isInfoModalOpen.value = true
}

const getGenderLabel = (genderCode) => {
  if (genderCode === 'M') return t('master_data.gender_male')
  if (genderCode === 'F') return t('master_data.gender_female')
  if (genderCode === 'O') return t('master_data.gender_other')
  return '-'
}

const { formatDay: formatDate } = useFormatters()

const saveRecord = async () => {
  crud.clearErrors()
  if (!formData.value.identifier || formData.value.identifier.trim() === '') {
    crud.fieldErrors.value.identifier = t('errors.required_field')
    return
  }

  const payload = { ...formData.value }
  if (payload.birthday === '') payload.birthday = null
  if (!editPersonal.value) {
    delete payload.firstname
    delete payload.lastname
    delete payload.birthday
  }

  try {
    if (crud.isEditing.value) {
      await api.put(`subjects/${crud.editingId.value}/`, payload)
    } else {
      await api.post('subjects/', payload)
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
      await api.delete(`subjects/${id}/`)
      loadData()
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `subjects/${id}/delete-preview/` })
}

onMounted(() => {
  loadData()
  meta.init()
})
</script>

<style scoped>
.row-actions { display: flex; align-items: center; gap: 2px; justify-content: flex-end; }
</style>

<style scoped>
.identifier-cell {
  display: flex;
  align-items: center;
  gap: 10px; 
}
.info-btn {
  font-size: var(--fs-lg);
  border: none;
  background: none;
  cursor: pointer;
  padding: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>