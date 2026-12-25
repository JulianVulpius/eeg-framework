<template>
  <div class="user-management">
    <CrudHeader :title="$t('nav.users')" @add="openCreate" />
    <p class="page-lead">{{ $t('admin.users_hint') }}</p>

    <ListBar :list="list" />
    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="showId" class="id-column">{{ $t('common.id') }}</th>
            <SortHeader class="col-20" :list="list" column="username" :title="$t('auth.username')" />
            <SortHeader class="col-20" :list="list" column="name" :title="$t('common.name')" />
            <SortHeader class="col-25" :list="list" column="roles" :title="$t('auth.roles')" />
            <SortHeader class="col-15" :list="list" column="status" :title="$t('admin.status')" />
            <SortHeader class="col-15" :list="list" column="last_login" :title="$t('admin.last_login')" />
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="u in list.rows.value" :key="u.id" :class="{ 'row-inactive': !u.is_active }">
            <td v-if="showId" class="id-column">{{ u.id }}</td>
            <td><RowName :name="u.username" @open="openEdit(u)" /><span v-if="u.id === me?.id" class="you"> ({{ $t('admin.you') }})</span></td>
            <td>{{ fullName(u) || '-' }}<small v-if="u.email" class="text-muted d-block"><AppIcon name="mail" :size="13" /> {{ u.email }}</small></td>
            <td>
              <span v-for="rid in u.roles" :key="rid" class="badge role-badge"
                    :class="[roleById(rid)?.is_admin ? 'badge-danger' : 'badge-accent', { 'role-ended': ended(u, rid) }]">
                {{ roleText(u, rid) }}
              </span>
              <span v-if="u.subject" class="badge badge-warning role-badge" :title="$t('subject_account.subject_badge_hint')">
                {{ $t('my_data.subject_label', { id: u.subject.identifier }) }}
              </span>
              <span v-if="!u.roles.length && !u.subject" class="text-muted">-</span>
            </td>
            <td>
              <span class="badge" :class="STATUS_BADGE[statusOf(u)]">{{ $t(`admin.${statusOf(u)}`) }}</span>
              <span v-if="u.two_factor?.enabled" class="badge badge-neutral two-factor-badge" data-testid="user-two-factor">
                {{ $t('two_factor.badge') }}
              </span>
            </td>
            <td>{{ u.last_login ? formatDate(u.last_login) : $t('admin.never') }}</td>
            <td class="actions-cell">
              <TableActionButtons :item-label="u.username" :show-delete="false" :extra="moreFor(u)" @edit="openEdit(u)" />
            </td>
          </tr>
          <ListEnd :list="list" />
        </tbody>
      </table>
    </div>

    <BaseModal :isOpen="dialogOpen" :title="editing ? $t('admin.edit_user') : $t('admin.new_user')" @close="dialogOpen = false">
      <form @submit.prevent="save">
        <div class="form-group">
          <label for="usr-name">{{ $t('auth.username') }} *</label>
          <input id="usr-name" v-model="form.username" class="form-control" autocomplete="off"
                 :class="{ 'input-invalid': fieldErrors.username }" aria-describedby="usr-name-hint" />
          <small id="usr-name-hint" class="hint-text">{{ $t('pw_rules.username', { n: auth.passwordRules.value?.username_min_length || 3 }) }}</small>
          <BaseInputError :message="fieldErrors.username" />
        </div>
        <div class="form-row form-columns">
          <div class="form-group">
            <label for="usr-first">{{ $t('auth.first_name') }}</label>
            <input id="usr-first" v-model="form.first_name" class="form-control" />
          </div>
          <div class="form-group">
            <label for="usr-last">{{ $t('auth.last_name') }}</label>
            <input id="usr-last" v-model="form.last_name" class="form-control" />
          </div>
        </div>
        <div class="form-group">
          <label for="usr-email">{{ $t('mail.address') }}</label>
          <input id="usr-email" v-model="form.email" type="email" class="form-control" autocomplete="off"
                 :class="{ 'input-invalid': fieldErrors.email }" />
          <BaseInputError :message="fieldErrors.email" />
          <label v-if="!editing && form.email" class="checkbox-label notify-option">
            <input v-model="notify" type="checkbox" />
            <span>{{ $t('mail.notify_account') }}</span>
          </label>
        </div>
        <div v-if="auth.sso.value || form.external_id" class="form-group">
          <label for="usr-external">{{ $t('sso.external_id') }}</label>
          <input id="usr-external" v-model="form.external_id" class="form-control" autocomplete="off" aria-describedby="usr-external-hint" />
          <small id="usr-external-hint" class="hint-text">{{ $t('sso.external_id_hint') }}</small>
          <BaseInputError :message="fieldErrors.external_id" />
        </div>
        <fieldset class="form-group role-choice">
          <legend>{{ $t('auth.roles') }}</legend>
          <label v-for="role in roles" :key="role.id" class="checkbox-label role-option">
            <input v-model="form.roles" type="checkbox" :value="role.id" :disabled="role.is_admin && !isAdmin" />
            <span>
              <strong>{{ role.name }}</strong>
              <small v-if="role.description">: {{ standardDescription('roles', role.key, role.description, $t) }}</small>
            </span>
            <DateInput v-if="form.roles.includes(role.id) && !role.is_admin" v-model="form.role_valid_until[role.id]"
                   class="until-input" :aria-label="`${$t('admin.valid_until')}: ${role.name}`"
                   :title="$t('admin.valid_until')" :data-until="role.id" />
          </label>
          <p v-if="!form.roles.length && !editing?.subject" class="note note-warning m-0" data-testid="user-no-role">
            {{ $t('admin.no_role_hint') }}
          </p>
          <p v-else class="hint">{{ $t('admin.roles_add_up') }}</p>
        </fieldset>
        <p v-if="!editing" class="hint">{{ $t('admin.start_password_hint') }}</p>
        <BaseInputError :message="fieldErrors.general" />
        <div class="modal-actions">
          <button type="button" class="btn-secondary" @click="dialogOpen = false">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary" :disabled="saving">{{ $t('actions.save') }}</button>
        </div>
      </form>
    </BaseModal>

    <BaseModal :isOpen="!!issued" :title="$t('admin.start_password_title')" @close="issued = null">
      <StartPasswordBox
        v-if="issued" :username="issued.username" :password="issued.password" :who="issued.who"
        :isSubject="issued.isSubject" :mail="issued.mail"
      />
      <div class="modal-actions">
        <button type="button" class="btn-primary" @click="issued = null">{{ $t('admin.done') }}</button>
      </div>
    </BaseModal>
    <BaseModal :isOpen="!!rights" :title="rights ? $t('admin.rights_of', { user: rights.user.username }) : ''" @close="rights = null">
      <div v-if="rights" data-testid="rights-overview">
        <p v-if="rights.is_admin" class="dialog-message is-warning m-0">{{ $t('admin.rights_admin') }}</p>
        <template v-else>
          <h3 class="rights-title">{{ $t('auth.roles') }}</h3>
          <ul class="rights-roles">
            <li v-for="role in rights.roles" :key="role.id" :class="{ 'text-muted': !role.active }">
              {{ role.name }}<template v-if="role.valid_until"> · {{ role.active ? $t('admin.until', { day: formatDay(role.valid_until) })
                : $t('admin.ended', { day: formatDay(role.valid_until) }) }}</template>
            </li>
            <li v-if="!rights.roles.length" class="text-muted">-</li>
          </ul>
          <h3 class="rights-title">{{ $t('admin.rights_levels') }}</h3>
          <table class="data-table rights-table">
            <tbody>
              <tr v-for="area in AREAS.filter(a => rights.levels[a] && rights.levels[a] !== 'none')" :key="area" :data-area="area">
                <th scope="row">{{ $t(`auth.areas.${areaKey(area)}`) }}</th>
                <td>
                  {{ $t(`auth.levels.${rights.levels[area]}`) }}<template v-if="rights.own.includes(area)"> · {{ $t('admin.only_own') }}</template>
                </td>
              </tr>
            </tbody>
          </table>
          <h3 class="rights-title">{{ $t('admin.rights_studies') }}</h3>
          <ul class="rights-roles">
            <li v-for="(grant, index) in rights.study_grants" :key="index">
              <strong>{{ grant.event_name }}</strong><template v-if="grant.group_name"> ({{ grant.group_name }})</template>: {{ grant.role }}
            </li>
            <li v-if="!rights.study_grants.length" class="text-muted">-</li>
          </ul>
        </template>
      </div>
    </BaseModal>
  </div>
