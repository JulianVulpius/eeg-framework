<template>
  <div class="role-management">
    <div class="page-header">
      <h1 class="page-title">{{ $t('nav.roles') }}</h1>
      <button v-if="mayChange" type="button" class="btn-primary" data-tour="role-new" @click="startNew">
        <AppIcon name="plus" /> {{ $t('admin.new_role') }}
      </button>
    </div>
    <p class="page-lead">{{ $t('admin.roles_hint') }}</p>
    <p v-if="!mayChange" class="page-lead readonly-note">{{ $t('admin.roles_readonly') }}</p>

    <div class="role-layout">
      <nav class="role-list card" :aria-label="$t('nav.roles')">
        <button
          v-for="role in roles" :key="role.id" type="button"
          class="role-item" :class="{ active: selected && selected.id === role.id }"
          @click="select(role)"
        >
          <span class="role-name">{{ role.name }} <AppIcon v-if="role.is_admin" name="lock" :size="14" /></span>
          <small>{{ $t('admin.user_count', { count: role.user_count }, role.user_count) }}</small>
        </button>
        <div v-if="!roles.length" class="text-muted empty">{{ $t('common.no_data') }}</div>
      </nav>

      <section v-if="draft" class="role-editor card">
        <div v-if="draft.is_admin" class="dialog-message is-warning admin-box">
          <div class="dialog-message-icon"><AppIcon name="lock" :size="28" /></div>
          <div class="dialog-message-text"><p class="m-0">{{ $t('admin.admin_role_text') }}</p></div>
        </div>

        <div v-if="mayChange && draft.id" class="editor-actions">
          <button type="button" class="btn-secondary btn-sm" @click="copyRole">{{ $t('admin.copy_role') }}</button>
          <button
            v-if="!readOnly && auth.realIsAdmin.value" type="button" class="btn-secondary btn-sm"
            :title="$t('admin.view_as_hint')" @click="viewAs"
          ><AppIcon name="eye" /> {{ $t('admin.view_as') }}</button>
          <button v-if="!readOnly" type="button" class="btn-secondary btn-sm delete-role" @click="removeRole">
            <AppIcon name="trash" /> {{ $t('actions.delete') }}
          </button>
        </div>

        <form @submit.prevent="save">
          <div class="form-row form-columns">
            <div class="form-group">
              <label for="role-name">{{ $t('common.name') }} *</label>
              <input id="role-name" v-model="draft.name" class="form-control" :disabled="readOnly"
                     :class="{ 'input-invalid': errors.name }" />
              <BaseInputError :message="errors.name" />
            </div>
            <div class="form-group flex-2">
              <label for="role-desc">{{ $t('common.description') }}</label>
              <input id="role-desc" v-model="draft.description" class="form-control" :disabled="readOnly" />
            </div>
          </div>

          <RightsMatrix
            v-if="!draft.is_admin" v-model="draft.permissions" :groups="matrixGroups" :implied="implied"
            :read-only="readOnly" show-own :limit="ownLimit" :limit-own="ownOnlyAreas" id-prefix="role"
          />
          <p v-if="!draft.is_admin" class="hint">{{ $t('admin.levels_hint') }}</p>

          <fieldset class="access" data-testid="role-access" :disabled="!mayChangeAccess">
            <legend>{{ $t('admin.access_title') }}</legend>
            <div class="form-group">
              <label for="role-place">{{ $t('admin.login_place') }}</label>
              <select id="role-place" v-model="draft.login_place" class="form-control narrow">
                <option v-for="place in ['anywhere', 'lab', 'computer']" :key="place" :value="place">{{ $t(`admin.place_${place}`) }}</option>
              </select>
              <small class="hint-text">{{ $t('admin.login_place_hint') }}</small>
            </div>
            <label class="checkbox-option" for="role-two-factor">
              <input id="role-two-factor" v-model="draft.require_two_factor" type="checkbox" />
              <span>{{ $t('admin.require_two_factor') }}<small class="hint-text">{{ $t('admin.require_two_factor_hint') }}</small></span>
            </label>
          </fieldset>

          <BaseInputError :message="errors.general" />
        </form>
        <SaveBar :dirty="dirty" :saving="saving" @save="save" @reset="reset" />
      </section>
      <section v-else class="role-editor card text-muted">{{ $t('admin.choose_role') }}</section>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import api, { apiErrorMessage, reportApiError } from '@/services/api'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import { useAuth } from '@/composables/useAuth'
