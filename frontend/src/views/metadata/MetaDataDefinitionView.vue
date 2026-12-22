<template>
  <div class="category-manager">
    <CrudHeader 
      :title="$t('nav.metadata_definitions')" 
      @add="target = { question: null }" 
    />

    <ListBar :list="list" />
    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <SortHeader class="col-20" :list="list" column="name" :title="$t('common.name')" />
            <SortHeader v-if="list.has('category')" class="col-20" :list="list" column="category" :title="$t('views.metadata.category')" />
            <SortHeader class="col-15" :list="list" column="data_type" :title="$t('views.metadata.data_type')" />
            <SortHeader v-if="list.has('description')" class="col-25" :list="list" column="description" :title="$t('common.description')" />
            <SortHeader v-if="list.has('forms')" class="col-20" :list="list" column="forms" :title="$t('nav.metadata_groups')" />
            <SortHeader v-if="showCreator" class="col-20" :list="list" column="creator" :title="$t('common.creator')" />
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in list.rows.value" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><RowName :name="item.name" @open="target = { question: item }" /></td>
            <td v-if="list.has('category')"><span v-if="item.category" class="badge category-badge">{{ getCategoryName(item.category) }}</span><span v-else class="text-faint">-</span></td>
            <td><span class="badge secondary-badge">{{ getDataTypeLabel(item.expected_data_type) }}</span></td>
            <td v-if="list.has('description')">{{ item.description || '-' }}</td>
            <td v-if="list.has('forms')">{{ formsWith(item.id).join(', ') || '-' }}</td>
            <td v-if="showCreator">{{ item.creator || '-' }}</td>
            <td class="actions-cell">
              <TableActionButtons @edit="target = { question: item }" @delete="confirmAndDelete(item.id)" />
            </td>
          </tr>
          <ListEnd :list="list" />
        </tbody>
      </table>
    </div>

    <QuestionDialog v-if="target" :question="target.question" :uses="target.question ? usesOf(target.question.id) : 0" @close="target = null" @saved="saved" />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import QuestionDialog from '@/components/domain/metadata/QuestionDialog.vue'
import ListBar from '@/components/table/ListBar.vue'
import ListEnd from '@/components/table/ListEnd.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import api, { reportApiError } from '@/services/api'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useList } from '@/composables/useList'
import { hasSeveralCreators } from '@/utils/creators'
import { questionTypeName } from '@/utils/questionTypes'

const { t } = useI18n()
const crud = useCrud()
const { requireConfirmation } = useGlobalModal()

const items = ref([])
const categories = ref([])
const forms = ref([])
const target = ref(null)

const showCreator = computed(() => hasSeveralCreators(items.value))
const getCategoryName = (id) => categories.value.find(entry => entry.id === id)?.name || t('common.unknown')
const getDataTypeLabel = (type) => questionTypeName(type, t)
const formsWith = (id) => forms.value.filter(form => (form.assigned_definitions || []).includes(id)).map(form => form.name)
const usesOf = (id) => formsWith(id).length

const list = useList(items, {
  columns: {
    name: item => item.name,
    category: item => item.category ? getCategoryName(item.category) : null,
    data_type: item => getDataTypeLabel(item.expected_data_type),
    forms: item => formsWith(item.id),
    description: item => item.description,
    creator: item => item.creator
  },
  facets: { category: 'views.metadata.category', data_type: 'views.metadata.data_type' }
})

const loadData = async () => {
  try {
    const [questions, cats, groups] = await Promise.all([api.get('metadata/definitions/'), api.get('category/metadata/'), api.get('metadata/groups/')])
    items.value = questions.data
    categories.value = cats.data
    forms.value = groups.data
  } catch (error) { reportApiError(error) }
}

const saved = () => {
  target.value = null
  loadData()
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
