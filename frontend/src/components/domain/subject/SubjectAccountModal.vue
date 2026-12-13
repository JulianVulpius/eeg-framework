<template>
  <BaseModal :isOpen="isOpen" :title="$t('subject_account.title', { id: subject?.identifier || '' })" @close="close">
    <template v-if="issuedPassword">
      <StartPasswordBox
        :username="issuedUser" :password="issuedPassword" :isSubject="true" :mail="issuedMail"
        :who="$t('my_data.subject_label', { id: subject?.identifier || '' })"
      />
      <div class="modal-actions">
        <button type="button" class="btn-primary" @click="close">{{ $t('admin.done') }}</button>
      </div>
    </template>

    <template v-else-if="account">
      <dl class="account-facts">
        <dt>{{ $t('auth.username') }}</dt>
        <dd><strong>{{ account.username }}</strong></dd>
        <dt>{{ $t('admin.status') }}</dt>
        <dd>
          <span class="badge" :class="account.is_active ? 'badge-success' : 'badge-neutral'">
            {{ account.is_active ? $t('admin.active') : $t('admin.inactive') }}
          </span>
        </dd>
        <dt>{{ $t('admin.last_login') }}</dt>
        <dd>{{ account.last_login ? formatDate(account.last_login) : $t('admin.never') }}</dd>
        <dt>{{ $t('mail.address') }}</dt>
        <dd><template v-if="account.email">{{ account.email }}</template><AppIcon v-else-if="account.has_email" name="check" tone="ok" :label="$t('common.yes')" /><template v-else>–</template></dd>
      </dl>
      <p class="hint">{{ $t('subject_account.linked_hint') }}</p>
      <label class="check-row">
        <input v-model="deactivate" type="checkbox" />
        {{ $t('subject_account.deactivate_on_unlink') }}
      </label>
      <BaseInputError :message="error" />
      <div class="modal-actions">
        <button type="button" class="btn-secondary" :disabled="busy" @click="resetPassword">{{ $t('admin.reset_password') }}</button>
        <button type="button" class="btn-danger" :disabled="busy" @click="unlink">{{ $t('subject_account.unlink') }}</button>
      </div>
    </template>

    <form v-else @submit.prevent="submit">
      <p class="hint">{{ $t('subject_account.intro') }}</p>
      <fieldset class="mode-choice">
        <legend class="sr-only">{{ $t('subject_account.mode') }}</legend>
        <label class="check-row"><input v-model="mode" type="radio" value="new" /> {{ $t('subject_account.mode_new') }}</label>
        <label class="check-row"><input v-model="mode" type="radio" value="link" /> {{ $t('subject_account.mode_link') }}</label>
      </fieldset>

      <template v-if="mode === 'new'">
        <div class="form-group">
          <label for="subject-account-username">{{ $t('auth.username') }} *</label>
          <input id="subject-account-username" v-model="username" class="form-control" autocomplete="off" />
          <small class="hint">{{ $t('subject_account.username_hint') }}</small>
        </div>
        <div class="form-group">
          <label for="subject-account-email">{{ $t('mail.address') }}</label>
          <input id="subject-account-email" v-model="email" type="email" class="form-control" autocomplete="off" />
          <small class="hint">{{ $t('mail.address_hint') }}</small>
          <label v-if="email" class="check-row">
            <input v-model="notify" type="checkbox" />
            {{ $t('mail.notify_account') }}
          </label>
        </div>
      </template>
      <div v-else class="form-group">
        <label for="subject-account-user">{{ $t('subject_account.existing_account') }} *</label>
        <select id="subject-account-user" v-model="linkUser" class="form-control">
          <option :value="null">{{ $t('common.select') }}</option>
          <option v-for="u in linkableUsers" :key="u.id" :value="u.id">{{ userLabel(u) }}</option>
        </select>
        <small v-if="!linkableUsers.length" class="hint">{{ $t('subject_account.no_linkable') }}</small>
      </div>

      <BaseInputError :message="error" />
      <div class="modal-actions">
        <button type="button" class="btn-secondary" @click="close">{{ $t('actions.cancel') }}</button>
        <button type="submit" class="btn-primary" :disabled="busy || (mode === 'link' && !linkUser)">
          {{ mode === 'new' ? $t('subject_account.create') : $t('subject_account.link') }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import api, { apiErrorMessage } from '@/services/api'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import { useFormatters } from '@/composables/useFormatters'
import StartPasswordBox from '@/components/auth/StartPasswordBox.vue'

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  subject: { type: Object, default: null }
})
const emit = defineEmits(['close', 'changed'])
const { t } = useI18n()
const { formatDate } = useFormatters()

