<template>
  <div class="heartrate-view pb-40">

    <div class="page-header hr-header">
      <h1>{{ $t('views.heartrate.title') }}</h1>
      <span class="badge" :class="isLive ? 'badge-active' : 'badge-idle'" role="status">
        {{ isLive ? $t('views.heartrate.status_connected') : $t('views.heartrate.status_waiting') }}
      </span>
    </div>

    <p class="page-lead" data-testid="hr-hint">
      {{ $t('views.heartrate.hint') }}
      <router-link v-if="auth.offers('/sessions/lsl')" to="/sessions/lsl">{{ $t('views.heartrate.hint_lsl') }}</router-link>
    </p>

    <div v-if="showKinds" class="signal-chips" role="group" :aria-label="$t('views.heartrate.signals')" data-testid="hr-signals">
      <button v-for="kind in kinds" :key="kind" type="button" class="signal-chip" :class="{ active: kind === activeKind }"
              :aria-pressed="kind === activeKind" :disabled="isRecording && kind !== activeKind" :data-kind="kind" @click="chooseKind(kind)">
        <strong>{{ kindName(kind) }}</strong> {{ formatSample(signals[kind], kind) }} {{ kindUnit(kind) }}
      </button>
    </div>
    <p v-if="unknownKind" class="note note-info" data-testid="hr-unknown-kind">
      {{ $t('views.heartrate.unknown_kind', { kind: activeKind }) }}
      <router-link v-if="auth.offers('/masterdata/modalities')" to="/masterdata/modalities">{{ $t('nav.modalities') }}</router-link>
    </p>

    <div class="card metric-card live-card">
      <span class="metric-label" data-testid="hr-live-label">{{ kindName(activeKind) }} (Live)</span>
      <div class="metric-value" data-testid="hr-live-value">
        {{ bpmDisplay }} <span class="metric-unit">{{ kindUnit(activeKind) }}</span>
      </div>
    </div>

    <div class="card chart-card">
      <Line v-if="hasData" :data="chartData" :options="chartOptions" />
      <div v-else class="chart-empty">
        {{ $t('views.heartrate.placeholder') }}
      </div>
    </div>

    <section class="card record-card" :aria-label="$t('views.biosignal.record_title')">
      <div class="record-head">
        <h2 class="card-title">{{ $t('views.biosignal.record_title') }}</h2>
        <span v-if="recording.streamId" class="badge badge-danger rec-badge" role="status"><AppIcon name="dot" filled :size="12" /> REC {{ formatElapsed(recording.elapsed) }}</span>
      </div>
      <p class="record-hint">{{ $t('views.biosignal.record_hint') }}</p>

      <div class="form-row form-columns">
        <div class="form-group flex-2">
          <label for="hr-session">{{ $t('views.biosignal.session') }} *</label>
          <BaseSearchSelect
            input-id="hr-session"
            v-model="form.session"
            :options="sessionOptions"
            :nullLabel="$t('views.biosignal.choose_session')"
            :disabled="isRecording"
          />
        </div>
        <div class="form-group flex-1">
          <label for="hr-modality">{{ $t('views.biosignal.modality') }} *</label>
          <select id="hr-modality" v-model="form.modality" class="form-control" :disabled="isRecording">
            <option v-for="m in modalities" :key="m.id" :value="m.id">{{ modalityName(m.name, $t) }}<template v-if="m.unit"> ({{ m.unit }})</template></option>
          </select>
        </div>
      </div>

      <div class="form-row form-columns">
        <div class="form-group flex-1">
          <label for="hr-device">{{ $t('views.biosignal.device_setup') }}</label>
          <select id="hr-device" v-model="form.device_instance" class="form-control" :disabled="isRecording || !form.session">
            <option :value="null">{{ $t('views.biosignal.no_device') }}</option>
            <option v-for="d in deviceSetups" :key="d.id" :value="d.id">{{ d.device_name || `#${d.id}` }}</option>
          </select>
        </div>
        <div class="form-group flex-1">
          <label for="hr-source">{{ $t('views.biosignal.source') }}</label>
          <input id="hr-source" v-model="form.source" type="text" maxlength="100" class="form-control" :disabled="isRecording" />
        </div>
      </div>

      <div class="form-group">
        <label for="hr-notes">{{ $t('views.biosignal.notes') }}</label>
        <textarea id="hr-notes" v-model="form.notes" rows="2" class="form-control" :disabled="isRecording"></textarea>
      </div>

      <BaseInputError :message="startError" />

      <div class="record-actions">
        <button v-if="!isRecording" type="button" class="btn-primary" :disabled="!form.session || !form.modality || busy" @click="startRecording">
          <AppIcon name="dot" filled /> {{ $t('views.biosignal.start') }}
        </button>
        <button v-else type="button" class="btn-danger" :disabled="busy" @click="stopRecording">
          <AppIcon name="stop" /> {{ $t('views.biosignal.stop') }}
        </button>
        <label v-if="isDev" class="checkbox-label demo-toggle">
          <input v-model="demoSignal" type="checkbox" /> {{ $t('views.biosignal.demo_signal') }}
        </label>
      </div>

      <dl v-if="recording.streamId" class="record-stats" aria-live="polite">
        <div><dt>{{ $t('views.biosignal.saved') }}</dt><dd>{{ recording.saved }}</dd></div>
        <div><dt>{{ $t('views.biosignal.pending') }}</dt><dd>{{ recording.pending }}</dd></div>
        <div v-if="!isLive"><dt>{{ $t('common.warning') }}</dt><dd class="text-danger">{{ $t('views.biosignal.no_live_data') }}</dd></div>
        <div v-if="recording.sendError"><dt>{{ $t('common.error') }}</dt><dd class="text-danger">{{ $t('views.biosignal.send_error') }}</dd></div>
        <div v-if="recording.dropped"><dt>{{ $t('common.warning') }}</dt><dd class="text-danger">{{ $t('views.biosignal.dropped', { count: recording.dropped }) }}</dd></div>
      </dl>

      <div v-if="sessionStreams.length" class="previous-streams">
        <h3>{{ $t('views.biosignal.previous') }}</h3>
        <ul>
          <li v-for="s in sessionStreams" :key="s.id">
            <strong>{{ modalityName(s.modality_name, $t) }}</strong> · {{ formatDate(s.started_at) }}
            <span v-if="!s.ended_at" class="badge badge-warning">{{ $t('views.biosignal.open') }}</span>
            · {{ $t('views.biosignal.samples_count', { count: s.summary.count }) }}
            <span v-if="s.summary.mean !== null"> · Ø {{ s.summary.mean }} {{ s.unit }}</span>
            <button
              v-if="!s.ended_at && s.id !== recording.streamId"
              type="button" class="btn-link" @click="closeStream(s)"
            >{{ $t('views.biosignal.close_open') }}</button>
            <button
              v-if="s.id !== recording.streamId"
              type="button" class="btn-link btn-link-danger" @click="deleteStream(s)"
            >{{ $t('actions.delete') }}</button>
          </li>
        </ul>
        <router-link v-if="form.session" :to="{ path: '/sessions/reports/single', query: { sessionId: form.session } }" class="report-link">
          {{ $t('views.biosignal.to_report') }} <AppIcon name="arrowRight" />
        </router-link>
      </div>
    </section>

    <details class="dev-details" data-testid="hr-dev">
      <summary>{{ $t('views.heartrate.dev_log_title') }}</summary>
    <div class="terminal-card">
      <div class="terminal-header">
        <h3>{{ $t('views.heartrate.dev_log_title') }}</h3>
        <button type="button" @click="clearLog" class="btn btn-danger btn-small">
           {{ $t('views.heartrate.btn_clear_log') }}
        </button>
      </div>

      <div class="terminal-body">
        <div v-for="(entry, index) in dataLog" :key="index" class="terminal-line">
          <span class="terminal-time">[{{ dataLog.length - index }}]</span>
          <code class="terminal-msg">{{ entry }}</code>
        </div>
        <div v-if="dataLog.length === 0" class="terminal-empty">
          {{ $t('views.heartrate.dev_log_empty') }}
        </div>
      </div>
    </div>
    </details>

  </div>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'