</template>

<script setup>
import { standardDescription } from '@/utils/standardTexts'
import { AREAS, areaKey } from '@/utils/permissions'
import { computed, onMounted, reactive, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import DateInput from '@/components/ui/DateInput.vue'
import { useI18n } from 'vue-i18n'
import api, { apiErrorMessage, reportApiError } from '@/services/api'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import ListBar from '@/components/table/ListBar.vue'
import ListEnd from '@/components/table/ListEnd.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import StartPasswordBox from '@/components/auth/StartPasswordBox.vue'
import { useAuth } from '@/composables/useAuth'
import { useFormatters } from '@/composables/useFormatters'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useList } from '@/composables/useList'
import { localDay } from '@/utils/dates'

const { t } = useI18n()
const auth = useAuth()
const { formatDate, formatDay } = useFormatters()
const { requireConfirmation } = useGlobalModal()
const me = auth.user
const isAdmin = auth.isAdmin
const canEdit = computed(() => auth.can('users', 'edit'))

const users = ref([])
const roles = ref([])
const showId = computed(() => auth.preferences.value.id_column === 'shown')
const dialogOpen = ref(false)
const editing = ref(null)
const saving = ref(false)
const form = reactive({ username: '', first_name: '', last_name: '', email: '', external_id: '', roles: [], role_valid_until: {} })
const today = () => localDay()
const ended = (u, rid) => !!u.role_valid_until?.[rid] && u.role_valid_until[rid] < today()
const rights = ref(null)
const openRights = async (u) => {
  try {
    rights.value = { user: u, ...(await api.get(`users/${u.id}/rights/`)).data }
  } catch (error) { reportApiError(error) }
}
const fieldErrors = reactive({ username: '', email: '', external_id: '', general: '' })
const issued = ref(null)
const notify = ref(true)

