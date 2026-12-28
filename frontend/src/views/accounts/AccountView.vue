<template>
  <div class="account-view">
    <h1 class="page-title">{{ $t('auth.account_title') }}</h1>

    <div class="account-grid">
      <section class="card" data-tour="account-profile">
        <h2 class="card-title">{{ $t('auth.profile') }}</h2>
        <form @submit.prevent="saveProfile">
          <div class="form-group">
            <label for="acc-user">{{ $t('auth.username') }}</label>
            <input id="acc-user" :value="user?.username" class="form-control" disabled />
          </div>
          <div class="form-row">
            <div class="form-group">
              <label for="acc-first">{{ $t('auth.first_name') }}</label>
              <input id="acc-first" v-model="profile.first_name" class="form-control" />
            </div>
            <div class="form-group">
              <label for="acc-last">{{ $t('auth.last_name') }}</label>
              <input id="acc-last" v-model="profile.last_name" class="form-control" />
            </div>
          </div>
          <div class="form-group">
            <label for="acc-email">{{ $t('mail.address') }}</label>
            <input id="acc-email" v-model="profile.email" type="email" class="form-control" autocomplete="email" />
            <small class="hint">{{ $t('mail.own_address_hint') }}</small>
          </div>
          <div class="form-group">
            <label for="acc-lang">{{ $t('auth.language') }}</label>
            <select id="acc-lang" v-model="profile.language" class="form-control">
              <option value="de">Deutsch</option>
              <option value="en">English</option>
            </select>
          </div>
          <button type="submit" class="btn-primary" :disabled="savingProfile">{{ $t('actions.save') }}</button>
        </form>
      </section>

      <section class="card" data-tour="account-password">
        <h2 class="card-title">{{ $t('auth.change_title') }}</h2>
        <PasswordChangeForm />
      </section>

      <section v-if="!user?.subject_only" id="zweiter-faktor" class="card" data-testid="account-two-factor">
        <h2 class="card-title">{{ $t('two_factor.title') }}</h2>
        <p class="hint">{{ $t('two_factor.hint') }}</p>
        <TwoFactorCard />
      </section>

      <section v-if="!user?.subject_only" class="card" data-tour="account-pin">
        <h2 class="card-title">{{ $t('auth.pin_title') }}</h2>
        <p class="hint">{{ $t('auth.pin_hint') }}</p>
        <p class="pin-state">{{ user?.has_pin ? $t('auth.pin_set') : $t('auth.pin_not_set') }}</p>
        <form @submit.prevent="savePin">
          <div class="form-group">
            <label for="acc-pin">{{ $t('auth.pin_new') }}</label>
            <input id="acc-pin" v-model="pin" inputmode="numeric" maxlength="8" class="form-control" autocomplete="off"
                   :placeholder="$t('auth.pin_placeholder')" />
          </div>
          <div class="form-group">
            <label for="acc-pin-pw">{{ $t('auth.current_password') }}</label>
            <PasswordInput id="acc-pin-pw" v-model="pinPassword" autocomplete="current-password" />
          </div>
          <BaseInputError :message="pinError" />
          <div class="pin-actions">
            <button type="submit" class="btn-primary" :disabled="!pin || !pinPassword">{{ $t('auth.pin_save') }}</button>
            <button v-if="user?.has_pin" type="button" class="btn-secondary" :disabled="!pinPassword" @click="removePin">
              {{ $t('auth.pin_remove') }}
            </button>
          </div>
        </form>
      </section>

      <PreferencesCard />

      <section class="card" data-tour="account-rights">
        <h2 class="card-title">{{ $t('auth.my_rights') }}</h2>
        <p v-if="user?.is_admin" class="admin-note">{{ $t('auth.admin_all') }}</p>
        <p class="roles-line"><strong>{{ $t('auth.roles') }}:</strong> {{ roleNames || '-' }}</p>
        <p v-for="item in roleEnds" :key="item.name" class="roles-line" data-testid="account-role-until">
          {{ item.name }}: {{ $t('admin.until', { day: item.day }) }}
        </p>
        <button type="button" class="btn-link" :aria-expanded="rightsOpen ? 'true' : 'false'" data-testid="account-rights-toggle"
                @click="rightsOpen = !rightsOpen">
          {{ $t(rightsOpen ? 'auth.rights_hide' : 'auth.rights_show') }}
        </button>
        <table v-if="rightsOpen" class="report-table rights-table">
          <tbody>
            <tr v-for="area in AREAS" :key="area">
              <td>{{ $t(`auth.areas.${areaKey(area)}`) }}</td>
              <td>
                <span class="badge" :class="levelOf(area) === 'none' ? 'badge-neutral' : 'badge-accent'">
                  {{ $t(`auth.level_reach.${levelOf(area)}`) }}
                </span>
                <small v-if="auth.onlyOwn(area)" class="own-note">{{ $t('admin.only_own') }}</small>
                <small v-else-if="levelOf(area) !== 'none' && auth.onlyOwnStudies(area)" class="own-note">{{ $t('admin.only_own_studies') }}</small>
              </td>
            </tr>
          </tbody>
        </table>
        <template v-if="user?.study_grants?.length">
          <h3 class="sub-title">{{ $t('study_roles.my_study_roles') }}</h3>
          <ul class="grant-list">
            <li v-for="(entry, i) in user.study_grants" :key="i">
              <strong>{{ entry.event_name }}</strong><span v-if="entry.group_name"> · {{ entry.group_name }}</span>, {{ entry.role }}:
              <span v-for="(level, area) in entry.levels" :key="area" class="badge badge-accent grant-badge">
                {{ $t(`auth.areas.${areaKey(area)}`) }}: {{ $t(`auth.levels.${level}`) }}
              </span>
            </li>
          </ul>
        </template>
      </section>
    </div>
  </div>
