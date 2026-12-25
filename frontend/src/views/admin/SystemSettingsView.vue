<template>
  <div class="system-settings">
    <h1 class="page-title">{{ $t('nav.settings') }}</h1>
    <p class="page-lead">{{ $t('settings.page_hint') }}</p>

    <p v-if="loading" class="loading-state">{{ $t('common.loading') }}</p>

    <form v-else-if="form" class="settings-grid" novalidate @submit.prevent="save">
      <section class="card block" aria-labelledby="settings-login">
        <h2 id="settings-login" class="block-title">{{ $t('settings.login_title') }}</h2>
        <div v-for="field in LOGIN_FIELDS" :key="field" class="form-group">
          <label :for="`settings-${field}`">{{ $t(`settings.${field}`) }}</label>
          <input
            :id="`settings-${field}`" v-model.number="form[field]" type="number" class="form-control narrow"
            :min="RANGES[field][0]" :max="RANGES[field][1]" step="1" :disabled="!canEdit"
            :aria-invalid="errors[field] ? 'true' : null" :aria-describedby="`settings-${field}-hint`"
          />
          <small :id="`settings-${field}-hint`" class="hint-text">
            {{ $t(`settings.${field}_hint`, { min: RANGES[field][0], max: RANGES[field][1] }) }}
          </small>
          <BaseInputError :message="errors[field]" />
        </div>
      </section>

      <section class="card block" aria-labelledby="settings-security" data-testid="settings-security" data-tour="settings-security">
        <h2 id="settings-security" class="block-title">{{ $t('settings.security_title') }}</h2>
        <p class="hint-text security-intro">{{ $t('settings.security_hint') }}</p>
        <div v-for="field in RULE_NUMBERS" :key="field" class="form-group">
          <label :for="`settings-${field}`">{{ $t(`settings.${field}`) }}</label>
          <input
            :id="`settings-${field}`" v-model.number="form[field]" type="number" class="form-control narrow"
            :min="RANGES[field][0]" :max="RANGES[field][1]" step="1" :disabled="!canEdit"
            :aria-invalid="errors[field] ? 'true' : null" :aria-describedby="`settings-${field}-hint`"
          />
          <small :id="`settings-${field}-hint`" class="hint-text">
            {{ $t(`settings.${field}_hint`, { min: RANGES[field][0], max: RANGES[field][1] }) }}
          </small>
          <BaseInputError :message="errors[field]" />
        </div>
        <label v-for="field in RULE_SWITCHES" :key="field" class="checkbox-option" :for="`settings-${field}`">
          <input :id="`settings-${field}`" v-model="form[field]" type="checkbox" :disabled="!canEdit" />
          <span>{{ $t(`settings.${field}`) }}</span>
        </label>
        <p class="security-example" data-testid="security-example">
          {{ $t('settings.security_example') }} <code>{{ examplePassword }}</code>
        </p>
      </section>

      <section v-if="access" class="card block" aria-labelledby="settings-access" data-testid="settings-access">
        <h2 id="settings-access" class="block-title">{{ $t('settings.access_title') }}</h2>
        <p class="hint-text">{{ $t('settings.access_hint') }}</p>
        <div class="form-group">
          <label for="settings-lab-networks">{{ $t('settings.lab_networks') }}</label>
          <input
            id="settings-lab-networks" v-model="networksText" class="form-control" :disabled="!canEdit" spellcheck="false"
            :placeholder="access.suggested[0] || '192.168.1.0/24'" :aria-invalid="errors.lab_networks ? 'true' : null"
            aria-describedby="settings-lab-networks-hint"
          />
          <small id="settings-lab-networks-hint" class="hint-text">{{ $t('settings.lab_networks_hint') }}
            <button v-if="canEdit && access.suggested.length && !networksText.trim()" type="button" class="btn-link"
                    @click="networksText = access.suggested.join(', ')">
              {{ $t('settings.lab_networks_use', { networks: access.suggested.join(', ') }) }}
            </button>
          </small>
          <BaseInputError :message="errors.lab_networks" />
        </div>
        <label class="checkbox-option" for="settings-entrance">
          <input id="settings-entrance" v-model="form.participant_entrance" type="checkbox" :disabled="!canEdit" />
          <span>
            {{ $t('settings.participant_entrance') }}
            <small class="hint-text">{{ $t('settings.participant_entrance_hint', { port: access.port }) }}</small>
            <small v-if="form.participant_entrance && !access.open" class="hint-text warning-text" data-testid="entrance-restart">
              {{ $t(access.lan ? 'settings.participant_entrance_restart' : 'settings.participant_entrance_lan') }}
            </small>
          </span>
        </label>
        <div class="form-group invitation-address">
          <label for="settings-invitation-address">{{ $t('settings.invitation_address') }}</label>
          <input
            id="settings-invitation-address" v-model.trim="form.invitation_address" class="form-control" :disabled="!canEdit" spellcheck="false"
            :placeholder="access.address_used || 'http://192.168.1.10:8002'" :aria-invalid="errors.invitation_address ? 'true' : null"
            aria-describedby="settings-invitation-address-hint"
          />
          <small id="settings-invitation-address-hint" class="hint-text">
            {{ access.address_used ? $t('settings.invitation_address_used', { address: access.address_used })
              : $t('settings.invitation_address_none') }}
          </small>
          <BaseInputError :message="errors.invitation_address" />
        </div>
      </section>

      <section class="card block" aria-labelledby="settings-display" data-testid="settings-display">
        <h2 id="settings-display" class="block-title">{{ $t('settings.display_title') }}</h2>
        <p class="hint-text">{{ $t('settings.display_hint') }}</p>
        <div v-for="(values, key) in PREFERENCE_CHOICES" :key="key" class="form-group">
          <label :for="`settings-display-${key}`">{{ $t(`prefs.${key}`) }}</label>
          <select
            :id="`settings-display-${key}`" class="form-control narrow" :value="labValue(key)" :disabled="!canEdit"
            :data-testid="`display-${key}`" @change="setLabValue(key, $event.target.value)"
          >
            <option v-for="value in values" :key="value" :value="value">{{ $t(`prefs.${PREFERENCE_VALUE_LABELS[key]}.${value}`) }}</option>
          </select>
        </div>
        <BaseInputError :message="errors.display_defaults" />
      </section>

      <div class="form-footer">
        <span v-if="data.changed_at" class="hint m-0">
          {{ $t('settings.changed', { date: formatDate(data.changed_at), name: data.changed_by_name || '-' }) }}
        </span>
      </div>
    </form>
    <SaveBar :dirty="dirty" :saving="saving" @save="save" @reset="reset" />
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import SaveBar from '@/components/ui/SaveBar.vue'
import { useFormatters } from '@/composables/useFormatters'
import { useSystemSettings } from '@/composables/useSystemSettings'
import { RANGES } from '@/utils/systemSettings'
import { DEFAULT_PREFERENCES, PREFERENCE_CHOICES, PREFERENCE_VALUE_LABELS, standardWith } from '@/utils/preferences'

