<template>
  <nav v-if="pages.length" class="section-tabs" :aria-label="$t(labelKey)" data-testid="section-tabs">
    <router-link v-for="page in pages" :key="page.route" :to="page.route" class="section-tab" :class="{ 'is-here': page.active }"
                 :aria-current="page.active ? 'page' : null">{{ $t(page.labelKey) }}</router-link>
  </nav>
</template>

<script setup>
defineProps({
  pages: { type: Array, required: true },
  labelKey: { type: String, required: true }
})
</script>

<style scoped>
.section-tabs { display: flex; flex-wrap: wrap; gap: 2px var(--space-1); margin: calc(-1 * var(--space-3)) 0 var(--space-4);
  border-bottom: 1px solid var(--border); }
.section-tab { padding: 8px var(--space-3); border-bottom: 2px solid transparent; margin-bottom: -1px; color: var(--text-2);
  font-weight: var(--fw-medium); font-size: var(--fs-sm); text-decoration: none; }
.section-tab:hover { color: var(--text); border-bottom-color: var(--border-strong); }
.section-tab.is-here { color: var(--accent-text); border-bottom-color: var(--accent); }
</style>