import { useGlobalModal } from '@/composables/useGlobalModal'
import SaveBar from '@/components/ui/SaveBar.vue'
import { askBeforeLeaving, useDraft } from '@/composables/useUnsaved'
import RightsMatrix from '@/components/domain/RightsMatrix.vue'
import { standardDescription } from '@/utils/standardTexts'
import {
  ADMIN_AREAS, ALL_AREAS, AREAS, CONTENT_AREAS, LEVEL_RANK, OWN_AREAS, TAB_AREAS, compactLevels, completeLevels, roleLevel
} from '@/utils/permissions'

const { t } = useI18n()
const auth = useAuth()
const router = useRouter()
const { requireConfirmation } = useGlobalModal()

const roles = ref([])
const selected = ref(null)
const draft = ref(null)
const implied = ref({})
const saving = ref(false)
const errors = reactive({ name: '', general: '' })

const mayChange = computed(() => auth.can('roles', 'edit'))
const matrixGroups = computed(() => [
  { key: 'content', title: t('admin.group_content'), areas: CONTENT_AREAS },
  { key: 'admin', title: t('admin.group_admin'), areas: ADMIN_AREAS }
])
const ownLimit = computed(() => (auth.isAdmin.value ? null : (auth.user.value?.levels || {})))
const ownOnlyAreas = computed(() => OWN_AREAS.filter(area => auth.onlyOwn(area)))
const readOnly = computed(() => !mayChange.value || !!draft.value?.is_admin)
const mayChangeAccess = computed(() => mayChange.value && (!draft.value?.is_admin || auth.isAdmin.value))

const toDraft = (role) => ({
  id: role.id, name: role.name, description: standardDescription('roles', role.key, role.description || '', t), is_admin: role.is_admin,
  permissions: completeLevels(role.permissions),
  login_place: role.login_place || 'anywhere', require_two_factor: !!role.require_two_factor
})

const { dirty, keep, reset, sent, receive } = useDraft(() => draft.value, { save: () => save(), apply: value => { draft.value = value } })

const show = (role, next) => {
  selected.value = role
  draft.value = next
  errors.name = ''; errors.general = ''
  keep()
}

const select = async (role) => {
  if (await askBeforeLeaving()) show(role, toDraft(role))
}

const startNew = async () => {
  if (await askBeforeLeaving()) show(null, toDraft({ id: null, name: '', description: '', is_admin: false, permissions: {} }))
}

const withinOwn = (permissions) => {
  if (!ownLimit.value) return permissions
  const result = { ...permissions }
  for (const area of AREAS) {
    const mine = roleLevel(ownLimit.value, area)
    if (LEVEL_RANK[roleLevel(result, area)] > LEVEL_RANK[mine]) result[area] = mine
  }
  for (const area of TAB_AREAS) {
    const mine = roleLevel(ownLimit.value, area)
    if (LEVEL_RANK[roleLevel(result, area)] > LEVEL_RANK[mine]) result[area] = mine
  }
  for (const area of ownOnlyAreas.value) if (result[area] && result[area] !== 'none') result[`${area}.own`] = true
  return result
}

const copyRole = async () => {
  if (!(await askBeforeLeaving())) return
  const source = draft.value
  show(null, toDraft({ id: null, name: '', description: '', is_admin: false, permissions: {} }))
  const permissions = source.is_admin ? Object.fromEntries(ALL_AREAS.map(a => [a, 'delete'])) : { ...source.permissions }
  draft.value = toDraft({ id: null, name: `${source.name} (${t('admin.copy_suffix')})`, description: source.description,
    is_admin: false, permissions: withinOwn(completeLevels(permissions)), login_place: source.login_place,
    require_two_factor: source.require_two_factor })
}