import { ref, computed, onMounted, onUnmounted, watch, reactive } from 'vue';
import { useI18n } from 'vue-i18n';
import { onBeforeRouteLeave } from 'vue-router';
import { Line } from 'vue-chartjs';
import { Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Filler } from 'chart.js';
import api, { reportApiError } from '@/services/api';
import { useFormatters } from '@/composables/useFormatters';
import { modalityName } from '@/utils/modalities'
import { useToast } from '@/composables/useToast';
import { useAuth } from '@/composables/useAuth';
import { useGlobalModal } from '@/composables/useGlobalModal';
import { holdAwake, releaseAwake } from '@/composables/useIdleLogout';
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue';
import BaseInputError from '@/components/ui/BaseInputError.vue';
import { createSampleBuffer, deviceSeconds, formatElapsed, formatSample, sampleKind, sampleValue, MAX_BATCH, PULSE_KIND } from '@/utils/biosignal';
import { useChartColours } from '@/composables/useChartColours';
import { themed } from '@/utils/chartTheme';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Filler);

const { t, locale } = useI18n();
const auth = useAuth();
const { formatDate, formatTime } = useFormatters();
const { showToast } = useToast();
const { requireConfirmation } = useGlobalModal();
const isDev = import.meta.env.DEV;

const FLUSH_MS = 5000;

