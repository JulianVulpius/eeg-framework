<template>
  <MetaDataManagerModal
    :isOpen="meta.modalState.value.isOpen"
    :initialMode="meta.modalState.value.mode"
    :contentTypeId="meta.contentTypeId.value"
    :objectId="meta.modalState.value.targetId"
    :objectName="meta.modalState.value.targetName"
    :tableSupportsMetadata="meta.tableSupportsMetadata.value"
    @close="meta.closeModal"
    @updated="meta.refreshPresence"
  />

  <MetaDataFilterModal
    :isOpen="meta.isFilterModalOpen.value"
    :contentTypeId="meta.contentTypeId.value"
    @close="meta.closeFilter"
    @apply="meta.applyMetaFilter"
    @clear="meta.clearMetaFilter"
  />
</template>

<script setup>
import MetaDataManagerModal from '@/components/domain/metadata/MetaDataManagerModal.vue'
import MetaDataFilterModal from '@/components/domain/metadata/MetaDataFilterModal.vue'

defineProps({
  meta: { type: Object, required: true }
})
</script>
