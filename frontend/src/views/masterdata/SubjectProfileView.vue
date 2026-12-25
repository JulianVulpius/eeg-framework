<template>
  <div class="category-manager">
    <CrudHeader :title="$t('nav.subjects')" @add="open(null)">
      <router-link v-if="mayImport" to="/sessions/import?kind=subjects" class="btn-secondary no-underline" data-testid="subjects-import">
        <AppIcon name="upload" /> {{ $t('add_subjects.from_list_link') }}
      </router-link>
      <MetadataHeaderActions :meta="records.meta" />
    </CrudHeader>
    <p v-if="!showPersonal" class="page-lead"><AppIcon name="lock" /> {{ $t('subject_account.personal_hidden') }}</p>

    <RecordTable :records="records" :actions="actionsOf" @edit="open">
      <template #columns>
        <SortHeader class="col-20" :list="list" column="identifier" :title="$t('master_data.identifier')" />
        <SortHeader v-if="list.has('firstname')" class="col-15" :list="list" column="firstname" :title="$t('master_data.firstname')" />
        <SortHeader v-if="list.has('lastname')" class="col-15" :list="list" column="lastname" :title="$t('master_data.lastname')" />
        <SortHeader v-if="list.has('birthday')" class="col-12" :list="list" column="birthday" :title="$t('master_data.birthday')" />
        <SortHeader v-if="list.has('gender')" class="col-12" :list="list" column="gender" :title="$t('master_data.gender')" />
        <SortHeader v-if="list.has('account')" class="col-15" :list="list" column="account" :title="$t('subject_account.column')" />
      </template>
      <template #cells="{ item }">
        <td><RowName :name="item.identifier" level="view" @open="open(item)" /></td>
        <td v-if="list.has('firstname')">{{ item.firstname || '-' }}</td>
        <td v-if="list.has('lastname')">{{ item.lastname || '-' }}</td>
        <td v-if="list.has('birthday')" class="nowrap">{{ formatDay(item.birthday) }}</td>
        <td v-if="list.has('gender')">{{ genderLabel(item.gender) }}</td>
        <td v-if="list.has('account')">
          <span v-if="item.account" class="badge" :class="item.account.is_active ? 'badge-success' : 'badge-neutral'"
                :title="$t('subject_account.has_account')">
            <AppIcon name="key" /> {{ item.account.username }}
          </span>
          <span v-else class="text-muted">-</span>
        </td>
      </template>
    </RecordTable>

    <SubjectDialog :isOpen="dialog.open" :subject="dialog.subject" :start="dialog.tab" :identifiers="items.map(item => item.identifier)"
                   @close="dialog.open = false" @saved="loadData" @changed="take" />
  </div>
</template>

<script setup>
import { computed, reactive } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import AppIcon from '@/components/ui/AppIcon.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import RecordTable from '@/components/table/RecordTable.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import MetadataHeaderActions from '@/components/domain/forms/MetadataHeaderActions.vue'
import SubjectDialog from '@/components/domain/participants/SubjectDialog.vue'
import { useAuth } from '@/composables/useAuth'
import { useFormatters } from '@/composables/useFormatters'
import { useRecords } from '@/composables/useRecords'
import { GENDERS } from '@/utils/participants/subjects'

const { t } = useI18n()
const router = useRouter()
const auth = useAuth()
const { formatDay } = useFormatters()

const mayImport = computed(() => auth.can('subjects', 'edit') && auth.can('import', 'edit'))
const showPersonal = computed(() => auth.can('personal_data', 'view'))
const personal = (read) => (item) => (showPersonal.value ? read(item) : null)
const genderLabel = (code) => (GENDERS[code] ? t(GENDERS[code]) : '-')

const records = useRecords({
  endpoint: 'subjects',
  metadata: 'subjectprofile',
  sort: 'identifier',
  columns: {
    identifier: item => item.identifier,
    firstname: personal(item => item.firstname),
    lastname: personal(item => item.lastname),
    birthday: personal(item => item.birthday),
    gender: item => (GENDERS[item.gender] ? genderLabel(item.gender) : null),
    account: item => item.account?.username
  }
})
const { items, list, loadData } = records

const dialog = reactive({ open: false, subject: null, tab: 'details' })
const open = (subject, tab = 'details') => Object.assign(dialog, { open: true, subject, tab })
const take = (subject) => {
  items.value = items.value.map(item => (item.id === subject.id ? subject : item))
  dialog.subject = subject
}

const actionsOf = (item) => ({
  extra: [
    auth.offers('/sessions/list') && {
      key: 'sessions',
      icon: 'list',
      label: t('subject_dialog.sessions'),
      run: () => router.push({ path: '/sessions/list', query: { q: item.identifier } })
    },
    { key: 'notes', icon: 'info', label: t('subject_dialog.notes'), run: () => open(item, 'notes') },
    auth.can('users', 'edit') && { key: 'account', icon: 'key', label: t('subject_dialog.account'), run: () => open(item, 'account') }
  ]
})
</script>
