<template>
  <div class="device-panel" data-testid="device-panel">
    <p v-if="!status" class="hint">{{ $t('lsl.card.needs_engine') }}</p>
    <p v-else-if="!status.available" class="note note-warning">
      {{ $t('lsl.card.not_available') }} <small v-if="status?.error" class="d-block">{{ status.error }}</small>
    </p>
    <template v-else>
      <details v-for="source in ordered" :key="source.kind + (source.running ? '-on' : '-off')" class="device" :open="source.running"
               :data-source="source.kind" @toggle="$event.target.open && opened.add(source.kind)">
        <summary>
          <strong>{{ source.label }}</strong>
          <span v-if="source.running" class="device-on"
                :class="{ 'is-bad': source.status?.state === 'error' }"><AppIcon :name="source.status?.state === 'error' ? 'alert' : 'check'"
                                    :size="14" />
            {{ source.status?.state === 'error' ? $t('lsl.sources.state_error') : $t('signals.connected') }}</span>
          <span v-else class="device-off">{{ $t('signals.connect') }}</span>
        </summary>
        <LslSourceCard v-if="source.running || opened.has(source.kind)" :source="source" :lan-addresses="status?.lan_addresses || []"
                       :controls="engineControl" @changed="$emit('changed')" />
      </details>
      <p v-for="(problem, name) in loadErrors" :key="name" class="note note-danger">{{ $t('lsl.sources.load_error', { name }) }}: {{ problem }}</p>

      <div class="seen">
        <div class="seen-head">
          <h3>{{ $t('lsl.streams.title') }}</h3>
          <button type="button" class="btn-icon" :disabled="loading" :title="$t('lsl.incoming.refresh')" :aria-label="$t('lsl.incoming.refresh')"
                  @click="$emit('refresh')">
            <AppIcon name="refresh" />
          </button>
        </div>
        <p v-if="!streams.length" class="hint">{{ loading ? $t('common.loading') : $t('lsl.streams.none') }}</p>
        <ul v-else>
          <li v-for="stream in streams" :key="stream.uid">
            <div>
              <strong>{{ stream.name }}</strong> <span v-if="stream.duplicate" class="badge badge-warning">{{ $t('lsl.streams.duplicate') }}</span>
              <small>{{ streamLabel(stream, $t('lsl.irregular')) }} · {{ stream.hostname }}</small>
            </div>
            <button v-if="mayWatch(stream)" type="button" class="btn-secondary btn-sm" :disabled="!!starting"
                    :aria-label="`${$t('lsl.streams.watch')}: ${stream.name}`" data-testid="stream-watch" @click="watchStream(stream)">
              {{ $t(starting === stream.uid ? 'common.loading' : 'lsl.streams.watch') }}
            </button>
          </li>
        </ul>
        <p v-if="problem" class="note note-danger" role="alert">{{ problem }}</p>
        <p v-if="streams.some(stream => stream.duplicate)" class="hint">{{ $t('lsl.streams.hint') }}</p>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import LslSourceCard from './LslSourceCard.vue'
import { engineError, lslApi } from '@/services/engineApi'
import { isWatched, streamLabel } from '@/utils/signals/lsl'

const props = defineProps({
  status: { type: Object, default: null },
  sources: { type: Array, default: () => [] },
  loadErrors: { type: Object, default: () => ({}) },
  streams: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false }
})
const emit = defineEmits(['changed', 'refresh', 'watch'])

const opened = reactive(new Set())
const engineControl = computed(() => props.status?.control !== false)
const starting = ref('')
const problem = ref('')
const mayWatch = (stream) => engineControl.value && stream.channel_format !== 'string' && !isWatched(stream, props.sources)
const watchStream = async (stream) => {
  starting.value = stream.uid
  problem.value = ''
  try {
    const { config } = await lslApi.startSource('lsl', { stream: stream.uid })
    emit('changed')
    emit('watch', `lsl:${config.stream}`)
  } catch (error) {
    problem.value = engineError(error)
  } finally {
    starting.value = ''
  }
}
const ordered = computed(() => [...props.sources].sort((a, b) => Number(b.running) - Number(a.running)))
</script>

<style scoped>
.device { border-top: 1px solid var(--border); }
.device:first-of-type { border-top: none; }
.device summary { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 10px; padding: var(--space-3) 0; cursor: pointer; }
.device summary strong { flex: 1 1 130px; min-width: 0; }
.device-on { display: inline-flex; align-items: center; gap: 4px; font-size: var(--fs-sm); font-weight: var(--fw-semibold);
  color: var(--success-text);
  }
.device-on.is-bad { color: var(--danger-text); }
.device-off { font-size: var(--fs-sm); color: var(--accent-text); }
.device :deep(.source-card) { border: none; padding: 0 0 var(--space-3); }
.device :deep(.source-head strong), .device :deep(.source-head .badge) { display: none; }
.seen { margin-top: var(--space-2); padding-top: var(--space-3); border-top: 1px solid var(--border); }
.seen-head { display: flex; align-items: center; justify-content: space-between; }
.seen-head h3 { margin: 0; }
.seen ul { list-style: none; margin: 0; padding: 0; }
.seen li { display: flex; align-items: center; justify-content: space-between; gap: var(--space-2); padding: 6px 0; }
.seen li > div { min-width: 0; }
.seen li button { flex: none; }
.seen li small { display: block; color: var(--text-muted); word-break: break-word; }
</style>
