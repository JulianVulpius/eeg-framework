<template>
  <section class="card support-card" aria-labelledby="settings-support" data-testid="support-card">
    <h2 id="settings-support" class="block-title">{{ $t('support.title') }}</h2>
    <div class="support-grid">
      <div>
        <h3 class="support-subtitle">{{ $t('support.help_package_title') }}</h3>
        <p class="hint">{{ $t('support.help_package_text') }}</p>
        <button type="button" class="btn-secondary btn-sm" data-testid="help-package-download" :disabled="helpPackage.busy.value"
                @click="helpPackage.download">
          <AppIcon v-if="!helpPackage.busy.value" name="download" />
          {{ helpPackage.busy.value ? $t('support.help_package_busy') : $t('support.help_package_button') }}
        </button>
        <p class="hint m-0">{{ $t('support.help_package_fallback') }}</p>
      </div>
      <div>
        <h3 class="support-subtitle">{{ $t('support.demo_title') }}</h3>
        <p class="hint">{{ $t('support.demo_text', { name: demo.name || 'Emotionsstudie 2026' }) }}</p>
        <p v-if="demo.loaded" class="m-0" role="status" data-testid="demo-state">
          {{ demo.exists ? $t('support.demo_exists', { name: demo.name }) : $t('support.demo_none') }}
        </p>
        <div class="support-actions">
          <button v-if="demo.loaded && !demo.exists" type="button" class="btn-secondary btn-sm" data-testid="demo-create"
                  :disabled="!canEdit || demo.busy" @click="ask('create')">{{ $t('support.demo_create') }}</button>
          <template v-if="demo.exists">
            <button type="button" class="btn-secondary btn-sm" data-testid="demo-reset" :disabled="!canEdit || demo.busy"
                    @click="ask('reset')">{{ $t('support.demo_reset') }}</button>
            <button type="button" class="btn-danger btn-sm" data-testid="demo-delete" :disabled="!canEdit || demo.busy"
                    @click="ask('delete')">{{ $t('support.demo_delete') }}</button>
          </template>
          <span v-if="demo.busy" class="hint m-0" role="status">{{ $t('support.demo_busy') }}</span>
        </div>
        <p v-if="!canEdit" class="hint m-0">{{ $t('support.demo_no_right') }}</p>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, reactive } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import api, { failureText } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useHelpPackage } from '@/composables/help/useHelpPackage'
import { useToast } from '@/composables/useToast'
import { DEMO_ACTIONS } from '@/utils/system/support'

const { t } = useI18n()
const auth = useAuth()
const { requireConfirmation } = useGlobalModal()
const { showToast } = useToast()
const helpPackage = useHelpPackage()

const canEdit = computed(() => auth.can('settings', 'edit'))
const demo = reactive({ loaded: false, exists: false, name: '', busy: false })

const load = async () => {
  try {
    const { data } = await api.get('admin/demo-data/', { hideToast: true })
    Object.assign(demo, { loaded: true, exists: data.exists, name: data.name })
  } catch {
    demo.loaded = false
  }
}

const run = async (action) => {
  demo.busy = true
  try {
    const { data } = await api.post('admin/demo-data/', { action }, { hideToast: true, silentErrors: true, timeout: 180000 })
    Object.assign(demo, { exists: data.exists, name: data.name })
    showToast(t(`support.demo_done_${action}`, { name: data.name }), action === 'delete' ? 'deleted' : 'success')
  } catch (error) {
    showToast(failureText(error, t('support.demo_failed')), 'error')
    await load()
  } finally {
    demo.busy = false
  }
}

const ask = (action) => {
  if (!DEMO_ACTIONS.includes(action)) return
  requireConfirmation(() => run(action), {
    title: t(`support.demo_confirm_${action}_title`),
    message: t(`support.demo_confirm_${action}`, { name: demo.name }),
    confirmLabel: t(`support.demo_${action}`)
  })
}

onMounted(load)
</script>

<style scoped>
.support-card { grid-column: 1 / -1; padding: var(--space-5); margin: 0; }
.support-card .block-title { font-size: var(--fs-lg); margin: 0 0 var(--space-3); }
.support-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: var(--space-5); }
.support-subtitle { font-size: var(--fs-base); margin: 0 0 var(--space-2); }
.support-actions { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2); margin: var(--space-2) 0; }
</style>