const isLive = ref(false);
const bpmDisplay = ref('--');
const signals = reactive({});
const activeKind = ref(PULSE_KIND);
const kinds = computed(() => Object.keys(signals));
const showKinds = computed(() => kinds.value.length > 1 || (kinds.value.length === 1 && kinds.value[0] !== PULSE_KIND));
const modalityOf = (kind) => modalities.value.find(m => String(m.identifier || '').toUpperCase() === kind) || null;
const kindName = (kind) => modalityName(modalityOf(kind)?.name, t) || (kind === PULSE_KIND ? t('views.heartrate.graph_label') : kind);
const kindUnit = (kind) => (kind === PULSE_KIND ? 'BPM' : modalityOf(kind)?.unit || '');
const unknownKind = computed(() => kinds.value.includes(activeKind.value) && !modalityOf(activeKind.value));
const dataLog = ref([]);
const hasData = computed(() => chartData.value.labels.length > 0);
let ws = null;
let liveTimeout = null;

const sessions = ref([]);
const modalities = ref([]);
const deviceSetups = ref([]);
const sessionStreams = ref([]);
const form = reactive({ session: null, modality: null, device_instance: null, source: 'Smartwatch (live)', notes: '' });
const recording = reactive({ streamId: null, startedAt: null, elapsed: 0, saved: 0, pending: 0, dropped: 0, sendError: false });
const busy = ref(false);
const startError = ref('');
const demoSignal = ref(false);
const isRecording = computed(() => recording.streamId !== null);
watch(isRecording, (on) => (on ? holdAwake('biosignal') : releaseAwake('biosignal')));
onUnmounted(() => releaseAwake('biosignal'));
let buffer = createSampleBuffer();
let flushTimer = null;
let tickTimer = null;
let demoTimer = null;
let flushing = null;

const sessionOptions = computed(() => sessions.value.map(s => ({
  id: s.id,
  name: [s.subject_identifier, s.event_name, s.event_group_name, s.page_group_name, formatDate(s.start_datetime)]
    .filter(Boolean).join(' · ')
})));

const chartData = ref({
  labels: [],
  datasets: [{
    label: t('views.heartrate.graph_label'),
    backgroundColor: 'rgba(220, 38, 38, 0.1)',
    borderColor: '#dc2626',
    borderWidth: 3,
    pointRadius: 0,
    fill: true,
    tension: 0.4,
    data: []
  }]
});

watch(locale, () => {
  chartData.value.datasets[0].label = kindName(activeKind.value);
  chartData.value = { ...chartData.value };
});

const showKind = (kind) => {
  activeKind.value = kind;
  bpmDisplay.value = formatSample(signals[kind], kind);
  chartData.value = { ...chartData.value, labels: [], datasets: [{ ...chartData.value.datasets[0], label: kindName(kind), data: [] }] };
  const match = modalityOf(kind);
  if (match) form.modality = match.id;
};
const chooseKind = (kind) => {
  if (!isRecording.value && kind !== activeKind.value) showKind(kind);
};

const chartColours = useChartColours();
const chartOptions = computed(() => themed({
  responsive: true,
  maintainAspectRatio: false,
  animation: false,
  scales: {
    y: activeKind.value === PULSE_KIND
      ? { min: 40, max: 180, grid: { color: 'rgba(148, 163, 184, 0.25)' } }
      : { grid: { color: 'rgba(148, 163, 184, 0.25)' } },
    x: { display: false }
  }
}, chartColours.value));

const clearLog = () => { dataLog.value = []; };

const log = (payload) => {
  dataLog.value.unshift(JSON.stringify(payload));
  if (dataLog.value.length > 10) dataLog.value.pop();
};

const handleValue = (payload) => {
  const value = sampleValue(payload);
  if (value === null) return;
  const kind = sampleKind(payload);
  const first = kinds.value.length === 0;
  signals[kind] = value;
  if (first && kind !== activeKind.value && !isRecording.value) showKind(kind);
  isLive.value = true;
  clearTimeout(liveTimeout);
  liveTimeout = setTimeout(() => { isLive.value = false; }, 10000);
  log(payload);
  if (kind !== activeKind.value) return;
  bpmDisplay.value = formatSample(value, kind);

  const labels = [...chartData.value.labels, formatTime(new Date())];
  const data = [...chartData.value.datasets[0].data, value];
  if (labels.length > 300) { labels.shift(); data.shift(); }
  chartData.value = { ...chartData.value, labels, datasets: [{ ...chartData.value.datasets[0], data }] };

  if (isRecording.value) {
    const sample = { timestamp: new Date().toISOString(), value };
    const deviceTime = deviceSeconds(payload);
    if (deviceTime !== null) sample.device_timestamp = deviceTime;
    buffer.add(sample);
    recording.pending = buffer.size;
    recording.dropped = buffer.dropped;
    if (buffer.size >= MAX_BATCH) flush();
  }
};