const load = async () => {
  try {
    const [r, meta] = await Promise.all([api.get('roles/'), api.get('auth/meta/')])
    roles.value = r.data
    implied.value = meta.data.implied_read || {}
    selected.value = roles.value.find(role => role.id === selected.value?.id) || selected.value
  } catch (error) { reportApiError(error) }
}

const save = async () => {
  errors.name = ''; errors.general = ''
  if (!draft.value.name.trim()) { errors.name = t('errors.required_field'); return }
  saving.value = true
  const [edited, before] = [draft.value, sent()]
  const access = { login_place: draft.value.login_place, require_two_factor: draft.value.require_two_factor }
  const payload = { name: draft.value.name, description: draft.value.description, permissions: compactLevels(draft.value.permissions), ...access }
  try {
    let res
    if (draft.value.is_admin) res = await api.patch(`roles/${draft.value.id}/`, access, { authRequest: true })
    else if (draft.value.id) res = await api.put(`roles/${draft.value.id}/`, payload, { authRequest: true })
    else res = await api.post('roles/', payload, { authRequest: true })
    if (draft.value === edited) {
      selected.value = res.data
      receive(toDraft(res.data), before)
    }
    await load()
    auth.refresh()
  } catch (error) {
    const data = error.response?.data || {}
    if (data.name) errors.name = [].concat(data.name).join(' ')
    else errors.general = apiErrorMessage(error, t('errors.save_failed'))
  } finally {
    saving.value = false
  }
}

const viewAs = async () => {
  try {
    await auth.setViewAs(draft.value.id)
    router.push('/')
  } catch (error) { reportApiError(error) }
}

const removeRole = () => {
  const id = draft.value.id
  requireConfirmation(async () => {
    try {
      await api.delete(`roles/${id}/`)
      show(null, null)
      load()
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `roles/${id}/delete-preview/` })
}

onMounted(() => load())
</script>

<style scoped>
.readonly-note { color: var(--warning-text); }
.role-layout { display: grid; grid-template-columns: 260px 1fr; gap: var(--space-5); align-items: start; }
.role-list { display: flex; flex-direction: column; padding: var(--space-2); gap: 2px; }
.role-item { display: flex; flex-direction: column; align-items: flex-start; text-align: left; background: none; border: none;
  border-radius: var(--radius); padding: 8px 10px; cursor: pointer; color: var(--text); }
.role-item small { color: var(--text-muted); }
.role-item:hover { background: var(--surface-3); }
.role-item.active { background: var(--accent-subtle); color: var(--accent-text); }
.role-name { font-weight: var(--fw-semibold); }
.empty { padding: var(--space-3); }
.role-editor { padding: var(--space-5); }
.admin-box { margin-bottom: var(--space-4); }
.form-columns { display: flex; gap: var(--space-3); }
.flex-2 { flex: 2; }
.hint { font-size: var(--fs-xs); color: var(--text-muted); margin: var(--space-2) 0 var(--space-3); }
.editor-actions { display: flex; gap: var(--space-2); margin-bottom: var(--space-4); flex-wrap: wrap; justify-content: flex-end; }
.delete-role { color: var(--danger-text); }
.access { border: 1px solid var(--border); border-radius: var(--radius); padding: var(--space-3) var(--space-4); margin: 0 0 var(--space-3); }
.access legend { font-weight: var(--fw-semibold); padding: 0 var(--space-2); }
.access input[type="checkbox"] { margin-top: 4px; }
.access .form-group { margin-bottom: var(--space-3); }
.narrow { max-width: 22rem; }
@media (max-width: 860px) {
  .role-layout { grid-template-columns: minmax(0, 1fr); }
  .role-list { flex-direction: row; flex-wrap: wrap; }
  .form-columns { flex-wrap: wrap; }
}
</style>