const fullName = (u) => `${u.first_name || ''} ${u.last_name || ''}`.trim()
const roleById = (id) => roles.value.find(r => r.id === id)
const roleText = (user, id) => {
  const end = user.role_valid_until?.[id]
  return `${roleById(id)?.name || `#${id}`}${end ? ` · ${t('admin.until', { day: formatDay(end) })}` : ''}`
}
const STATUS_BADGE = { inactive: 'badge-neutral', locked: 'badge-danger', must_change: 'badge-warning', active: 'badge-success' }
const statusOf = (user) => {
  if (!user.is_active) return 'inactive'
  if (user.locked) return 'locked'
  return user.must_change_password ? 'must_change' : 'active'
}
const list = useList(users, {
  sort: 'username',
  columns: {
    username: u => u.username,
    name: u => fullName(u),
    email: u => u.email,
    roles: u => [...u.roles.map(id => roleById(id)?.name || ''), u.subject?.identifier || ''].filter(Boolean),
    status: u => t(`admin.${statusOf(u)}`),
    last_login: u => u.last_login
  },
  facets: { status: 'admin.status' }
})
const moreFor = (u) => {
  const other = u.id !== me.value?.id
  return [
    { key: 'user-rights', icon: 'eye', label: t('admin.rights_overview'), run: () => openRights(u) },
    canEdit.value && { key: 'reset-password', icon: 'key', label: t('admin.reset_password'), run: () => resetPassword(u) },
    canEdit.value &&
      other &&
      u.two_factor?.enabled && { key: 'reset-two-factor', icon: 'phone', label: t('two_factor.reset'), run: () => resetTwoFactor(u) },
    canEdit.value &&
      other && {
        key: 'toggle-active',
        icon: u.is_active ? 'pause' : 'play',
        label: t(u.is_active ? 'admin.deactivate' : 'admin.activate'),
        run: () => toggleActive(u)
      }
  ]
}

const load = async () => {
  try {
    const [u, r] = await Promise.all([api.get('users/'), api.get('roles/')])
    users.value = u.data
    roles.value = r.data
  } catch (error) { reportApiError(error) }
}

const resetErrors = () => { fieldErrors.username = ''; fieldErrors.email = ''; fieldErrors.external_id = ''; fieldErrors.general = '' }

const issuedFor = (u, password, mail = null) => ({
  username: u.username, password, mail,
  who: u.subject ? t('my_data.subject_label', { id: u.subject.identifier }) : (fullName(u) || u.username),
  isSubject: !!u.subject
})