const connect = () => {
  ws = new WebSocket('ws://localhost:8001/ws/heartrate');

  ws.onmessage = (event) => {
    let payload;
    try { payload = JSON.parse(event.data); } catch { return; }

    if (payload.action === 'session_start') {
      chartData.value = { ...chartData.value, labels: [], datasets: [{ ...chartData.value.datasets[0], data: [] }] };
      log(payload);
      return;
    }
    handleValue(payload);
  };

  ws.onclose = () => {
    isLive.value = false;
    setTimeout(connect, 2000);
  };
};

const loadSessionStreams = async () => {
  if (!form.session) { sessionStreams.value = []; deviceSetups.value = []; return; }
  try {
    const [streams, devices] = await Promise.all([
      api.get('biosignal-streams/', { params: { session: form.session } }),
      api.get('device-instances/', { params: { session: form.session } })
    ]);
    sessionStreams.value = streams.data;
    deviceSetups.value = devices.data;
  } catch (error) { reportApiError(error); }
};

watch(() => form.session, () => {
  form.device_instance = null;
  loadSessionStreams();
});

const flush = async () => {
  if (flushing) return flushing;
  if (!recording.streamId || buffer.size === 0) return;
  const streamId = recording.streamId;
  flushing = (async () => {
    while (buffer.size > 0) {
      const batch = buffer.take(MAX_BATCH);
      try {
        await api.post(`biosignal-streams/${streamId}/samples/`, batch, { hideToast: true, silentErrors: true });
        recording.saved += batch.length;
        recording.sendError = false;
      } catch {
        buffer.putBack(batch);
        recording.sendError = true;
        break;
      }
    }
    recording.pending = buffer.size;
    recording.dropped = buffer.dropped;
  })();
  try { await flushing; } finally { flushing = null; }
};

const startRecording = async () => {
  startError.value = '';
  busy.value = true;
  try {
    const response = await api.post('biosignal-streams/', {
      session: form.session, modality: form.modality, device_instance: form.device_instance,
      source: form.source, notes: form.notes, started_at: new Date().toISOString()
    });
    buffer = createSampleBuffer();
    Object.assign(recording, {
      streamId: response.data.id, startedAt: Date.now(), elapsed: 0, saved: 0, pending: 0, dropped: 0, sendError: false
    });
    flushTimer = setInterval(flush, FLUSH_MS);
    tickTimer = setInterval(() => { recording.elapsed = (Date.now() - recording.startedAt) / 1000; }, 1000);
    loadSessionStreams();
  } catch (error) {
    startError.value = error.response?.data?.device_instance?.[0] || t('views.biosignal.start_error');
  } finally {
    busy.value = false;
  }
};

const stopRecording = async () => {
  busy.value = true;
  clearInterval(flushTimer);
  clearInterval(tickTimer);
  try {
    await flush();
    if (buffer.size > 0) {
      showToast(t('views.biosignal.send_error'), 'error');
      flushTimer = setInterval(flush, FLUSH_MS);
      tickTimer = setInterval(() => { recording.elapsed = (Date.now() - recording.startedAt) / 1000; }, 1000);
      return;
    }
    await api.post(`biosignal-streams/${recording.streamId}/stop/`, null, { hideToast: true });
    showToast(t('views.biosignal.stopped', { count: recording.saved }));
    recording.streamId = null;
    loadSessionStreams();
  } catch (error) {
    reportApiError(error);
  } finally {
    busy.value = false;
  }
};

const closeStream = async (stream) => {
  try {
    await api.post(`biosignal-streams/${stream.id}/stop/`);
    loadSessionStreams();
  } catch (error) { reportApiError(error); }
};

const deleteStream = (stream) => {
  requireConfirmation(async () => {
    try {
      await api.delete(`biosignal-streams/${stream.id}/`);
      loadSessionStreams();
    } catch (error) { reportApiError(error); }
  }, { previewUrl: `biosignal-streams/${stream.id}/delete-preview/` });
};

