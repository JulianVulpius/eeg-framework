<template>
  <div class="server-page">
    <div class="page-header">
      <h1>{{ $t('server.title') }}</h1>
      <button type="button" class="btn-secondary" :disabled="loading" @click="load">
        <AppIcon name="refresh" /> {{ $t('test_centre.refresh') }}
      </button>
    </div>
    <p class="page-lead">{{ $t('server.intro') }}</p>

    <p v-if="loading && !state" class="loading-state">{{ $t('common.loading') }}</p>
    <p v-else-if="loadFailed" class="note note-danger" role="alert">{{ $t('server.load_failed') }}</p>

    <template v-else-if="state">
      <p v-if="state.last?.ok" class="note note-success" role="status" data-testid="server-last">
        {{ $t(`server.done_${state.last.action}`, { date: formatDate(state.last.done_at), backup: state.last.backup || '-' }) }}
      </p>
      <p v-else-if="state.last" class="note note-danger" role="alert" data-testid="server-last">
        {{ $t('server.failed', { date: formatDate(state.last.done_at), error: problemText(state.last, t, te) }) }}
      </p>

      <section class="card" data-testid="server-state">
        <h2 class="block-title">{{ $t('server.now') }}</h2>
        <p class="m-0">
          <AppIcon name="check" tone="ok" :size="16" /> <strong>{{ modeText }}</strong>
        </p>
        <p class="hint">{{ contentText(state.content) }}</p>
        <p v-if="onServer" class="hint">{{ $t('server.media_root', { path: state.connection.media_root || '-' }) }}</p>
        <template v-if="onServer">
          <h3 class="sub-title">{{ $t('server.computers') }}</h3>
          <div class="table-scroll">
            <table class="data-table" data-testid="server-computers">
              <thead><tr><th>{{ $t('server.computer') }}</th><th>{{ $t('server.version') }}</th><th>{{ $t('server.since') }}</th></tr></thead>
              <tbody>
                <tr v-for="entry in state.computers" :key="`${entry.computer}-${entry.version}-${entry.address}`">
                  <td>{{ entry.computer }} <span v-if="entry.own" class="badge badge-neutral">{{ $t('server.this_one') }}</span></td>
                  <td>{{ entry.version }}</td>
                  <td>{{ formatDate(entry.since) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <p v-if="versionsDiffer(state.computers)" class="note note-warning">{{ $t('server.versions_differ') }}</p>
        </template>
      </section>

      <p v-if="state.fixed" class="note note-info">{{ $t('server.fixed') }}</p>
      <p v-else-if="!state.this_computer" class="note note-info" data-testid="server-elsewhere">{{ $t('server.elsewhere') }}</p>

      <section v-if="state.pending" class="card pending-card" role="status" data-testid="server-pending">
        <h2 class="block-title">{{ $t('server.pending_title') }}</h2>
        <p>{{ $t(`server.pending_${state.pending.action}`, { host: state.pending.connection?.host || '' }) }}</p>
        <p class="hint">{{ $t('server.pending_how') }}</p>
        <button v-if="mayOrder" type="button" class="btn-secondary" :disabled="!!busy" data-testid="server-cancel" @click="cancel">
          {{ $t('server.cancel') }}
        </button>
      </section>

      <section v-else-if="mayCheck && !onServer" class="card" data-testid="server-connect">
        <h2 class="block-title">{{ $t('server.connect_title') }}</h2>
        <p class="hint">
          {{ $t('server.connect_hint') }}
          <router-link :to="{ path: '/help', hash: '#9b-mehrere-laborrechner-mit-einem-server' }">{{ $t('server.guide') }}</router-link>
        </p>
        <p v-if="!state.driver" class="note note-danger">{{ $t('server.no_driver') }}</p>
        <form v-else @submit.prevent="check">
          <div class="form-row">
            <div class="form-group grow">
              <label for="srv-host">{{ $t('server.host') }}</label>
              <input id="srv-host" v-model="form.host" class="form-control" required autocomplete="off" spellcheck="false"
                     :placeholder="$t('server.host_placeholder')" />
            </div>
            <div class="form-group port">
              <label for="srv-port">{{ $t('server.port') }}</label>
              <input id="srv-port" v-model.number="form.port" type="number" min="1" max="65535" class="form-control" />
            </div>
          </div>
          <div class="form-row">
            <div class="form-group grow">
              <label for="srv-name">{{ $t('server.name') }}</label>
              <input id="srv-name" v-model="form.name" class="form-control" required autocomplete="off" spellcheck="false" />
            </div>
            <div class="form-group grow">
              <label for="srv-user">{{ $t('server.user') }}</label>
              <input id="srv-user" v-model="form.user" class="form-control" required autocomplete="off" spellcheck="false" />
            </div>
            <div class="form-group grow">
              <label for="srv-password">{{ $t('server.password') }}</label>
              <input id="srv-password" v-model="form.password" type="password" class="form-control" autocomplete="new-password"
                     :placeholder="state.connection.has_password ? $t('server.password_kept') : ''" />
            </div>
          </div>
          <div class="form-group">
            <label for="srv-media">{{ $t('server.media') }}</label>
            <input id="srv-media" v-model="form.media_root" class="form-control" required autocomplete="off" spellcheck="false"
                   :placeholder="$t('server.media_placeholder')" />
            <small class="hint">{{ $t('server.media_hint') }}</small>
          </div>
          <label class="checkbox-line">
            <input v-model="form.sslmode" type="checkbox" true-value="require" false-value="prefer" /> {{ $t('server.ssl') }}
          </label>
          <button type="submit" class="btn-primary" :disabled="!!busy" data-testid="server-check">
            {{ busy === 'check' ? $t('server.checking') : $t('server.check') }}
          </button>
        </form>
        <p v-if="problem" class="note note-danger" role="alert" data-testid="server-problem">{{ problem.text }}</p>
        <p v-if="prepared" class="note note-success" role="status">{{ $t('server.prepared') }}</p>

        <details v-if="mayOrder && state.driver" class="prepare" :open="needsPreparation(problem?.code)" data-testid="server-prepare">
          <summary>{{ $t('server.prepare_title') }}</summary>
          <p class="hint">{{ $t('server.prepare_text') }}</p>
          <form class="form-row" @submit.prevent="prepare">
            <div class="form-group grow">
              <label for="srv-admin">{{ $t('server.admin_password') }}</label>
              <input id="srv-admin" v-model="adminPassword" type="password" class="form-control" autocomplete="off" required />
            </div>
            <button type="submit" class="btn-secondary align-end" :disabled="!!busy || !form.host">{{ $t('server.prepare') }}</button>
          </form>
        </details>

        <div v-if="found" class="found" data-testid="server-found">
          <p class="note note-success m-0">
            {{ $t('server.found', { version: found.server_version }) }} {{ found.encrypted ? $t('server.encrypted') : '' }}
          </p>
          <p v-if="!found.encrypted" class="hint">{{ $t('server.not_encrypted') }}</p>
          <template v-if="mayOrder && found.state === 'other'">
            <p class="note note-danger">{{ $t('server.problem.other_tables', { name: form.name }) }}</p>
          </template>
          <template v-else-if="mayOrder">
            <h3 class="sub-title">{{ found.state === 'empty' ? $t('server.empty_title') : $t('server.filled_title') }}</h3>
            <template v-if="found.state === 'empty'">
              <p class="hint">{{ $t('server.transfer_text') }}</p>
              <div class="row-actions">
                <button type="button" class="btn-primary" :disabled="!!busy" data-testid="server-transfer" @click="asking = 'transfer'">
                  {{ $t('server.transfer') }}
                </button>
                <button type="button" class="btn-secondary" :disabled="!!busy" :title="$t('server.connect_empty')" data-testid="server-only-connect"
                        @click="asking = 'connect'">
                  {{ $t('server.connect') }}
                </button>
              </div>
            </template>
            <template v-else>
              <p class="hint">{{ contentText(found.content) }}</p>
              <p class="hint">{{ $t('server.filled_text') }}</p>
              <button type="button" class="btn-primary" :disabled="!!busy" data-testid="server-only-connect" @click="asking = 'connect'">
                {{ $t('server.connect') }}
              </button>
            </template>
          </template>
        </div>
      </section>

      <section v-else-if="mayOrder && onServer && !state.fixed" class="card" data-testid="server-back">
        <h2 class="block-title">{{ $t('server.local_title') }}</h2>
        <p class="hint">{{ $t('server.local_text') }}</p>
        <label class="checkbox-line"><input v-model="withData" type="checkbox" /> {{ $t('server.local_data') }}</label>
        <button type="button" class="btn-secondary" :disabled="!!busy" data-testid="server-local" @click="asking = 'local'">
          {{ $t('server.local') }}
        </button>
        <p v-if="problem" class="note note-danger" role="alert">{{ problem.text }}</p>
      </section>
    </template>

    <BaseModal :isOpen="!!asking" :title="$t('server.pending_title')" @close="asking = ''">
      <p v-if="asking" class="m-0">{{ $t(`server.confirm_${asking}`, { host: form.host }) }}</p>
      <template #actions>
        <button type="button" class="btn-secondary" @click="asking = ''">{{ $t('actions.cancel') }}</button>
        <button type="button" class="btn-primary" :disabled="!!busy" data-testid="server-order" @click="order">{{ $t('server.order') }}</button>
      </template>
    </BaseModal>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import api from '@/services/api'
import BaseModal from '@/components/ui/BaseModal.vue'
import { useAuth } from '@/composables/useAuth'
import { useFormatters } from '@/composables/useFormatters'
import { useToast } from '@/composables/useToast'
import { formOf, needsPreparation, payloadOf, problemText, versionsDiffer } from '@/utils/system/serverLink'

const QUIET = { hideToast: true, silentErrors: true, timeout: 60000 }

const { t, te } = useI18n()
const auth = useAuth()
const { formatDate } = useFormatters()
const { showToast } = useToast()

const state = ref(null)
const loading = ref(true)
const loadFailed = ref(false)
const busy = ref('')
const form = reactive(formOf())
const found = ref(null)
const problem = ref(null)
const prepared = ref(false)
const adminPassword = ref('')
const withData = ref(true)
const asking = ref('')

const contentText = (counts) => ['studies', 'subjects', 'sessions'].map(name => t(`server.${name}`, counts[name])).join(', ')

const onServer = computed(() => state.value?.mode === 'server')
const modeText = computed(() => (onServer.value ? t('server.mode_server', { host: state.value.connection.host }) : t('server.mode_local')))
const changeable = computed(() => !!state.value?.this_computer && !state.value.fixed)
const mayCheck = computed(() => changeable.value && auth.can('server', 'edit'))
const mayOrder = computed(() => changeable.value && auth.can('server', 'delete'))

const load = async () => {
  loading.value = true
  try {
    state.value = (await api.get('admin/server/', QUIET)).data
    Object.assign(form, formOf(state.value.connection))
    loadFailed.value = false
  } catch {
    loadFailed.value = true
  } finally {
    loading.value = false
  }
}

const run = async (kind, action) => {
  busy.value = kind
  problem.value = null
  prepared.value = false
  try {
    return (await action()).data
  } catch (error) {
    const data = error?.response?.data
    problem.value = { code: data?.code || '', text: problemText(data, t, te) || t('errors.server_unreachable') }
    return null
  } finally {
    busy.value = ''
  }
}

const check = async () => {
  found.value = null
  found.value = await run('check', () => api.post('admin/server/test/', payloadOf(form), QUIET))
}

const prepare = async () => {
  const done = await run('prepare', () =>
    api.post('admin/server/prepare/', { connection: payloadOf(form), admin_password: adminPassword.value }, QUIET)
  )
  adminPassword.value = ''
  if (!done) return
  await check()
  prepared.value = !!found.value
}

const order = async () => {
  const action = asking.value
  const data = await run('order', () => api.post('admin/server/', { action, connection: payloadOf(form), with_data: withData.value }, QUIET))
  asking.value = ''
  if (!data) return
  state.value = data
  found.value = null
  showToast(t('server.ordered'), 'success')
}

const cancel = async () => {
  const data = await run('cancel', () => api.delete('admin/server/', QUIET))
  if (!data) return
  state.value = data
  showToast(t('server.cancelled'), 'success')
}

onMounted(load)
</script>

<style scoped>
.server-page .card { margin-bottom: var(--space-4); }
.pending-card { border-color: var(--warning); background: var(--warning-subtle); color: var(--warning-text); }
.form-row { display: flex; flex-wrap: wrap; gap: var(--space-3); }
.form-row .grow { flex: 1; min-width: 200px; }
.form-row .port { width: 120px; }
.align-end { align-self: flex-end; margin-bottom: var(--space-4); }
.checkbox-line { display: flex; align-items: center; gap: var(--space-2); font-weight: normal; margin: var(--space-2) 0 var(--space-4); }
.row-actions { display: flex; flex-wrap: wrap; gap: var(--space-3); margin-top: var(--space-3); }
.sub-title { font-size: var(--fs-md); margin: var(--space-4) 0 var(--space-2); }
.prepare { margin-top: var(--space-4); }
.prepare > summary { cursor: pointer; }
.found { margin-top: var(--space-4); padding-top: var(--space-4); border-top: 1px solid var(--border); }
.table-scroll { overflow-x: auto; }
</style>
