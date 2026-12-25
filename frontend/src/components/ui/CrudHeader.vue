<template>
  <div class="crud-header">
    <h1 class="page-title">{{ title }}</h1>

    <div class="header-actions">

      <slot></slot>

      <button v-if="canAdd" class="btn-primary" data-tour="crud-add" @click="$emit('add')">
        <AppIcon name="plus" /> {{ record ? $t(`records.${record}.new`) : $t('actions.add_new') }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useRoute } from 'vue-router'
import { useAuth } from '@/composables/useAuth'
import { areaForPath } from '@/utils/accounts/permissions'
import { recordOfPage } from '@/utils/ui/recordNames'

defineProps({ title: { type: String, required: true } })

const route = useRoute()
const auth = useAuth()
const record = computed(() => recordOfPage(route.path))
const canAdd = computed(() => auth.can(areaForPath(route.path), 'edit'))

defineEmits(['add'])
</script>