const openCreate = () => {
  editing.value = null
  Object.assign(form, { username: '', first_name: '', last_name: '', email: '', external_id: '', roles: [], role_valid_until: {} })
  notify.value = true
  resetErrors()
  dialogOpen.value = true
}

const openEdit = (u) => {
  editing.value = u
  Object.assign(form, { username: u.username, first_name: u.first_name, last_name: u.last_name, email: u.email || '',
    external_id: u.external_id || '', roles: [...u.roles], role_valid_until: { ...(u.role_valid_until || {}) } })
  resetErrors()
  dialogOpen.value = true
}

const untilPayload = () => Object.fromEntries(Object.entries(form.role_valid_until)
  .filter(([id, day]) => day && form.roles.includes(Number(id))))

const save = async () => {
  resetErrors()
  if (!form.username.trim()) { fieldErrors.username = t('errors.required_field'); return }
  saving.value = true
  try {
    if (editing.value) {
      await api.patch(`users/${editing.value.id}/`, { ...form, role_valid_until: untilPayload() }, { authRequest: true })
    } else {
      const res = await api.post(
        'users/',
        { ...form, role_valid_until: untilPayload(), notify: !!form.email && notify.value },
        { authRequest: true, hideToast: true }
      )
      issued.value = issuedFor(res.data, res.data.initial_password, res.data.mail || null)
    }
    dialogOpen.value = false
    load()
    if (editing.value && editing.value.id === me.value?.id) auth.refresh()
  } catch (error) {
    const data = error.response?.data || {}
    if (data.username) fieldErrors.username = [].concat(data.username).join(' ')
    else if (data.email) fieldErrors.email = [].concat(data.email).join(' ')
    else if (data.external_id) fieldErrors.external_id = [].concat(data.external_id).join(' ')
    else fieldErrors.general = apiErrorMessage(error, t('errors.save_failed'))
  } finally {
    saving.value = false
  }
}

const resetPassword = (u) => {
  requireConfirmation(async () => {
    try {
      const res = await api.post(`users/${u.id}/reset-password/`, null, { hideToast: true })
      issued.value = issuedFor(u, res.data.initial_password, res.data.mail || null)
      load()
    } catch (error) { reportApiError(error) }
  }, { title: t('admin.reset_password'), message: t('admin.reset_confirm', { user: u.username }), confirmLabel: t('admin.reset_password') })
}

const resetTwoFactor = (u) => {
  requireConfirmation(async () => {
    try {
      await api.post(`users/${u.id}/reset-two-factor/`, null, { hideToast: true })
      load()
    } catch (error) { reportApiError(error) }
  }, { title: t('two_factor.reset'), message: t('two_factor.reset_confirm', { user: u.username }), confirmLabel: t('two_factor.reset') })
}

const toggleActive = async (u) => {
  try {
    await api.patch(`users/${u.id}/`, { is_active: !u.is_active }, { authRequest: true })
    load()
  } catch (error) {
    reportApiError(error)
  }
}

onMounted(load)
</script>

<style scoped>
.row-inactive td { color: var(--text-muted); }
.you { color: var(--text-muted); font-size: var(--fs-xs); }
.role-badge { margin: 0 4px 4px 0; }
.two-factor-badge { margin-left: 4px; }
.role-ended { opacity: 0.55; text-decoration: line-through; }
.until-input { width: auto; margin-left: auto; padding: 2px 6px; font-size: var(--fs-xs); }
.rights-title { font-size: var(--fs-sm); margin: var(--space-3) 0 var(--space-1); color: var(--text-2); }
.rights-roles { margin: 0; padding-left: 1.2em; }
.rights-table th { text-align: left; font-weight: var(--fw-semibold); }
.row-actions { display: flex; align-items: center; gap: 2px; justify-content: flex-end; }
.form-columns { display: flex; gap: var(--space-3); }
.notify-option { margin-top: 6px; font-weight: normal; }
.role-choice { border: none; padding: 0; margin: 0 0 var(--space-4); }
.role-choice legend { font-size: var(--fs-sm); font-weight: var(--fw-semibold); color: var(--text-2); margin-bottom: 6px; }
.role-option { display: flex; gap: 8px; align-items: flex-start; font-weight: normal; margin-bottom: 6px; cursor: pointer; }
.role-option small { color: var(--text-muted); }
.hint { font-size: var(--fs-xs); color: var(--text-muted); margin: 4px 0 var(--space-3); }
</style>