const LOGIN_FIELDS = ['idle_logout_minutes', 'max_failed_logins', 'lock_minutes']
const RULE_NUMBERS = ['password_min_length', 'username_min_length']
const RULE_SWITCHES = ['password_require_digit', 'password_require_mixed_case', 'password_require_special']

const { formatDate } = useFormatters()
const { data, form, errors, canEdit, loading, saving, dirty, save, reset } = useSystemSettings([
  ...LOGIN_FIELDS, ...RULE_NUMBERS, ...RULE_SWITCHES, 'display_defaults', 'lab_networks', 'participant_entrance', 'invitation_address'
])

const access = computed(() => data.value?.access || null)
const networksText = ref('')
const networksOf = (text) => text.split(/[\s,;]+/).filter(Boolean)
watch(networksText, (text) => { form.value.lab_networks = networksOf(text) })
watch(() => form.value?.lab_networks, (list) => {
  const wanted = (list || []).join(', ')
  if (networksOf(networksText.value).join(', ') !== wanted) networksText.value = wanted
})

const labValue = (key) => (form.value?.display_defaults || {})[key] || DEFAULT_PREFERENCES[key]
const setLabValue = (key, value) => { form.value.display_defaults = standardWith(form.value.display_defaults, key, value) }

const examplePassword = computed(() => {
  const f = form.value || {}
  let text = 'laborEEG'
  if (f.password_require_mixed_case) text = 'LaborEEG'
  if (f.password_require_digit) text += '24'
  if (f.password_require_special) text += '!'
  while (text.length < (Number(f.password_min_length) || 8)) text += 'x'
  return text
})
</script>

<style scoped>
.settings-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: var(--space-5); }
.block { padding: var(--space-5); margin: 0; }
.security-intro { margin: 0 0 var(--space-3); }
.security-example { margin: var(--space-3) 0 0; font-size: var(--fs-sm); color: var(--text-muted); }
.narrow { max-width: 160px; }
.form-footer { grid-column: 1 / -1; }
.checkbox-option input { margin-top: 4px; }
.invitation-address { margin-top: var(--space-4); }
</style>