watch(demoSignal, (on) => {
  clearInterval(demoTimer);
  if (!on) return;
  let phase = 0;
  demoTimer = setInterval(() => {
    phase += 0.15;
    handleValue({ bpm: Math.round(72 + 8 * Math.sin(phase) + Math.random() * 3), timestamp: Date.now(), demo: true });
  }, 1000);
});

const beforeUnload = (event) => {
  if (!isRecording.value) return;
  event.preventDefault();
  event.returnValue = '';
};

onBeforeRouteLeave(() => {
  if (!isRecording.value) return true;
  return window.confirm(t('views.biosignal.leave_confirm'));
});

onMounted(async () => {
  connect();
  window.addEventListener('beforeunload', beforeUnload);
  try {
    const [resSessions, resModalities] = await Promise.all([api.get('sessions/'), api.get('modalities/')]);
    sessions.value = [...resSessions.data].sort((a, b) => String(b.start_datetime).localeCompare(String(a.start_datetime)));
    modalities.value = resModalities.data;
    const hr = modalities.value.find(m => m.identifier === 'HR');
    form.modality = (hr || modalities.value[0] || {}).id ?? null;
  } catch (error) { reportApiError(error); }
});

onUnmounted(async () => {
  window.removeEventListener('beforeunload', beforeUnload);
  clearInterval(demoTimer);
  clearInterval(tickTimer);
  clearInterval(flushTimer);
  clearTimeout(liveTimeout);
  if (ws) {
    ws.onclose = null;
    ws.close();
  }
  if (isRecording.value) {
    await flush();
    try { await api.post(`biosignal-streams/${recording.streamId}/stop/`, null, { hideToast: true, silentErrors: true }); } catch {}
  }
});
</script>

<style scoped>
.heartrate-view { max-width: 1000px; }
.record-card { margin-bottom: var(--space-6); }
.signal-chips { display: flex; flex-wrap: wrap; gap: var(--space-2); margin-bottom: var(--space-4); }
.signal-chip {
  display: inline-flex; align-items: baseline; gap: 6px; padding: 6px 12px; border-radius: 999px; cursor: pointer;
  border: 1px solid var(--border-strong); background: var(--surface); color: var(--text); font: inherit; font-size: var(--fs-sm);
}
.signal-chip.active { border-color: var(--accent); background: var(--accent-subtle); color: var(--accent-text); }
.signal-chip:disabled { opacity: 0.5; cursor: not-allowed; }
.dev-details { margin-top: var(--space-6); }
.dev-details > summary { cursor: pointer; color: var(--text-muted); font-size: var(--fs-sm); margin-bottom: var(--space-3); }
.record-head { display: flex; justify-content: space-between; align-items: center; gap: var(--space-3); padding-bottom: var(--space-3); border-bottom: 1px solid var(--border); }
.card-title { font-size: var(--fs-lg); margin: 0; padding-bottom: 0 !important; border-bottom: none !important; }
.rec-badge { font-variant-numeric: tabular-nums; }
.record-hint { color: var(--text-2); font-size: var(--fs-sm); margin: var(--space-2) 0 var(--space-4); }
.record-actions { display: flex; align-items: center; gap: var(--space-4); flex-wrap: wrap; }
.demo-toggle { display: flex; align-items: center; gap: 6px; font-weight: normal; font-size: var(--fs-sm); color: var(--text-muted); }
.record-stats { display: flex; flex-wrap: wrap; gap: var(--space-5); margin: var(--space-4) 0 0; }
.record-stats dt { font-size: var(--fs-xs); color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.04em; }
.record-stats dd { margin: 0; font-weight: var(--fw-semibold); }
.previous-streams { margin-top: var(--space-5); border-top: 1px solid var(--border); padding-top: var(--space-4); }
.previous-streams h3 { font-size: var(--fs-base); margin: 0 0 var(--space-2); }
.previous-streams ul { margin: 0 0 var(--space-3); padding-left: var(--space-4); font-size: var(--fs-sm); line-height: 1.7; }
.btn-link { background: none; border: none; color: var(--accent-text); cursor: pointer; padding: 0 4px; font-size: var(--fs-sm); }
.btn-link-danger { color: var(--danger-text); }
.report-link { color: var(--accent-text); font-size: var(--fs-sm); }
.live-card { margin-bottom: 30px; }
.metric-unit { font-size: var(--fs-lg); color: var(--text-muted); }
.chart-card { height: 350px; margin-bottom: 30px; padding: 20px; }
.chart-card:has(.chart-empty) { height: auto; }
.chart-empty { text-align: center; padding: var(--space-8) 0; color: var(--text-muted); }
.btn-small { padding: 4px 10px; font-size: var(--fs-sm); }
</style>
