<template>
  <div class="builder-view">
    <p v-if="loading" class="loading-state">{{ $t('common.loading') }}</p>
    <p v-else-if="!record" class="note note-danger" role="alert">{{ $t('flow.not_found') }} <router-link to="/events/page-groups">{{ $t('nav.page_groups') }}</router-link></p>
    <template v-else>
      <BuilderHead :key="record.id" :record="record" endpoint="page-groups" category="page-group" list="/events/page-groups" :listLabel="$t('nav.page_groups')" :canEdit="canEdit" :working="working" :failed="failed" @saved="record = $event">
        <button type="button" class="btn-secondary" data-testid="builder-preview" @click="preview = true"><AppIcon name="eye" /> {{ $t('preview.action') }}</button>
      </BuilderHead>
      <PageBuilder :groupId="record.id" :canEdit="canEdit" @working="working = $event" @failed="failed = $event" />
      <RunnerPreview v-if="preview" :target="{ kind: 'page_group', id: record.id, name: record.name }" @close="preview = false" />
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import AppIcon from '@/components/ui/AppIcon.vue'
import BuilderHead from '@/components/domain/event/BuilderHead.vue'
import PageBuilder from '@/components/domain/event/PageBuilder.vue'
import RunnerPreview from '@/components/domain/runner/RunnerPreview.vue'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'

const auth = useAuth()
const canEdit = computed(() => auth.can('studies', 'edit'))
const record = ref(null)
const loading = ref(true)
const working = ref(false)
const failed = ref(false)
const preview = ref(false)
const id = useRoute().params.id

onMounted(async () => {
  try {
    record.value = (await api.get(`page-groups/${id}/`, { silentErrors: true })).data
  } catch {
    record.value = null
  } finally {
    loading.value = false
  }
})
</script>
