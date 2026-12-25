<template>
  <BaseModal :isOpen="true" :title="$t('preview.title', { name: target.name })" customClass="large-modal" :confirm-discard="false"
             @close="$emit('close')">
    <div class="runner-preview" data-testid="runner-preview">
      <p class="preview-note"><AppIcon name="eye" :size="14" /> {{ $t('preview.note') }}</p>

      <p v-if="loading" class="text-muted">{{ $t('common.loading') }}</p>
      <p v-else-if="failed" class="note note-danger">{{ $t('preview.failed') }}</p>
      <p v-else-if="!pages.length" class="note note-info" data-testid="preview-empty">{{ $t('preview.no_pages') }}</p>

      <template v-else>
        <div v-if="pages.length > 1 || target.kind !== 'component'" class="preview-head">
          <strong data-testid="preview-page-name">{{ $t('preview.page_of', { n: index + 1, total: pages.length }) }}: {{ page.name }}</strong>
          <span v-if="page.scope === 'ADMIN'" class="badge badge-neutral">{{ $t('views.pages.scope_admin') }}</span>
          <span v-else-if="page.scope === 'SUBJECT'" class="badge badge-neutral">{{ $t('views.pages.scope_subject') }}</span>
        </div>

        <PreviewPage :key="page.id + '-' + index" :page="page" />
      </template>

      <div class="modal-actions">
        <template v-if="pages.length > 1">
          <button type="button" class="btn-secondary" :disabled="index === 0" data-testid="preview-back" @click="index--">
            <AppIcon name="arrowLeft" /> {{ $t('actions.back') }}
          </button>
          <button type="button" class="btn-secondary" :disabled="index >= pages.length - 1" data-testid="preview-next" @click="index++">
            {{ $t('actions.next') }} <AppIcon name="arrowRight" />
          </button>
        </template>
        <button type="button" class="btn-primary" @click="$emit('close')">{{ $t('actions.close') }}</button>
      </div>
    </div>

  </BaseModal>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import api from '@/services/api'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import PreviewPage from '@/components/domain/runner/PreviewPage.vue'

const props = defineProps({
  target: { type: Object, required: true }
})
defineEmits(['close'])

const pages = ref([])
const index = ref(0)
const loading = ref(true)
const failed = ref(false)
const page = computed(() => pages.value[index.value])

onMounted(async () => {
  try {
    const response = await api.get('preview/', { params: { [props.target.kind]: props.target.id } })
    pages.value = response.data.pages || []
  } catch {
    failed.value = true
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.preview-note { display: flex; align-items: center; gap: var(--space-2); margin: 0 0 var(--space-4); color: var(--text-muted);
  font-size: var(--fs-sm);
  }
.preview-head { display: flex; align-items: center; gap: var(--space-2); margin-bottom: var(--space-3); padding-bottom: var(--space-2);
  border-bottom: 1px solid var(--border); }
</style>
