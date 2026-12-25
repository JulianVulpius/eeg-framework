<template>
  <section id="darstellung" class="card prefs-card" aria-labelledby="prefs-title" data-testid="preferences">
    <div class="prefs-head">
      <div>
        <h2 id="prefs-title" class="card-title">{{ $t('prefs.title') }}</h2>
        <p class="hint m-0">{{ $t('prefs.intro') }}</p>
        <p v-if="hasLabStandard" class="hint m-0 lab-hint" data-testid="prefs-lab-hint">{{ $t('prefs.lab_hint') }}</p>
      </div>
      <button type="button" class="btn-secondary btn-sm" :disabled="saving || isDefault" data-testid="prefs-reset" @click="reset">
        {{ $t('prefs.reset') }}
      </button>
    </div>

    <div class="prefs-grid">
      <fieldset class="pref-block">
        <legend>{{ $t('prefs.toast_position') }}</legend>
        <div class="screen-picker" role="radiogroup" :aria-label="$t('prefs.toast_position')">
          <span class="screen-bar" aria-hidden="true"></span>
          <button
            v-for="position in CHOICES.toast_position" :key="position" type="button" role="radio"
            class="spot" :class="[`spot-${position}`, { 'is-active': current.toast_position === position }]"
            :aria-checked="current.toast_position === position ? 'true' : 'false'"
            :aria-label="$t(`prefs.positions.${position}`)" :title="$t(`prefs.positions.${position}`)"
            :data-testid="`toast-position-${position}`"
            @click="choose('toast_position', position)"
          ><span class="spot-toast" aria-hidden="true"></span></button>
        </div>
        <p class="pref-value">{{ $t(`prefs.positions.${current.toast_position}`) }}</p>
      </fieldset>

      <div class="pref-column">
        <div class="pref-block">
          <span class="pref-label" id="pref-duration">{{ $t('prefs.toast_duration') }}</span>
          <div class="segmented" role="radiogroup" aria-labelledby="pref-duration">
            <button v-for="value in ['short', 'normal', 'long']" :key="value" type="button" role="radio"
                    :aria-checked="current.toast_duration === value ? 'true' : 'false'"
                    :class="{ 'is-active': current.toast_duration === value }" @click="choose('toast_duration', value)">
              {{ $t(`prefs.durations.${value}`) }}
            </button>
          </div>
        </div>
        <button type="button" class="btn-link sample-link" data-testid="prefs-sample" @click="sample">{{ $t('prefs.sample') }}</button>

        <div class="pref-block">
          <span class="pref-label" id="pref-font">{{ $t('prefs.font_scale') }}</span>
          <div class="segmented" role="radiogroup" aria-labelledby="pref-font">
            <button v-for="(value, index) in CHOICES.font_scale" :key="value" type="button" role="radio"
                    :aria-checked="current.font_scale === value ? 'true' : 'false'"
                    :class="{ 'is-active': current.font_scale === value }" :data-testid="`font-${value}`" @click="choose('font_scale', value)">
              <span class="font-sample" :style="{ fontSize: `${0.85 + index * 0.15}em` }" aria-hidden="true">Aa</span>
              {{ $t(`prefs.fonts.${value}`) }}
            </button>
          </div>
        </div>
        <div class="pref-block">
          <span class="pref-label" id="pref-ids">{{ $t('prefs.id_column') }}</span>
          <div class="segmented" role="radiogroup" aria-labelledby="pref-ids">
            <button v-for="value in CHOICES.id_column" :key="value" type="button" role="radio"
                    :aria-checked="current.id_column === value ? 'true' : 'false'"
                    :class="{ 'is-active': current.id_column === value }" :data-testid="`id-column-${value}`" @click="choose('id_column', value)">
              {{ $t(`prefs.id_columns.${value}`) }}
            </button>
          </div>
          <small class="hint">{{ $t('prefs.id_column_hint') }}</small>
        </div>
      </div>

      <div class="pref-column">
        <div class="pref-block">
          <span class="pref-label" id="pref-density">{{ $t('prefs.density') }}</span>
          <div class="segmented" role="radiogroup" aria-labelledby="pref-density">
            <button v-for="value in CHOICES.density" :key="value" type="button" role="radio"
                    :aria-checked="current.density === value ? 'true' : 'false'"
                    :class="{ 'is-active': current.density === value }" @click="choose('density', value)">
              {{ $t(`prefs.densities.${value}`) }}
            </button>
          </div>
          <small class="hint">{{ $t('prefs.density_hint') }}</small>
        </div>
        <div class="pref-block">
          <span class="pref-label" id="pref-motion">{{ $t('prefs.motion') }}</span>
          <div class="segmented" role="radiogroup" aria-labelledby="pref-motion">
            <button v-for="value in CHOICES.motion" :key="value" type="button" role="radio"
                    :aria-checked="current.motion === value ? 'true' : 'false'"
                    :class="{ 'is-active': current.motion === value }" @click="choose('motion', value)">
              {{ $t(`prefs.motions.${value}`) }}
            </button>
          </div>
        </div>
        <p class="hint m-0">{{ $t('prefs.theme_hint') }}</p>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useAuth } from '@/composables/useAuth'
