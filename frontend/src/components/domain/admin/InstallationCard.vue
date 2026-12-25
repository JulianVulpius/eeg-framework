<template>
  <section v-if="installation" class="card" aria-labelledby="settings-installation" data-testid="installation">
    <h2 id="settings-installation" class="block-title">{{ $t('settings.installation_title') }}</h2>
    <dl class="installation">
      <dt>{{ $t('settings.installation_version') }}</dt>
      <dd><strong data-testid="installation-version">{{ installation.version || '?' }}</strong></dd>
      <dt>{{ $t('settings.installation_kind') }}</dt>
      <dd>{{ $t(installation.installed ? 'settings.installation_kind_installed' : 'settings.installation_kind_project') }}</dd>
      <dt>{{ $t('settings.installation_program') }}</dt>
      <dd><code>{{ installation.program_folder }}</code></dd>
      <dt>{{ $t('settings.installation_data') }}</dt>
      <dd v-if="installation.data_folder"><code>{{ installation.data_folder }}</code></dd>
      <dd v-else>{{ $t('settings.installation_data_project', { database: installation.database }) }}</dd>
    </dl>
    <p class="hint m-0">
      <IconText :text="$t(installation.installed ? 'settings.installation_update_hint' : 'settings.installation_help_project')" />
    </p>
  </section>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import IconText from '@/components/ui/IconText.vue'
import api from '@/services/api'

const installation = ref(null)
onMounted(async () => {
  try {
    installation.value = (await api.get('admin/settings/', { hideToast: true, silentErrors: true })).data.installation || null
  } catch {}
})
</script>

<style scoped>
.installation { display: grid; grid-template-columns: max-content 1fr; gap: var(--space-1) var(--space-4); margin: var(--space-3) 0; }
.installation dt { color: var(--text-muted); }
.installation dd { margin: 0; overflow-wrap: anywhere; }
</style>
