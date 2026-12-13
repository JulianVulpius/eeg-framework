<template>
  <div class="category-manager">
    <CrudHeader 
      :title="$t('nav.metadata_definitions')" 
      @add="crud.openAddDialog(resetForm)" 
    />

    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <th class="col-20">
              <ColumnHeaderFilter :title="$t('common.name')" v-model="columnFilters.name" :placeholder="$t('common.search')" />
            </th>
            <th class="col-20">
              <ColumnHeaderFilter :title="$t('views.metadata.category')" v-model="columnFilters.category" :placeholder="$t('common.search')" />
            </th>
            <th class="col-15">
               <ColumnHeaderSelectFilter :title="$t('views.metadata.data_type')" v-model="columnFilters.data_type" :options="dataTypes" :placeholder="$t('master_data.none')" />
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
            <td :colspan="(crud.showIdColumn.value ? 7 : 6) - (showCreator ? 0 : 1)" class="empty-state">{{ $t('common.no_data') }}</td>
          </tr>
          <tr v-for="item in filteredItems" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><strong>{{ item.name }}</strong></td>
            <td><span v-if="item.category" class="badge category-badge">{{ getCategoryName(item.category) }}</span><span v-else class="text-faint">-</span></td>
            <td><span class="badge secondary-badge">{{ getDataTypeLabel(item.expected_data_type) }}</span></td>
            <td>{{ item.description || '-' }}</td>
            <td v-if="showCreator">{{ item.creator || '-' }}</td>
            <td class="actions-cell">
              <TableActionButtons @edit="crud.openEditDialog(item.id, () => populateForm(item))" @delete="confirmAndDelete(item.id)" />
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <BaseModal 
      :isOpen="crud.isDialogOpen.value" 
      :title="crud.dialogTitle.value"
      @close="crud.closeDialog"
    >
      <form @submit.prevent="saveRecord">
        <div class="form-group">
          <label>{{ $t('common.name') }} *</label>
          <input type="text" v-model="formData.name" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.name }" :placeholder="$t('modal.name_placeholder')" />
          <BaseInputError :message="crud.fieldErrors.value.name" />
        </div>

        <BaseSearchSelect 
          v-model="formData.category" category
          :options="categories"
          :label="$t('views.metadata.category')"
          :nullLabel="$t('master_data.none')"
          :error="crud.fieldErrors.value.category"
          :placeholder="$t('views.metadata.select_category')"
        />

        <div class="form-group">
          <label>{{ $t('views.metadata.expected_data_type') }} *</label>
          <select v-model="formData.expected_data_type" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.expected_data_type }">
            <option v-for="type in dataTypes" :key="type.value" :value="type.value">{{ type.label }}</option>
          </select>
          <BaseInputError :message="crud.fieldErrors.value.expected_data_type" />
        </div>

        <div v-if="isNumericType" class="form-row form-columns">
          <div class="form-group flex-1">
            <label>{{ $t('views.metadata.min_value') }}</label>
            <input type="number" step="any" v-model="formData.min_value" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.min_value }" />
            <BaseInputError :message="crud.fieldErrors.value.min_value" />
          </div>
          <div class="form-group flex-1">
            <label>{{ $t('views.metadata.max_value') }}</label>
            <input type="number" step="any" v-model="formData.max_value" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.max_value }" />
            <BaseInputError :message="crud.fieldErrors.value.max_value" />
          </div>
        </div>
        <div v-else-if="formData.expected_data_type === 'STRING'" class="form-group">
          <label>{{ $t('views.metadata.max_length') }}</label>
          <input type="number" step="1" min="1" v-model="formData.max_length" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.max_length }" />
          <BaseInputError :message="crud.fieldErrors.value.max_length" />
        </div>
        <p v-if="isNumericType || formData.expected_data_type === 'STRING'" class="hint-text">{{ $t('views.metadata.limits_hint') }}</p>

        <template v-if="formData.expected_data_type === 'SCALE'">
          <div class="form-row form-columns">
            <div class="form-group flex-1">
              <label>{{ $t('views.metadata.scale_from') }}</label>
              <input type="number" step="1" v-model="formData.min_value" class="form-control" placeholder="1" :class="{ 'input-invalid': crud.fieldErrors.value.min_value }" />
              <BaseInputError :message="crud.fieldErrors.value.min_value" />
            </div>
            <div class="form-group flex-1">
              <label>{{ $t('views.metadata.scale_to') }}</label>
              <input type="number" step="1" v-model="formData.max_value" class="form-control" placeholder="5" :class="{ 'input-invalid': crud.fieldErrors.value.max_value }" />
              <BaseInputError :message="crud.fieldErrors.value.max_value" />
            </div>
          </div>
          <p class="hint-text">{{ $t('views.metadata.scale_slider_hint') }}</p>
          <div class="form-row form-columns">
            <div class="form-group flex-1">
              <label>{{ $t('views.metadata.scale_min_label') }}</label>
              <input type="text" v-model="formData.scale_min_label" class="form-control" :placeholder="$t('views.metadata.scale_min_placeholder')" />
            </div>
            <div class="form-group flex-1">
              <label>{{ $t('views.metadata.scale_max_label') }}</label>
              <input type="text" v-model="formData.scale_max_label" class="form-control" :placeholder="$t('views.metadata.scale_max_placeholder')" />
            </div>
          </div>
          <div class="preview-box">
            <small class="hint-text">{{ $t('views.metadata.preview') }}</small>
            <MetadataValueInput :def="previewDef" v-model="previewValue" />
          </div>
        </template>

        <template v-if="['CHOICE', 'MULTI_CHOICE', 'RANKING'].includes(formData.expected_data_type)">
          <div class="form-group">
            <label>{{ $t('views.metadata.choices') }} *</label>
            <textarea v-model="formData.choicesText" rows="4" class="form-control" :placeholder="$t('views.metadata.choices_placeholder')" :class="{ 'input-invalid': crud.fieldErrors.value.choices }"></textarea>
            <BaseInputError :message="crud.fieldErrors.value.choices" />
            <p class="hint-text">{{ choicesHint }}</p>
          </div>
          <div v-if="formData.expected_data_type === 'MULTI_CHOICE'" class="form-row form-columns">
            <div class="form-group flex-1">
              <label for="def-multi-min">{{ $t('views.metadata.multi_min') }}</label>
              <input id="def-multi-min" type="number" step="1" min="0" v-model="formData.min_value" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.min_value }" />
              <BaseInputError :message="crud.fieldErrors.value.min_value" />
            </div>
            <div class="form-group flex-1">
              <label for="def-multi-max">{{ $t('views.metadata.multi_max') }}</label>
              <input id="def-multi-max" type="number" step="1" min="1" v-model="formData.max_value" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.max_value }" />
              <BaseInputError :message="crud.fieldErrors.value.max_value" />
            </div>
          </div>
          <fieldset v-if="formData.expected_data_type === 'MULTI_CHOICE' && choiceList.length >= 2" class="form-group exclusive-box" data-testid="exclusive-choices">
            <legend>{{ $t('views.metadata.exclusive') }}</legend>
            <label v-for="choice in choiceList" :key="choice" class="choice-option">
              <input type="checkbox" :value="choice" v-model="formData.exclusive" /> {{ choice }}
            </label>
            <BaseInputError :message="crud.fieldErrors.value.exclusive_choices" />
            <p class="hint-text">{{ $t('views.metadata.exclusive_hint') }}</p>
          </fieldset>
          <div v-if="choiceList.length >= 2" class="preview-box">
            <small class="hint-text">{{ $t('views.metadata.preview') }}</small>
            <MetadataValueInput :key="formData.expected_data_type + choiceList.join('|')" :def="previewDef" v-model="previewValue" />
          </div>
        </template>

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
import { hasSeveralCreators } from '@/utils/creators'
import { ref, onMounted, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'

import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import MetadataValueInput from '@/components/ui/MetadataValueInput.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'

import ColumnHeaderFilter from '@/components/table/ColumnHeaderFilter.vue'
import ColumnHeaderSelectFilter from '@/components/table/ColumnHeaderSelectFilter.vue' 
import TableActionButtons from '@/components/table/TableActionButtons.vue'

const { t } = useI18n()
const items = ref([])
const showCreator = computed(() => hasSeveralCreators(items.value))
const categories = ref([])
const crud = useCrud()
const { requireConfirmation } = useGlobalModal()

const columnFilters = ref({
  name: '',
  category: '',
  description: '',
  data_type: '', 
  creator: '' 
})

const dataTypes = computed(() => [
  { value: 'STRING', label: t('views.metadata.type_string') },
  { value: 'INTEGER', label: t('views.metadata.type_integer') },
  { value: 'FLOAT', label: t('views.metadata.type_float') },
  { value: 'BOOLEAN', label: t('views.metadata.type_boolean') },
  { value: 'SCALE', label: t('views.metadata.type_scale') },
  { value: 'CHOICE', label: t('views.metadata.type_choice') },
  { value: 'MULTI_CHOICE', label: t('views.metadata.type_multi_choice') },
  { value: 'RANKING', label: t('views.metadata.type_ranking') },
  { value: 'DATE', label: t('views.metadata.type_date') },
  { value: 'DATETIME', label: t('views.metadata.type_datetime') },
  { value: 'JSON', label: t('views.metadata.type_json') }
])

const choicesHint = computed(() => ({
  RANKING: t('views.metadata.ranking_hint'),
  MULTI_CHOICE: t('views.metadata.multi_choice_hint')
}[formData.value.expected_data_type] || t('views.metadata.choices_hint')))

const filteredItems = computed(() => {
  return items.value.filter(item => {
    if (columnFilters.value.name && !item.name.toLowerCase().includes(columnFilters.value.name.toLowerCase())) return false
    if (columnFilters.value.category) {
      const cName = getCategoryName(item.category).toLowerCase()
      if (!cName.includes(columnFilters.value.category.toLowerCase())) return false
    }
    if (columnFilters.value.description && (!item.description || !item.description.toLowerCase().includes(columnFilters.value.description.toLowerCase()))) return false
    if (columnFilters.value.data_type && item.expected_data_type !== columnFilters.value.data_type) return false
    if (columnFilters.value.creator) {
      const creatorName = item.creator ? item.creator.toLowerCase() : ''
      if (!creatorName.includes(columnFilters.value.creator.toLowerCase())) return false
    }
    return true
  })
})

const emptyForm = () => ({ name: '', category: null, expected_data_type: 'STRING', description: '', min_value: '', max_value: '', max_length: '', choicesText: '', exclusive: [], scale_min_label: '', scale_max_label: '' })
const formData = ref(emptyForm())

const resetForm = () => { formData.value = emptyForm() }
const populateForm = (item) => {
  formData.value = {
    name: item.name, category: item.category, expected_data_type: item.expected_data_type, description: item.description,
    min_value: item.min_value ?? '', max_value: item.max_value ?? '', max_length: item.max_length ?? '',
    choicesText: (item.choices || []).join('\n'), exclusive: [...(item.exclusive_choices || [])],
    scale_min_label: item.scale_min_label || '', scale_max_label: item.scale_max_label || ''
  }
}
const isNumericType = computed(() => ['INTEGER', 'FLOAT'].includes(formData.value.expected_data_type))
const payload = () => {
  const toNumber = (v) => (v === '' || v === null || v === undefined ? null : Number(v))
  const rest = { ...formData.value }
  delete rest.choicesText
  delete rest.exclusive
  return {
    ...rest,
    min_value: toNumber(rest.min_value), max_value: toNumber(rest.max_value), max_length: toNumber(rest.max_length),
    choices: choiceList.value,
    exclusive_choices: (formData.value.exclusive || []).filter(choice => choiceList.value.includes(choice))
  }
}

const choiceList = computed(() => (formData.value.choicesText || '').split('\n').map(c => c.trim()).filter(Boolean))
const previewValue = ref('')
const previewDef = computed(() => ({
  id: 'preview',
  expected_data_type: formData.value.expected_data_type,
  min_value: formData.value.min_value === '' ? null : Number(formData.value.min_value),
  max_value: formData.value.max_value === '' ? null : Number(formData.value.max_value),
  choices: choiceList.value,
  exclusive_choices: (formData.value.exclusive || []).filter(choice => choiceList.value.includes(choice)),
  scale_min_label: formData.value.scale_min_label,
  scale_max_label: formData.value.scale_max_label
}))

const getCategoryName = (id) => {
  const cat = categories.value.find(c => c.id === id)
  return cat ? cat.name : t('common.unknown')
}

const getDataTypeLabel = (val) => {
  const typeObj = dataTypes.value.find(t => t.value === val)
  return typeObj ? typeObj.label : val
}

const loadData = async () => {
  try {
    const [resDefs, resCats] = await Promise.all([
      api.get('metadata/definitions/'), 
      api.get('category/metadata/')
    ])
    items.value = resDefs.data
    categories.value = resCats.data
  } catch (error) { reportApiError(error) }
}

const saveRecord = async () => {
  crud.clearErrors()

  let hasErrors = false
  if (!formData.value.name || formData.value.name.trim() === '') {
    crud.fieldErrors.value.name = t('errors.required_field'); hasErrors = true
  }
  
  if (!formData.value.expected_data_type) {
    crud.fieldErrors.value.expected_data_type = t('errors.required_field'); hasErrors = true
  }

  if (hasErrors) return

  try {
    if (crud.isEditing.value) {
      await api.put(`metadata/definitions/${crud.editingId.value}/`, payload())
    } else {
      await api.post('metadata/definitions/', payload())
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
      await api.delete(`metadata/definitions/${id}/`)
      loadData()
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `metadata/definitions/${id}/delete-preview/` })
}

onMounted(loadData)
</script>

<style scoped>
.preview-box { margin: 0 0 var(--space-4); padding: var(--space-3); border: 1px dashed var(--border); border-radius: var(--radius); }
.exclusive-box { border: none; padding: 0; margin: 0 0 var(--space-4); display: flex; flex-wrap: wrap; gap: var(--space-2) var(--space-4); }
.exclusive-box legend { font-weight: 600; font-size: var(--fs-sm); margin-bottom: var(--space-2); padding: 0; }
.exclusive-box .choice-option { display: inline-flex; align-items: center; gap: var(--space-2); }
.exclusive-box .hint-text { flex-basis: 100%; margin: 0; }
</style>
