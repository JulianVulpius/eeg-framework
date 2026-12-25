<template>
  <BaseModal :isOpen="isOpen" :title="$t('builder.palette_title')" :confirmDiscard="false" customClass="builder-palette-dialog"
             @close="$emit('close')">
    <div class="palette" role="group" :aria-label="$t('builder.palette_title')" data-testid="builder-palette">
      <div class="palette-grid">
        <button v-for="type in BLOCK_TYPES" :key="type" type="button" class="palette-item" :data-block="type" @click="$emit('add', type)">
          <span class="palette-icon" aria-hidden="true"><AppIcon :name="BLOCK_ICONS[type]" :size="18" /></span>
          <span class="palette-title">{{ $t(`builder.blocks.${type}.title`) }}</span>
          <span class="palette-desc">{{ $t(`builder.blocks.${type}.desc`) }}</span>
        </button>
        <button v-for="addon in addons.steps.value" :key="`addon-${addon.id}`" type="button" class="palette-item is-addon" data-block="addon"
                :data-addon="addon.id" :data-addon-name="addon.name" @click="$emit('add', 'addon', { addon: String(addon.id) })">
          <span class="palette-icon" aria-hidden="true"><AppIcon :name="BLOCK_ICONS.addon" :size="18" /></span>
          <span class="palette-title">{{ addon.name }}</span>
          <span class="palette-desc">{{ addon.description || $t('builder.blocks.addon.desc') }}</span>
        </button>
      </div>
      <p class="hint-text m-0">
        {{ $t('builder.addons.palette_hint') }}
        <router-link to="/sessions/analysis/builder#addons">{{ $t('builder.addons.manage') }}</router-link>
      </p>
    </div>
  </BaseModal>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import { useBuilder } from '@/composables/builder/context'
import { BLOCK_ICONS, BLOCK_TYPES } from '@/utils/analysisBuilder'

defineProps({ isOpen: { type: Boolean, required: true } })
defineEmits(['close', 'add'])
const { addons } = useBuilder()
</script>

<style scoped>
.palette { display: flex; flex-direction: column; gap: var(--space-3); }
.palette-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr)); gap: var(--space-2); }
.palette-item { display: flex; flex-direction: column; gap: var(--space-1); text-align: left; padding: var(--space-3);
  border: 1px solid var(--border);
  border-radius: var(--radius); background: var(--surface); cursor: pointer; color: var(--text); }
.palette-item:hover, .palette-item:focus-visible { border-color: var(--accent); background: var(--accent-subtle); }
.palette-icon { display: inline-flex; color: var(--accent-text); }
.palette-title { font-weight: var(--fw-semibold); }
.palette-desc { font-size: var(--fs-sm); color: var(--text-muted); }
.palette-item.is-addon { border-style: dashed; }
</style>
<style>
.builder-palette-dialog { width: min(900px, calc(100vw - 32px)); max-width: none; }
</style>
