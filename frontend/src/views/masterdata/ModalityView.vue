<template>
  <div class="category-manager">
    <CrudHeader
      :title="$t('nav.modalities')"
      @add="crud.openAddDialog(resetForm)"
    />
    <p class="page-lead">{{ $t('views.biosignal.modalities_hint') }}</p>

    <ListBar :list="list" />
    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <SortHeader class="col-25" :list="list" column="name" :title="$t('common.name')" />
            <SortHeader class="col-15" :list="list" column="identifier" :title="$t('views.biosignal.identifier')" />
            <SortHeader v-if="list.has('unit')" class="col-10" :list="list" column="unit" :title="$t('views.biosignal.unit')" />
            <SortHeader v-if="list.has('description')" class="col-30" :list="list" column="description" :title="$t('common.description')" />
            <SortHeader class="col-10" :list="list" column="recordings" :title="$t('views.biosignal.recordings')" />
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in list.rows.value" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td>
              <RowName :name="item.name" @open="crud.openEditDialog(item.id, () => populateForm(item))" />
              <small v-if="shownAs(item)" class="shown-as" :title="$t('views.models.shown_as_hint')">{{ $t('views.models.shown_as', { name: shownAs(item) }) }}</small>
            </td>
            <td><code>{{ item.identifier }}</code></td>
            <td v-if="list.has('unit')">{{ item.unit || '-' }}</td>
            <td v-if="list.has('description')">{{ standardDescription('modalities', item.identifier, item.description, $t) || '-' }}</td>
            <td>{{ item.stream_count || 0 }}</td>
            <td class="actions-cell">
              <TableActionButtons
                :item-label="item.name"
                @edit="crud.openEditDialog(item.id, () => populateForm(item))"
                @delete="confirmAndDelete(item.id)"
              />
            </td>
          </tr>
          <ListEnd :list="list" />
        </tbody>
      </table>
    </div>

    <BaseModal
      :isOpen="crud.isDialogOpen.value"
      :title="crud.dialogTitle.value"
      @close="crud.closeDialog"
    >
      <form @submit.prevent="saveRecord">
        <div class="form-row form-columns">
          <div class="form-group flex-1">
            <label for="modality-name">{{ $t('common.name') }} *</label>
            <input id="modality-name" v-model="formData.name" type="text" class="form-control"
                   :class="{ 'input-invalid': crud.fieldErrors.value.name }" />
            <BaseInputError :message="crud.fieldErrors.value.name" />
          </div>
          <div class="form-group flex-1">
            <label for="modality-identifier">{{ $t('views.biosignal.identifier') }} *</label>
            <input id="modality-identifier" v-model="formData.identifier" type="text" maxlength="30" class="form-control"
                   :placeholder="$t('views.biosignal.identifier_placeholder')"
                   :class="{ 'input-invalid': crud.fieldErrors.value.identifier }" />
            <BaseInputError :message="crud.fieldErrors.value.identifier" />
          </div>
          <div class="form-group flex-1">
            <label for="modality-unit">{{ $t('views.biosignal.unit') }}</label>
            <input id="modality-unit" v-model="formData.unit" type="text" maxlength="30" class="form-control"
                   :placeholder="$t('views.biosignal.unit_placeholder')" />
            <BaseInputError :message="crud.fieldErrors.value.unit" />
          </div>
        </div>
        <p v-if="crud.isEditing.value && editingStreams > 0" class="form-hint">{{ $t('views.biosignal.unit_change_hint') }}</p>

        <div class="form-group">
          <label for="modality-description">{{ $t('common.description') }}</label>
          <textarea id="modality-description" v-model="formData.description" rows="3" class="form-control"></textarea>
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
import { standardDescription } from '@/utils/standardTexts'
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { modalityName } from '@/utils/modalities'
import api, { reportApiError } from '@/services/api'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'

import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import ListBar from '@/components/table/ListBar.vue'
import ListEnd from '@/components/table/ListEnd.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import { useList } from '@/composables/useList'

const { t } = useI18n()
const items = ref([])
const crud = useCrud()
const { requireConfirmation } = useGlobalModal()
const emptyForm = () => ({ name: '', identifier: '', unit: '', description: '' })
const formData = ref(emptyForm())

const shownAs = (item) => { const shown = modalityName(item.name, t); return shown !== item.name ? shown : '' }

const list = useList(items, {
  columns: {
    name: item => [item.name, shownAs(item)].filter(Boolean),
    identifier: item => item.identifier,
    unit: item => item.unit,
    description: item => standardDescription('modalities', item.identifier, item.description, t),
    recordings: item => item.stream_count || 0
  }
})

const editingStreams = computed(() => items.value.find(i => i.id === crud.editingId.value)?.stream_count || 0)

const resetForm = () => { formData.value = emptyForm() }
const populateForm = (item) => {
  formData.value = { name: item.name, identifier: item.identifier, unit: item.unit || '', description: item.description || '' }
}

const loadData = async () => {
  try {
    items.value = (await api.get('modalities/')).data
  } catch (error) { reportApiError(error) }
}

const saveRecord = async () => {
  crud.clearErrors()
  if (!formData.value.name.trim()) crud.fieldErrors.value.name = t('errors.required_field')
  if (!formData.value.identifier.trim()) crud.fieldErrors.value.identifier = t('errors.required_field')
  if (Object.keys(crud.fieldErrors.value).length) return
  try {
    if (crud.isEditing.value) {
      await api.put(`modalities/${crud.editingId.value}/`, formData.value)
    } else {
      await api.post('modalities/', formData.value)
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
      await api.delete(`modalities/${id}/`)
      loadData()
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `modalities/${id}/delete-preview/` })
}

onMounted(loadData)
</script>

<style scoped>
.shown-as { display: block; color: var(--text-muted); font-size: var(--fs-sm); font-weight: normal; }
.form-hint { color: var(--text-muted); font-size: var(--fs-sm); margin: 0 0 var(--space-3); }
</style>
