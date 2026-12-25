<template>
  <div class="category-manager">
    <CrudHeader :title="$t('nav.metadata_definitions')" @add="dialog = { question: null }" />

    <RecordTable :records="records" @edit="edit">
      <template #columns>
        <SortHeader class="col-20" :list="list" column="name" :title="$t('common.name')" />
        <SortHeader v-if="list.has('category')" class="col-20" :list="list" column="category" :title="$t('views.metadata.category')" />
        <SortHeader class="col-15" :list="list" column="data_type" :title="$t('views.metadata.data_type')" />
        <SortHeader v-if="list.has('description')" class="col-25" :list="list" column="description" :title="$t('common.description')" />
        <SortHeader v-if="list.has('forms')" class="col-20" :list="list" column="forms" :title="$t('nav.metadata_groups')" />
        <SortHeader v-if="showCreator" class="col-20" :list="list" column="creator" :title="$t('common.creator')" />
      </template>
      <template #cells="{ item }">
        <td><RowName :name="item.name" @open="edit(item)" /></td>
        <td v-if="list.has('category')"><CategoryBadge :name="categoryName(item)" /></td>
        <td><span class="badge badge-neutral">{{ typeName(item) }}</span></td>
        <td v-if="list.has('description')">{{ item.description || '-' }}</td>
        <td v-if="list.has('forms')">{{ formsWith(item).join(', ') || '-' }}</td>
        <td v-if="showCreator">{{ item.creator || '-' }}</td>
      </template>
    </RecordTable>

    <QuestionDialog v-if="dialog" :question="dialog.question" :uses="formsWith(dialog.question).length" @close="dialog = null"
                    @saved="dialog = null; loadData()" />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import CategoryBadge from '@/components/table/CategoryBadge.vue'
import RecordTable from '@/components/table/RecordTable.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import QuestionDialog from '@/components/domain/forms/QuestionDialog.vue'
import { useRecords } from '@/composables/useRecords'
import { questionTypeName } from '@/utils/forms/questionTypes'
import { nameById } from '@/utils/ui/recordNames'

const { t } = useI18n()

const records = useRecords({
  endpoint: 'metadata/definitions',
  related: { categories: 'category/metadata', forms: 'metadata/groups' },
  columns: {
    name: item => item.name,
    category: item => categoryName(item),
    data_type: item => typeName(item),
    forms: item => formsWith(item),
    description: item => item.description,
    creator: item => item.creator
  },
  facets: { category: 'views.metadata.category', data_type: 'views.metadata.data_type' }
})
const { categories, forms, list, showCreator, loadData } = records

const categoryName = (question) => question.category && nameById(categories.value, question.category, t('common.unknown'))
const typeName = (question) => questionTypeName(question.expected_data_type, t)
const formsWith = (question) => forms.value.filter(form => form.assigned_definitions?.includes(question?.id)).map(form => form.name)

const dialog = ref(null)
const edit = (question) => { dialog.value = { question } }
</script>