</template>

<script setup>
import PasswordInput from '@/components/accounts/PasswordInput.vue'
import { computed, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import PasswordChangeForm from '@/components/accounts/PasswordChangeForm.vue'
import TwoFactorCard from '@/components/accounts/TwoFactorCard.vue'
import PreferencesCard from '@/components/accounts/PreferencesCard.vue'
import { useAuth } from '@/composables/useAuth'
import { useToast } from '@/composables/useToast'
import { useDraft } from '@/composables/useUnsaved'
import { AREAS, areaKey } from '@/utils/accounts/permissions'
import { serverDetail } from '@/utils/apiErrors'
import { useFormatters } from '@/composables/useFormatters'

const { t } = useI18n()
const { formatDay } = useFormatters()
const auth = useAuth()
const { showToast } = useToast()
const user = auth.user

const profile = reactive({ first_name: '', last_name: '', email: '', language: 'de' })
const savingProfile = ref(false)
const rightsOpen = ref(false)
const pin = ref('')
const pinPassword = ref('')
const pinError = ref('')

const { sent, receive } = useDraft(() => profile, { save: () => saveProfile(), apply: value => Object.assign(profile, value) })

const profileOf = (account) => ({
  first_name: account.first_name, last_name: account.last_name, email: account.email || '', language: account.language
})
watch(user, (account) => { if (account) receive(profileOf(account)) }, { immediate: true })

const roleNames = computed(() => (user.value?.roles || []).map(role => role.name).join(', '))
const roleEnds = computed(() => (user.value?.roles || [])
  .filter(role => user.value?.role_valid_until?.[role.id])
  .map(role => ({ name: role.name, day: formatDay(user.value.role_valid_until[role.id]) })))
const levelOf = (area) => (user.value?.is_admin ? 'delete' : (user.value?.levels?.[area] || 'none'))

const saveProfile = async () => {
  savingProfile.value = true
  const before = sent()
  try {
    receive(profileOf(await auth.updateMe({ ...profile })), before)
    showToast(t('toast.updated'), 'success')
  } catch (error) {
    const emailError = error.response?.data?.email
    showToast(emailError ? [].concat(emailError).join(' ') : t('errors.save_failed'), 'error')
  } finally {
    savingProfile.value = false
  }
}

const sendPin = async (value) => {
  pinError.value = ''
  try {
    await auth.setPin(pinPassword.value, value)
    pin.value = ''
    pinPassword.value = ''
    showToast(t(value ? 'auth.pin_saved' : 'auth.pin_removed'), 'success')
  } catch (error) {
    const data = error.response?.data || {}
    pinError.value = [].concat(data.pin || data.password || serverDetail(error) || t('errors.save_failed')).join(' ')
  }
}
const savePin = () => sendPin(pin.value.trim())
const removePin = () => sendPin('')
</script>

<style scoped>
.account-view { max-width: 1100px; }
.account-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: var(--space-5); }
.card-title { font-size: var(--fs-lg); margin: 0 0 var(--space-4); }
.hint { font-size: var(--fs-sm); color: var(--text-2); margin: 0 0 var(--space-2); }
.pin-state { font-size: var(--fs-sm); font-weight: var(--fw-semibold); margin: 0 0 var(--space-3); }
.pin-actions { display: flex; gap: var(--space-3); }
.admin-note { color: var(--accent-text); font-weight: var(--fw-semibold); }
.roles-line { font-size: var(--fs-sm); }
.rights-table td { padding: 4px 8px; }
.sub-title { font-size: var(--fs-base); margin: var(--space-4) 0 var(--space-2); }
.grant-list { margin: 0; padding-left: 1.2em; font-size: var(--fs-sm); }
.grant-list li { margin-bottom: 6px; }
.grant-badge { margin-left: 4px; }
.own-note { margin-left: 6px; color: var(--text-muted); font-size: var(--fs-xs); }
</style>
