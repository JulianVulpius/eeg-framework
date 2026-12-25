<template>
  <tr v-if="!list.rows.value.length">
    <td colspan="99" class="empty-state" data-testid="list-empty">
      <template v-if="list.total.value && list.filtered.value">
        {{ $t('list.nothing_found') }}
        <button type="button" class="btn-link" data-testid="list-clear" @click="list.clear()">{{ $t('list.clear_search') }}</button>
      </template>
      <template v-else-if="list.waiting.value">{{ $t('common.loading') }}</template>
      <template v-else-if="list.narrowed.value">{{ $t('list.nothing_found') }}</template>
      <template v-else-if="record && mayAdd">{{ $t('list.empty_add', { button: $t(`records.${record}.new`) }) }}</template>
      <template v-else>{{ $t('common.no_entries') }}</template>
    </td>
  </tr>
  <tr v-else-if="list.left.value" class="more-row">
    <td colspan="99">
      <button type="button" class="btn-secondary btn-sm" data-testid="list-more" @click="list.more()">
        {{ $t('list.more', { n: list.left.value }) }}
      </button>
    </td>
  </tr>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useAuth } from '@/composables/useAuth'
import { areaForPath } from '@/utils/accounts/permissions'
import { recordOfPage } from '@/utils/ui/recordNames'

defineProps({ list: { type: Object, required: true } })

const path = useRoute()?.path || ''
const auth = useAuth()
const record = recordOfPage(path)
const mayAdd = computed(() => auth.can(areaForPath(path), 'edit'))
</script>
