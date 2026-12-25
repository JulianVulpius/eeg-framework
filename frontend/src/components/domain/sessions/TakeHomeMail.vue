<template>
  <div class="mail-box" data-testid="take-home-mail">
    <p v-if="identifiers.length" class="missing" data-testid="mail-missing">
      <strong>{{ $t('take_home.remind_missing') }}</strong> {{ identifiers.join(', ') }}
      <button type="button" class="btn-link" @click="copy(identifiers.join(', '), 'take_home.remind_copied')">
        {{ $t('take_home.remind_copy') }}
      </button>
    </p>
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
      <textarea id="mail-body" v-model="body" class="form-control" rows="14" maxlength="6000"></textarea>
    </div>
    <template v-if="!draft">
      <div class="line">
        <button type="button" class="btn-secondary btn-sm" data-testid="mail-copy" @click="copy(`${subject}\n\n${body}`, 'take_home.mail_copied')">
          {{ $t('take_home.mail_copy') }}
        </button>
        <a :href="link" class="btn-secondary btn-sm no-underline" data-testid="mail-open"><AppIcon name="mail" /> {{ $t('take_home.mail_open') }}</a>
      </div>
      <small class="hint-text">{{ $t(hint) }}</small>
    </template>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import DateInput from '@/components/ui/DateInput.vue'
import { useFormatters } from '@/composables/useFormatters'
import { useToast } from '@/composables/useToast'
import { copyText } from '@/utils/files/clipboard'
import { mailLink, mailTemplate } from '@/utils/participants/takeHome'
import { localDay } from '@/utils/dates'

const props = defineProps({
  study: { type: String, required: true },
  appointment: { type: Number, required: true },
  replyTo: { type: String, default: '' },
  many: { type: Boolean, default: false },
  kind: { type: String, default: 'first' },
  way: { type: String, default: 'file' },
  identifiers: { type: Array, default: () => [] },
  draft: { type: Boolean, default: false }
})
const emit = defineEmits(['change'])

const { t } = useI18n()
const { formatDay } = useFormatters()
const { showToast } = useToast()
const today = localDay()
const deadline = ref('')
const subject = ref('')
const body = ref('')

watch(() => [props.study, props.appointment, props.replyTo, props.kind, props.way, deadline.value], () => {
  const text = mailTemplate({
    study: props.study, n: props.appointment, reply: props.replyTo, kind: props.kind, way: props.way,
    deadline: deadline.value ? formatDay(deadline.value) : ''
  }, t)
  subject.value = text.subject
  body.value = text.body
}, { immediate: true })
watch([subject, body], () => emit('change', { subject: subject.value, body: body.value }), { immediate: true })

const link = computed(() => mailLink(subject.value, body.value))
const hint = computed(() => ({
  reminder: 'take_home.remind_hint', link: 'take_home.mail_link_hint', first: props.many ? 'take_home.mail_attach_many' : 'take_home.mail_attach'
})[props.kind])
const copy = async (text, done) => {
  const ok = await copyText(text)
  showToast(t(ok ? done : 'errors.save_failed'), ok ? 'success' : 'error')
}
</script>

<style scoped>
.mail-box { margin-top: var(--space-3); padding: var(--space-3) var(--space-4); border: 1px solid var(--border); border-radius: var(--radius);
  background: var(--surface); color: var(--text); }
.missing { margin: 0 0 var(--space-3); overflow-wrap: anywhere; }
.narrow { max-width: 14rem; }
.line { display: flex; gap: var(--space-2); flex-wrap: wrap; }
</style>
