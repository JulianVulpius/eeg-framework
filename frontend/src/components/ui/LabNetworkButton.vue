<template>
  <button
    v-if="shown" type="button" :class="variant === 'menu' ? 'btn-link lab-network-link' : 'btn-secondary btn-sm lab-network-button'"
    :data-testid="variant === 'menu' ? 'menu-lab-network' : 'lab-network-button'"
    :title="$t('lab_network.button_title')" :aria-label="$t('lab_network.button')" @click="open = true"
  >
    <svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true">
      <path d="M2 9a15 15 0 0 1 20 0M5.5 12.5a10 10 0 0 1 13 0M9 16a5 5 0 0 1 6 0" />
      <circle cx="12" cy="19.5" r="1.3" />
    </svg>
    <span class="label">{{ $t('lab_network.button') }}</span>
  </button>
  <BaseModal :is-open="open" :title="$t('lab_network.title')" :confirm-discard="false" custom-class="lab-network-modal" @close="open = false">
    <p>{{ $t('lab_network.intro') }}</p>
    <ul v-if="links.length" class="lab-network-links" data-testid="lab-network-links">
      <li v-for="link in links" :key="link">
        <span class="qr" aria-hidden="true" v-html="qrSvg(link, { scale: 4, margin: 2 })"></span>
        <span class="address">
          <code data-testid="lab-network-address">{{ link }}</code>
          <button type="button" class="btn-link" @click="copy(link)">{{ $t('lab_network.copy') }}</button>
        </span>
      </li>
    </ul>
    <p v-else class="hint warning-text" data-testid="lab-network-none">{{ $t('lab_network.no_address') }}</p>
    <p v-if="participants.length" class="hint" data-testid="lab-network-participants">
      {{ $t('lab_network.participants') }} <code v-for="link in participants" :key="link">{{ link }}</code>
    </p>
    <p class="hint">{{ $t('lab_network.keep_open') }}</p>
    <p class="hint m-0">{{ $t('lab_network.firewall') }}</p>
    <template #actions>
      <button type="button" class="btn-primary" @click="open = false">{{ $t('actions.close') }}</button>
    </template>
  </BaseModal>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import BaseModal from '@/components/ui/BaseModal.vue'
import { useAuth } from '@/composables/useAuth'
import { useToast } from '@/composables/useToast'
import { copyText } from '@/utils/files/clipboard'
import { qrSvg } from '@/utils/files/qrcode'
import { labNetworkLinks, labNetworkOn } from '@/utils/system/support'

defineProps({ variant: { type: String, default: 'header' } })

const auth = useAuth()
const { t } = useI18n()
const { showToast } = useToast()
const open = ref(false)

const shown = computed(() => labNetworkOn(auth.user.value) && !auth.kioskSession.value && !auth.isSubjectOnly.value)
const links = computed(() => labNetworkLinks(auth.user.value))
const participants = computed(() => auth.user.value?.lab_network?.participants || [])

const copy = async (link) => {
  if (await copyText(link)) showToast(t('lab_network.copied'), 'success')
  else showToast(link, 'info')
}
</script>

<style scoped>
.lab-network-button { display: inline-flex; align-items: center; gap: var(--space-1); white-space: nowrap; }
.lab-network-button svg { fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; }
.lab-network-button svg circle { fill: currentColor; stroke: none; }
.lab-network-links { list-style: none; padding: 0; margin: var(--space-3) 0; display: grid; gap: var(--space-3); }
.lab-network-links li { display: flex; align-items: center; gap: var(--space-3); flex-wrap: wrap; }
.qr { display: inline-flex; padding: var(--space-1); background: #fff; border-radius: var(--radius-sm, 4px); border: 1px solid var(--border); }
.address { display: flex; flex-direction: column; gap: var(--space-1); min-width: 0; }
.address code { font-size: 1.05rem; word-break: break-all; }
.lab-network-link { display: inline-flex; align-items: center; gap: var(--space-1); }
.lab-network-link svg { fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; }
.lab-network-link svg circle { fill: currentColor; stroke: none; }
@media (max-width: 1180px) {
  .lab-network-button .label { display: none; }
  .lab-network-button { padding-inline: var(--space-2); }
}
@media (max-width: 1023px) {
  .lab-network-button { display: none; }
}
</style>
