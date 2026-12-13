<template>
  <div class="dashboard-home">
    <header class="dashboard-header">
      <h1 class="page-title">{{ $t('search.home') }}</h1>
      <p v-if="!hasRoadmap" class="page-lead" data-testid="home-hint">{{ $t('dashboard.welcome_text') }}</p>
    </header>

    <BackupReminder v-if="auth.canOpen('/admin/backups')" />
    <RoadmapCard v-if="hasRoadmap" />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import BackupReminder from '@/components/home/BackupReminder.vue'
import RoadmapCard from '@/components/home/RoadmapCard.vue'
import { useAuth } from '@/composables/useAuth'

const auth = useAuth()
const hasRoadmap = computed(() => auth.canOpen('/events'))
</script>

<style scoped>
.dashboard-home { max-width: 1200px; }
</style>
