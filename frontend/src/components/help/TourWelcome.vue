<template>
  <BaseModal :isOpen="tour.welcomeOpen.value" :title="$t('tour.welcome_title', { name: displayName })" customClass="welcome-modal"
             :confirmDiscard="false" @close="tour.dismissWelcome(false)">
    <div class="welcome-hero">
      <span class="hero-mark" aria-hidden="true">
        <AppIcon name="pulse" :size="26" />
      </span>
      <p class="hero-text">{{ $t('tour.welcome_text') }}</p>
    </div>

    <div class="way-grid">
      <button v-for="way in ways" :key="way.id" type="button" class="way-card" :class="`way-${way.id}`" :data-testid="`welcome-way-${way.id}`"
              @click="startOne(way.first)">
        <span class="way-icon" aria-hidden="true"><AppIcon :name="way.icon" :size="20" /></span>
        <span class="way-title">{{ way.title }}</span>
        <span class="way-text">{{ way.text }}</span>
        <span class="way-meta">
          <span>{{ way.time }}</span>
          <span class="way-go" aria-hidden="true"><AppIcon name="arrowRight" :size="18" /></span>
        </span>
      </button>
    </div>
    <p class="hint-text welcome-hint">{{ $t('tour.welcome_hint') }}</p>

    <template #actions>
      <button type="button" class="btn-link" @click="tour.dismissWelcome(true)">{{ $t('tour.welcome_never') }}</button>
      <button type="button" class="btn-secondary" @click="tour.dismissWelcome(false)">{{ $t('tour.welcome_later') }}</button>
    </template>
  </BaseModal>
</template>

<script setup>
import { computed } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import { useAuth } from '@/composables/useAuth'
import { useTour } from '@/composables/help/useTour'
import { useI18n } from 'vue-i18n'
import { wayWords } from '@/utils/help/tours'

const tour = useTour()
const auth = useAuth()
const { t } = useI18n()
const displayName = computed(() => auth.user.value?.display_name || '')
const ways = computed(() => {
  const list = []
  const next = tour.suggested.value
  if (next) list.push({ id: 'path', icon: 'steps', first: next.id, words: wayWords('path', tour.progress.value.total) })
  const admin = tour.suggestedAdmin.value
  if (admin) list.push({ id: 'admin', icon: 'shield', first: admin.id, words: wayWords('admin', tour.adminProgress.value.total) })
  if (list.length)
    return list.map((way) => ({
      ...way,
      title: t(`tour.ways.${way.id}.title`),
      text: t(way.words.text),
      time: t(`tour.ways.${way.id}.time`, way.words)
    }))
  return tour.tours.value.slice(0, 1).map(item => ({
    id: item.id, icon: 'compass', first: item.id, title: t(`tour.${item.id}.title`), text: t(`tour.${item.id}.desc`), time: ''
  }))
})

const startOne = (id) => {
  tour.dismissWelcome(false)
  tour.start(id)
}
</script>

<style scoped>
.welcome-hero {
  display: flex; align-items: center; gap: var(--space-4); padding: var(--space-3) var(--space-4); margin-bottom: var(--space-3);
  border-radius: var(--radius-lg); background: linear-gradient(120deg, var(--accent-subtle), var(--surface-2));
  border: 1px solid var(--accent-border);
}
.hero-mark { flex: 0 0 auto; width: 48px; height: 48px; border-radius: 14px; display: inline-flex; align-items: center; justify-content: center;
  background: var(--accent); color: var(--on-accent); box-shadow: 0 6px 16px rgba(37, 99, 235, 0.35); }
.hero-text { margin: 0; font-size: var(--fs-md); color: var(--text); line-height: 1.5; }
.way-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: var(--space-3); }
.way-card {
  display: flex; flex-direction: column; align-items: flex-start; gap: var(--space-2); padding: var(--space-3) var(--space-4); text-align: left;
  font: inherit;
  border: 1px solid var(--border); border-radius: var(--radius-lg); background: var(--surface); color: var(--text); cursor: pointer;
  transition: border-color var(--transition), box-shadow var(--transition), transform var(--transition);
}
.way-card:hover, .way-card:focus-visible { border-color: var(--accent); box-shadow: 0 8px 22px rgba(37, 99, 235, 0.15); transform: translateY(-2px); }
.way-icon { display: inline-flex; align-items: center; justify-content: center; width: 36px; height: 36px; border-radius: var(--radius);
  background: var(--accent-subtle); color: var(--accent-text); }
.way-title { font-weight: var(--fw-bold); font-size: var(--fs-md); }
.way-text { color: var(--text-2); font-size: var(--fs-sm); line-height: 1.45; flex: 1; }
.way-meta { width: 100%; display: flex; justify-content: space-between; align-items: center; color: var(--text-muted); font-size: var(--fs-xs); }
.way-go { display: inline-flex; color: var(--accent-text); }
.way-path .way-icon { background: var(--accent); color: var(--on-accent); }
.way-path { border-color: var(--accent-border); background: var(--accent-subtle); }
.welcome-hint { margin-top: var(--space-3); }
.btn-link { background: none; border: none; color: var(--accent-text); text-decoration: underline; cursor: pointer; margin-right: auto; }
</style>
<style>
.welcome-modal { width: min(680px, calc(100vw - 32px)); max-width: none; }
</style>
