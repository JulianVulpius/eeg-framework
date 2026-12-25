<template>
  <div class="category-manager">
    <CrudHeader :title="$t('nav.categories')" @add="openNew">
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
    <SettingSwitch field="categories_required" />

    <RecordTable :records="records" @edit="openItem">
      <template #columns>
        <SortHeader class="col-40" :list="list" column="name" :title="$t('common.name')" />
        <SortHeader v-if="list.has('description')" class="col-40" :list="list" column="description" :title="$t('common.description')" />
        <SortHeader class="col-10" :list="list" column="used" :title="$t('categories_info.used')" />
      </template>
      <template #cells="{ item }">
        <td><RowName :name="item.name" @open="openItem(item)" /></td>
        <td v-if="list.has('description')">{{ item.description }}</td>
        <td data-testid="category-used">{{ item.used ?? '-' }}</td>
      </template>
    </RecordTable>

    <RecordDialog :crud="crud" @save="save">
      <TextField v-model="form.name" :label="$t('common.name')" required :placeholder="$t('modal.name_placeholder')"
                 :error="crud.fieldErrors.value.name" />
      <TextField v-model="form.description" rows="4" :label="$t('common.description')" :placeholder="$t('modal.desc_placeholder')"
                 :error="crud.fieldErrors.value.description" />
    </RecordDialog>
  </div>
</template>

<script setup>
import { computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import AppIcon from '@/components/ui/AppIcon.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import IconText from '@/components/ui/IconText.vue'
import RecordDialog from '@/components/ui/RecordDialog.vue'
import TextField from '@/components/ui/TextField.vue'
import RecordTable from '@/components/table/RecordTable.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import SettingSwitch from '@/components/domain/admin/SettingSwitch.vue'
import { categoryPages } from '@/config/menuConfig.js'
import { useAuth } from '@/composables/useAuth'
import { useRecordForm } from '@/composables/useRecordForm'
import { useRecords } from '@/composables/useRecords'
import { categoryInfoKey, categoryUse } from '@/utils/studies/categoryInfo'

const props = defineProps({ categoryType: { type: String, required: true } })
const { t, te } = useI18n()
const router = useRouter()
const auth = useAuth()

const kinds = computed(() => categoryPages.filter(page => auth.offers(page.route) || page.route === `/categories/${props.categoryType}`))
const infoKey = computed(() => categoryInfoKey(props.categoryType))
const use = computed(() => categoryUse(props.categoryType))
const note = computed(() => (te(`${infoKey.value}_note`) ? t(`${infoKey.value}_note`) : ''))

const endpoint = () => `category/${props.categoryType}`
const records = useRecords({
  endpoint,
  params: { used: 1 },
  columns: {
    name: item => item.name,
    description: item => item.description,
    used: item => item.used
  }
})
const { list, loadData } = records
watch(() => props.categoryType, loadData)

const { crud, form, openNew, openItem, save } = useRecordForm({
  endpoint,
  empty: () => ({ name: '', description: '' }),
  fromItem: ({ name, description }) => ({ name, description }),
  onSaved: loadData
})
</script>

<style scoped>
.kind-picker { display: flex; align-items: center; gap: var(--space-2); font-weight: var(--fw-medium); white-space: nowrap; }
.kind-picker select { min-width: 14rem; }
</style>
