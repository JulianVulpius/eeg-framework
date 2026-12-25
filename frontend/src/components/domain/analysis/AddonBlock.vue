<template>
  <div class="step-body">
    <p v-if="!addon" class="hint-text m-0">{{ $t('builder.errors.addon_missing') }}</p>
    <AddonSettingsForm v-else v-model="step.settings" :manifest="addon.manifest" :columns="columns" :idPrefix="`addon-set-${step.id}`" />
    <div v-if="result.tables?.length > 1" class="form-group addon-table">
      <label :for="`addon-table-${step.id}`">{{ $t('builder.recording.table') }}</label>
      <select :id="`addon-table-${step.id}`" v-model="step.table" class="form-control">
        <option v-for="(name, number) in result.tables" :key="name" :value="name">
          {{ name || $t('builder.recording.main_table', { n: number + 1 }) }}
        </option>
      </select>
    </div>
    <PythonPackCard v-if="result.error?.code === 'python_missing'" @ready="addons.forget" />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import AddonSettingsForm from '@/components/domain/addons/AddonSettingsForm.vue'
import PythonPackCard from '@/components/domain/addons/PythonPackCard.vue'
import { useBlock, useBuilder } from '@/composables/analysis/context'

const { addons } = useBuilder()
const { step, columns, result } = useBlock()
const addon = computed(() => addons.addonOf(step))
</script>

<style scoped>
.addon-table { max-width: 24rem; margin: var(--space-3) 0 0; }
</style>
