<template>
  <div v-if="list.total.value || list.filtered.value || $slots.default" class="list-bar" role="search">
    <span class="list-search">
      <AppIcon name="search" :size="16" />
      <input :value="list.text.value" type="text" class="form-control" :placeholder="placeholder || $t('list.search')"
             :aria-label="placeholder || $t('list.search')" data-testid="list-search" @input="list.search($event.target.value)"
             @keydown.esc="list.search('')" />
      <button v-if="list.text.value" type="button" class="clear-btn" :aria-label="$t('list.clear_search')" :title="$t('list.clear_search')"
              @click="list.search('')">
        <AppIcon name="x" :size="14" />
      </button>
    </span>
    <select v-for="choice in list.choices.value" :key="choice.column" :value="list.chosen.value[choice.column] ?? ''" class="form-control list-choice"
            :aria-label="$t(choice.labelKey)" :data-testid="`list-choice-${choice.column}`" @change="list.choose(choice.column, $event.target.value)">
      <option value="">{{ $t('list.all_of', { name: $t(choice.labelKey) }) }}</option>
      <option v-for="value in choice.values" :key="value" :value="value">{{ value }}</option>
    </select>
    <slot></slot>
    <span class="list-count" role="status" data-testid="list-count">
      {{ list.filtered.value ? $t('list.found', { found: list.found.value, total: list.total.value })
        : $t('list.total', { n: list.total.value }, list.total.value) }}
    </span>
  </div>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'

defineProps({
  list: { type: Object, required: true },
  placeholder: { type: String, default: '' }
})
</script>
