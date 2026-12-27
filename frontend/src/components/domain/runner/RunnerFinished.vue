<template>
  <div class="finished-state card" data-tour="runner-finished">
    <h2>{{ title }}</h2>
    <template v-if="kiosk">
      <p>{{ $t('kiosk.finished_text') }}</p>
      <p v-if="openPages.length" class="hint" data-testid="runner-open-pages">
        {{ $t('views.runner.finished_open') }} {{ openPages.map(page => `${page.index + 1}. ${page.name}`).join(', ') }}
      </p>
    </template>
    <p v-else-if="selfMode">{{ $t(invited ? 'invitation.finished_text' : 'my_data.finished_text') }}</p>
    <template v-else-if="openPages.length">
      <p>{{ $t('views.runner.finished_open') }}</p>
      <div class="open-pages" data-testid="runner-open-pages">
        <button v-for="page in openPages" :key="page.index" type="button" class="btn-secondary btn-sm" @click="$emit('go', page.index)">
          {{ page.index + 1 }}. {{ page.name }}
        </button>
      </div>
    </template>
    <p v-else>{{ $t('views.runner.finished_desc') }}</p>

    <div v-if="!kiosk" class="finished-actions">
      <button class="btn-secondary" :class="{ back: !selfMode }" @click="$emit('back')"><AppIcon name="arrowLeft" /> {{ $t('actions.back') }}</button>
      <button v-if="invited" type="button" class="btn-primary" data-testid="invitation-finish" @click="$emit('leave')">
        {{ $t('invitation.finish') }}
      </button>
      <router-link v-else-if="selfMode" to="/my-data" class="btn-primary no-underline">{{ $t('my_data.back_to_my_data') }}</router-link>
      <template v-else>
        <router-link :to="{ path: '/sessions/reports/single', query: { sessionId } }" class="btn-primary no-underline">
          <AppIcon name="chart" /> {{ $t('views.runner.view_report') }}
        </router-link>
        <router-link to="/sessions/list" class="btn-secondary no-underline">{{ $t('views.runner.back_home') }}</router-link>
      </template>
    </div>
    <NextSessionButton v-if="!kiosk && !selfMode" :sessionId="sessionId" :scope="scope" class="next-session" />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import NextSessionButton from '@/components/domain/runner/NextSessionButton.vue'

const props = defineProps({
  sessionId: { type: [String, Number], required: true },
  scope: { type: String, default: 'ALL' },
  openPages: { type: Array, required: true },
  kiosk: { type: Boolean, default: false },
  selfMode: { type: Boolean, default: false },
  invited: { type: Boolean, default: false }
})
defineEmits(['back', 'go', 'leave'])

const { t } = useI18n()
const title = computed(() => {
  if (props.kiosk || props.selfMode) return t('kiosk.finished_title')
  return t(props.openPages.length ? 'views.runner.finished_open_title' : 'views.runner.finished_title')
})
</script>

<style scoped>
.finished-state { max-width: 760px; margin-inline: auto; padding: 60px 20px; text-align: center; }
.finished-actions { display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 15px; margin-top: 30px; }
.finished-actions .back { margin-right: auto; }
.next-session { margin-top: var(--space-4); }
.open-pages { display: flex; flex-wrap: wrap; justify-content: center; gap: var(--space-2); margin-top: var(--space-3); }
</style>
