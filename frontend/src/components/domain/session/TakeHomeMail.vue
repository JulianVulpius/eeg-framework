<template>
  <div class="mail-box" data-testid="take-home-mail">
    <div class="form-group">
      <label for="mail-deadline">{{ $t('take_home.mail_deadline') }}</label>
      <DateInput id="mail-deadline" v-model="deadline" class="narrow" :min="today" />
    </div>
    <div class="form-group">
      <label for="mail-subject">{{ $t('take_home.mail_subject') }}</label>
      <input id="mail-subject" v-model="subject" class="form-control" maxlength="200" />
    </div>
    <div class="form-group">
      <label for="mail-body">{{ $t('take_home.mail_text') }}</label>
      <textarea id="mail-body" v-model="body" class="form-control" rows="14"></textarea>
    </div>
    <div class="line">
      <button type="button" class="btn-secondary btn-sm" data-testid="mail-copy" @click="copy">{{ $t('take_home.mail_copy') }}</button>
      <a :href="link" class="btn-secondary btn-sm no-underline" data-testid="mail-open"><AppIcon name="mail" /> {{ $t('take_home.mail_open') }}</a>
    </div>
    <small class="hint-text">{{ $t(many ? 'take_home.mail_attach_many' : 'take_home.mail_attach') }}</small>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import DateInput from '@/components/ui/DateInput.vue'
import { useFormatters } from '@/composables/useFormatters'
import { useToast } from '@/composables/useToast'
import { copyText } from '@/utils/clipboard'
import { mailLink, mailTemplate } from '@/utils/takeHome'
import { localDay } from '@/utils/dates'

const props = defineProps({
  study: { type: String, required: true },
  appointment: { type: Number, required: true },
  replyTo: { type: String, default: '' },
  many: { type: Boolean, default: false }
})

const { t } = useI18n()
const { formatDay } = useFormatters()
const { showToast } = useToast()
const today = localDay()
const deadline = ref('')
const subject = ref('')
const body = ref('')

watch(() => [props.study, props.appointment, props.replyTo, deadline.value], () => {
  const text = mailTemplate({ study: props.study, n: props.appointment, reply: props.replyTo, deadline: deadline.value ? formatDay(deadline.value) : '' }, t)
  subject.value = text.subject
  body.value = text.body
}, { immediate: true })

const link = computed(() => mailLink(subject.value, body.value))
const copy = async () => {
  const ok = await copyText(`${subject.value}\n\n${body.value}`)
  showToast(t(ok ? 'take_home.mail_copied' : 'errors.save_failed'), ok ? 'success' : 'error')
}
</script>

<style scoped>
.mail-box { margin-top: var(--space-3); padding: var(--space-3) var(--space-4); border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface); color: var(--text); }
.narrow { max-width: 14rem; }
.line { display: flex; gap: var(--space-2); flex-wrap: wrap; }
</style>
