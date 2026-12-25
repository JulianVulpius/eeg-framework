<template>
  <div class="form-group flex-2">
    <label :for="`src-addon-${step.id}`">{{ $t('builder.addons.which') }}</label>
    <select :id="`src-addon-${step.id}`" v-model="step.addon" class="form-control" data-testid="builder-source-addon">
      <option value="">{{ $t('actions.select') }}</option>
      <option v-for="entry in addons.sources.value" :key="entry.id" :value="String(entry.id)">{{ entry.name }}</option>
    </select>
  </div>
  <div class="full-width">
    <p v-if="!addons.sources.value.length" class="hint-text m-0" data-testid="builder-no-source-addon">
      {{ $t('builder.addons.none_source') }}
      <button type="button" class="btn-secondary btn-sm" @click="addons.install(example)">
        {{ $t('builder.addons.install_example', { name: addons.exampleName(example) }) }}
      </button>
      <router-link to="/sessions/analysis/builder#addons">{{ $t('builder.addons.manage') }}</router-link>
    </p>
    <template v-else-if="addon">
      <AddonSettingsForm v-model="step.settings" :manifest="addon.manifest" :idPrefix="`src-set-${step.id}`" />
      <div class="file-line">
        <label class="btn-primary file-button" :class="{ disabled: reading }">
          <AppIcon name="folderOpen" /> {{ $t(step.data ? 'builder.addons.read_again' : 'builder.addons.read') }}
          <input type="file" class="sr-only" multiple :accept="addon.manifest.accept || undefined" :disabled="reading"
                 data-testid="builder-files" @change="read" />
        </label>
        <button v-if="addons.isLabchart(step) && !step.data" type="button" class="btn-secondary" :disabled="reading"
                data-testid="builder-sample" @click="addons.readSample(step)">
          <AppIcon name="file" /> {{ $t('builder.addons.read_sample') }}
        </button>
        <span v-if="reading" class="hint-text">{{ $t('builder.addons.reading') }}</span>
        <span v-else-if="step.files?.length" class="hint-text" data-testid="builder-file-names">
          {{ $t('builder.addons.files', { names: step.files.map(file => file.name).join(', ') }) }}
        </span>
      </div>
      <p v-if="step.data && isChanged" class="hint-text warning-text m-0">{{ $t('builder.addons.settings_changed') }}</p>
      <p v-if="readError" class="error-text m-0" role="alert"><AppIcon name="alert" /> {{ texts.errorText(readError) }}</p>
    </template>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import AddonSettingsForm from '@/components/domain/addons/AddonSettingsForm.vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useBlock, useBuilder } from '@/composables/analysis/context'

const { addons, texts } = useBuilder()
const { step } = useBlock()
const { reading, readError } = addons
const addon = computed(() => addons.addonOf(step))
const example = computed(() => addons.missingExample(step))
const isChanged = computed(() => JSON.stringify(step.settings || {}) !== JSON.stringify(step.read_settings || {}))

const read = async (event) => {
  const files = [...(event.target.files || [])]
  event.target.value = ''
  await addons.readFiles(step, files)
}
</script>

<style scoped>
.file-line { display: flex; gap: var(--space-3); align-items: center; flex-wrap: wrap; margin-top: var(--space-3); }
.file-button { cursor: pointer; display: inline-flex; align-items: center; gap: var(--space-1); }
.file-button.disabled { opacity: 0.6; pointer-events: none; }
.file-button:focus-within { box-shadow: var(--focus-ring); }
</style>