import { useToast } from '@/composables/useToast'
import { DEFAULT_PREFERENCES, PREFERENCE_CHOICES as CHOICES, differsFromDefaults } from '@/utils/accounts/preferences'

const { t } = useI18n()
const auth = useAuth()
const { showToast } = useToast()
const saving = ref(false)
const current = computed(() => auth.preferences.value)
const lab = computed(() => auth.labPreferences.value)
const hasLabStandard = computed(() => differsFromDefaults(lab.value))
const isDefault = computed(() => Object.keys(DEFAULT_PREFERENCES).every(key => current.value[key] === lab.value[key]))

const save = async (changes, message) => {
  saving.value = true
  try {
    await auth.savePreferences(changes)
    showToast(message || t('prefs.saved'), 'success')
  } catch {
    showToast(t('errors.save_failed'), 'error')
  } finally {
    saving.value = false
  }
}
const choose = (key, value) => {
  if (current.value[key] === value) return
  save({ [key]: value })
}
const reset = () => save({ ...lab.value }, t('prefs.reset_done'))
const sample = () => showToast(t('prefs.sample_text'), 'info')
</script>

<style scoped>
.prefs-card { grid-column: 1 / -1; }
.prefs-head { display: flex; justify-content: space-between; align-items: flex-start; gap: var(--space-3); margin-bottom: var(--space-4);
  padding-bottom: var(--space-3); border-bottom: 1px solid var(--border); }
.prefs-head .card-title { margin-bottom: var(--space-1); padding-bottom: 0 !important; border-bottom: none !important; }
.prefs-grid { display: grid; grid-template-columns: minmax(220px, 260px) 1fr 1fr; gap: var(--space-6); align-items: start; }
@media (max-width: 900px) { .prefs-grid { grid-template-columns: 1fr; } }
.pref-column { display: flex; flex-direction: column; gap: var(--space-4); }
.pref-block { border: none; margin: 0; padding: 0; min-width: 0; display: flex; flex-direction: column; gap: var(--space-2); }
.pref-block legend, .pref-label { font-size: var(--fs-sm); font-weight: var(--fw-semibold); color: var(--text-2); padding: 0;
  margin-bottom: var(--space-2); }
.pref-value { margin: 0; font-size: var(--fs-sm); color: var(--text-muted); }

.screen-picker {
  position: relative; aspect-ratio: 16 / 10; width: 100%;
  border: 2px solid var(--border-strong); border-radius: var(--radius-lg); background: var(--surface-2); overflow: hidden;
}
.screen-bar { position: absolute; inset: 0 0 auto 0; height: 14%; background: var(--surface-3); border-bottom: 1px solid var(--border); }
.spot {
  position: absolute; width: 36%; height: 22%; padding: 0; border: 2px dashed transparent; border-radius: var(--radius);
  background: transparent; cursor: pointer; display: flex; align-items: center; justify-content: center;
}
.spot:hover .spot-toast, .spot:focus-visible .spot-toast { background: var(--accent-border); }
.spot:focus-visible { outline: none; border-color: var(--accent); }
.spot-toast { width: 86%; height: 62%; border-radius: 4px; background: var(--border); transition: background-color var(--transition); }
.spot.is-active .spot-toast { background: var(--accent); box-shadow: 0 2px 6px rgba(37, 99, 235, 0.35); }
.spot-top-left { top: 18%; left: 3%; }
.spot-top-center { top: 18%; left: 32%; }
.spot-top-right { top: 18%; right: 3%; }
.spot-bottom-left { bottom: 4%; left: 3%; }
.spot-bottom-center { bottom: 4%; left: 32%; }
.spot-bottom-right { bottom: 4%; right: 3%; }

.segmented { display: inline-flex; flex-wrap: wrap; border: 1px solid var(--border-strong); border-radius: var(--radius); overflow: hidden;
  align-self: flex-start; }
.segmented button {
  display: inline-flex; align-items: center; gap: 6px; min-height: var(--control-height); padding: 0 var(--space-3);
  border: none; border-right: 1px solid var(--border); background: var(--surface); color: var(--text-2); cursor: pointer; font: inherit;
}
.segmented button:last-child { border-right: none; }
.segmented button:hover { background: var(--surface-3); }
.segmented button.is-active { background: var(--accent-subtle); color: var(--accent-text); font-weight: var(--fw-semibold);
  box-shadow: inset 0 -2px 0 var(--accent); }
.segmented button:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; }
.font-sample { font-weight: var(--fw-semibold); line-height: 1; }
.sample-link { align-self: flex-start; margin-top: calc(-1 * var(--space-2)); }
.btn-link { background: none; border: none; color: var(--accent-text); text-decoration: underline; cursor: pointer; padding: 0;
  font-size: var(--fs-sm); }
</style>
