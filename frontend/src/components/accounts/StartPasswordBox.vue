<template>
  <div class="start-password">
    <p>{{ $t('admin.start_password_text', { user: username }) }}</p>
    <div class="password-box">
      <code>{{ password }}</code>
      <button type="button" class="btn-secondary" @click="copyPassword">{{ copied ? $t('admin.copied') : $t('admin.copy') }}</button>
    </div>
    <p class="hint">{{ $t('admin.start_password_once') }}</p>

    <div class="sheet-row">
      <button type="button" class="btn-secondary" @click="printSheet"><AppIcon name="printer" /> {{ $t('access_sheet.print') }}</button>
      <small class="hint">{{ $t('access_sheet.print_hint') }}</small>
    </div>
    <p v-if="localOnly" class="warning-note"><AppIcon name="alert" /> {{ $t('access_sheet.local_warning', { url: appUrl }) }}</p>
    <p v-if="popupBlocked" class="warning-note">{{ $t('access_sheet.popup_blocked') }}</p>
    <p v-if="mail" class="mail-note" :class="`mail-${mail.status}`"><AppIcon name="mail" /> {{ mailStatusText(mail, t) }}</p>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import { useAuth } from '@/composables/useAuth'
import { isLocalUrl, loginUrl, printAccessSheet } from '@/utils/files/accessSheet'
import { mailStatusText } from '@/utils/system/mail'
import { useFormatters } from '@/composables/useFormatters'

const props = defineProps({
  username: { type: String, required: true },
  password: { type: String, required: true },
  who: { type: String, default: '' },
  isSubject: { type: Boolean, default: false },
  mail: { type: Object, default: null }
})

const { t, locale } = useI18n()
const { formatDay } = useFormatters()
const auth = useAuth()
const copied = ref(false)
const popupBlocked = ref(false)

watch(() => props.password, () => { copied.value = false; popupBlocked.value = false })

const appUrl = computed(() => auth.user.value?.app_url || window.location.origin)
const localOnly = computed(() => isLocalUrl(appUrl.value))

const copyPassword = async () => {
  try {
    await navigator.clipboard.writeText(props.password)
    copied.value = true
  } catch {}
}

const printSheet = () => {
  const url = loginUrl(appUrl.value, props.username)
  const steps = [t('access_sheet.step_open'), t('access_sheet.step_login'), t('access_sheet.step_password')]
  if (props.isSubject) steps.push(t('access_sheet.step_my_data'))
  const texts = {
    title: t('access_sheet.title'),
    who: props.who || props.username,
    username: t('auth.username'),
    password: t('access_sheet.start_password'),
    address: t('access_sheet.address'),
    steps,
    note: t('access_sheet.note'),
    issued: t('access_sheet.issued', { date: formatDay(new Date()) })
  }
  popupBlocked.value = !printAccessSheet({ username: props.username, password: props.password, url }, texts, locale.value)
}
</script>

<style scoped>
.hint { font-size: var(--fs-xs); color: var(--text-muted); margin: 4px 0 var(--space-3); }
.password-box { display: flex; align-items: center; gap: var(--space-3); background: var(--surface-2); padding: 12px; border-radius: var(--radius);
  margin: var(--space-3) 0; }
.password-box code { font-size: var(--fs-lg); letter-spacing: 0.08em; flex: 1; user-select: all; }
.sheet-row { display: flex; align-items: center; gap: var(--space-3); flex-wrap: wrap; }
.sheet-row .hint { margin: 0; }
.warning-note { color: var(--warning-text); background: var(--warning-subtle); padding: 6px 10px; border-radius: var(--radius);
  font-size: var(--fs-sm); margin: var(--space-3) 0 0; }
.mail-note { font-size: var(--fs-sm); margin: var(--space-3) 0 0; color: var(--text-2); }
.mail-note.mail-failed { color: var(--danger-text); }
.mail-note.mail-no_address, .mail-note.mail-disabled { color: var(--warning-text); }
</style>