const mode = ref('new')
const username = ref('')
const linkUser = ref(null)
const users = ref([])
const deactivate = ref(true)
const error = ref('')
const busy = ref(false)
const issuedPassword = ref('')
const issuedUser = ref('')
const issuedMail = ref(null)
const email = ref('')
const notify = ref(true)
const current = ref(null)

const account = computed(() => (current.value || props.subject)?.account || null)
const linkableUsers = computed(() => users.value.filter(u => u.is_active && !u.is_admin && !u.subject))
const userLabel = (u) => {
  const name = `${u.first_name || ''} ${u.last_name || ''}`.trim()
  return name ? `${name} (${u.username})` : u.username
}

watch(() => props.isOpen, async (open) => {
  if (!open) return
  current.value = null
  mode.value = 'new'
  username.value = props.subject?.identifier || ''
  linkUser.value = null
  deactivate.value = true
  error.value = ''
  issuedPassword.value = ''
  issuedMail.value = null
  email.value = ''
  notify.value = true
  try {
    users.value = (await api.get('users/')).data
  } catch { users.value = [] }
})

const changed = (subject) => {
  current.value = subject
  emit('changed', subject)
}

const submit = async () => {
  error.value = ''
  busy.value = true
  try {
    const payload = mode.value === 'new'
      ? { mode: 'new', username: username.value.trim(), email: email.value.trim(), notify: !!email.value.trim() && notify.value }
      : { mode: 'link', user: linkUser.value }
    const res = await api.post(`subjects/${props.subject.id}/account/`, payload, { hideToast: true })
    changed(res.data.subject)
    if (res.data.initial_password) {
      issuedUser.value = res.data.subject.account?.username || payload.username
      issuedMail.value = res.data.mail || null
      issuedPassword.value = res.data.initial_password
    } else {
      close()
    }
  } catch (err) {
    error.value = apiErrorMessage(err, t('errors.save_failed'))
  } finally {
    busy.value = false
  }
}

const resetPassword = async () => {
  error.value = ''
  busy.value = true
  try {
    const res = await api.post(`users/${account.value.id}/reset-password/`, null, { hideToast: true })
    issuedUser.value = account.value.username
    issuedMail.value = res.data.mail || null
    issuedPassword.value = res.data.initial_password
  } catch (err) {
    error.value = apiErrorMessage(err, t('errors.save_failed'))
  } finally {
    busy.value = false
  }
}

const unlink = async () => {
  error.value = ''
  busy.value = true
  try {
    const res = await api.post(`subjects/${props.subject.id}/account/unlink/`, { deactivate: deactivate.value }, { hideToast: true })
    changed(res.data.subject)
    close()
  } catch (err) {
    error.value = apiErrorMessage(err, t('errors.save_failed'))
  } finally {
    busy.value = false
  }
}

const close = () => emit('close')
</script>

<style scoped>
.hint { display: block; font-size: var(--fs-xs); color: var(--text-muted); margin: 4px 0 var(--space-3); }
.account-facts { display: grid; grid-template-columns: max-content 1fr; gap: 6px var(--space-4); margin: 0 0 var(--space-3); }
.account-facts dt { color: var(--text-2); font-size: var(--fs-sm); }
.account-facts dd { margin: 0; }
.mode-choice { border: none; padding: 0; margin: 0 0 var(--space-3); }
.check-row { display: flex; align-items: center; gap: 8px; font-weight: normal; margin-bottom: 6px; cursor: pointer; }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
</style>
