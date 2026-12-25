<template>
  <nav class="breadcrumb-nav" aria-label="breadcrumb">
    <ol class="breadcrumb-list">
      <li 
        v-for="(item, index) in items" 
        :key="index" 
        class="breadcrumb-item"
        :class="{ 'is-active': index === items.length - 1 }"
      >
        <router-link 
          v-if="index !== items.length - 1 && item.route" 
          :to="item.route"
          class="breadcrumb-link"
        >
          {{ item.label }}
        </router-link>
        
        <span v-else class="breadcrumb-current">
          {{ item.label }}
        </span>

        <span v-if="index !== items.length - 1" class="breadcrumb-separator">/</span>
      </li>
    </ol>
  </nav>
</template>

<script setup>
defineProps({
  items: {
    type: Array,
    required: true,
    default: () => []
  }
})
</script>

<style scoped>
.breadcrumb-nav {
  margin-bottom: 1.5rem;
}

.breadcrumb-list {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  list-style: none;
  padding: 0;
  margin: 0;
  font-size: var(--fs-base);
}

.breadcrumb-item {
  display: flex;
  align-items: center;
}

.breadcrumb-link {
  color: var(--accent-text);
  text-decoration: none;
  font-weight: 700; 
  transition: color 0.2s ease;
}

.breadcrumb-link:hover {
  color: var(--accent-text);
  text-decoration: underline;
}

.breadcrumb-current {
  color: var(--text-muted);
  font-weight: 600;
}

.breadcrumb-separator {
  margin: 0 0.5rem;
  color: var(--text-faint);
  font-size: var(--fs-base);
}
</style>
