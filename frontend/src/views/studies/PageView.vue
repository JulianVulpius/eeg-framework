<template>
  <div class="builder-view">
    <p v-if="loading" class="loading-state">{{ $t('common.loading') }}</p>
    <p v-else-if="!record" class="note note-danger" role="alert">{{ $t('flow.not_found') }} <router-link :to="list">{{ listLabel }}</router-link></p>
    <template v-else>
      <BuilderHead :key="record.id" :record="record" :endpoint="endpoint" :category="kind.replace('_', '-')" :list="list" :listLabel="listLabel"
                   :canEdit="canEdit" :working="working" :failed="failed" @saved="record = $event">
        <button type="button" class="btn-secondary" data-testid="builder-preview" @click="preview = true">
          <AppIcon name="eye" /> {{ $t('preview.action') }}
        </button>
      </BuilderHead>
      <PageBuilder v-bind="{ [isAppointment ? 'groupId' : 'pageId']: record.id }" :canEdit="canEdit" @working="working = $event"
                   @failed="failed = $event" />
      <RunnerPreview v-if="preview" :target="{ kind, id: record.id, name: record.name }" @close="preview = false" />
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import BuilderHead from '@/components/domain/studies/BuilderHead.vue'
import PageBuilder from '@/components/domain/studies/PageBuilder.vue'
import RunnerPreview from '@/components/domain/runner/RunnerPreview.vue'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'

const props = defineProps({ kind: { type: String, required: true } })

const auth = useAuth()
const { t } = useI18n()
const isAppointment = props.kind === 'page_group'
const endpoint = isAppointment ? 'page-groups' : 'pages'
const list = `/events/${endpoint}`
const listLabel = computed(() => (isAppointment ? t('nav.page_groups') : t('nav.pages')))
const canEdit = computed(() => auth.can('studies', 'edit'))
const record = ref(null)
const loading = ref(true)
const working = ref(false)
const failed = ref(false)
const preview = ref(false)
const id = useRoute().params.id

onMounted(async () => {
  try {
    record.value = (await api.get(`${endpoint}/${id}/`, { silentErrors: true })).data
  } catch {
    record.value = null
  } finally {
    loading.value = false
  }
})
</script>
