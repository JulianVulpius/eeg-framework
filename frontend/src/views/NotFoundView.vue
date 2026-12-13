<template>
  <div class="not-found card">
    <h1>404</h1>
    <p>{{ $t('not_found.text', { path: $route.fullPath }) }}</p>
    <router-link to="/" class="btn-primary no-underline">{{ $t('not_found.back_home') }}</router-link>
  </div>
</template>

<style scoped>
.not-found { max-width: 520px; margin: 60px auto; text-align: center; }
.not-found h1 { font-size: 3rem; margin: 0 0 10px; color: var(--text-muted); }
.not-found p { margin-bottom: 25px; }
</style>
