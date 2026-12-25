<template>
  <div class="my-data">
    <h1 class="page-title">{{ $t('my_data.title') }}</h1>
    <p class="page-lead">{{ $t('my_data.hint') }}</p>

    <div v-if="loading" class="text-muted">{{ $t('common.loading') }}</div>

    <template v-else-if="data">
      <section class="card block" data-tour="my-sessions">
        <h2 class="block-title">{{ $t('my_data.sessions') }}</h2>
        <p v-if="openCount" class="open-note">{{ $t('my_data.open_count', { count: openCount }) }}</p>
        <table v-if="data.sessions.length" class="data-table">
          <thead>
            <tr>
              <th>{{ $t('my_data.date') }}</th>
              <th>{{ $t('my_data.study') }}</th>
              <th>{{ $t('my_data.appointment') }}</th>
              <th>{{ $t('admin.status') }}</th>
              <th class="actions-column">{{ $t('actions.actions') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in data.sessions" :key="row.id">
              <td>{{ formatDate(row.start_datetime) }}</td>
              <td>{{ row.event_name }}</td>
              <td>{{ $t('my_data.appointment_n', { n: row.phase_order }) }}</td>
              <td>
                <span class="badge" :class="statusClass(row.status)">{{ $t(`my_data.status.${row.status}`) }}</span>
                <small v-if="row.status === 'open' && row.pages_total" class="text-muted d-block">
                  {{ $t('my_data.pages_done', { done: row.pages_done, total: row.pages_total }) }}
                </small>
              </td>
              <td class="actions-cell">
                <div class="row-actions">
                  <router-link
                    v-if="row.status === 'open'"
                    :to="{ path: '/my-data/fill', query: { sessionId: row.id } }"
                    class="btn-primary btn-sm no-underline"
                  >{{ row.pages_done ? $t('my_data.continue') : $t('my_data.fill_in') }}</router-link>
                  <button
                    v-if="row.subject_entry && row.status !== 'nothing'" type="button" class="btn-secondary btn-sm"
                    @click="showAnswers(row)"
                  >{{ $t('my_data.my_answers') }}</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
        <p v-else class="text-muted">{{ $t('my_data.no_sessions') }}</p>
      </section>

      <div class="two-columns">
        <section class="card block" data-tour="my-profile">
          <h2 class="block-title">{{ $t('my_data.profile') }}</h2>
          <dl class="facts">
            <dt>{{ $t('master_data.identifier') }}</dt><dd><strong>{{ data.profile.identifier }}</strong></dd>
            <dt>{{ $t('master_data.firstname') }}</dt><dd>{{ data.profile.firstname || '-' }}</dd>
            <dt>{{ $t('master_data.lastname') }}</dt><dd>{{ data.profile.lastname || '-' }}</dd>
            <dt>{{ $t('master_data.birthday') }}</dt><dd>{{ formatDay(data.profile.birthday) }}</dd>
            <dt>{{ $t('master_data.gender') }}</dt><dd>{{ genderLabel(data.profile.gender) }}</dd>
          </dl>
          <p class="hint">{{ $t('my_data.profile_hint') }}</p>
        </section>

        <section class="card block">
          <h2 class="block-title">{{ $t('my_data.studies') }}</h2>
          <ul v-if="data.studies.length" class="plain-list">
            <li v-for="study in data.studies" :key="study.id">{{ study.name }}</li>
          </ul>
          <p v-else class="text-muted">{{ $t('my_data.no_studies') }}</p>
        </section>

        <section v-if="(data.forms || []).length" class="card block" data-tour="my-forms">
          <h2 class="block-title">{{ $t('my_data.forms') }}</h2>
          <div v-for="(form, index) in data.forms" :key="index" class="answer-form">
            <h3 class="answer-title">{{ form.form }}</h3>
            <dl class="facts">
              <template v-for="(item, i) in form.answers" :key="i">
                <dt>{{ item.question }}</dt>
                <dd><strong>{{ formatAnswer(item.data_type, item.value, t, null, locale) }}</strong></dd>
              </template>
            </dl>
          </div>
          <p class="hint">{{ $t('my_data.forms_hint') }}</p>
        </section>
      </div>
    </template>

    <BaseModal :isOpen="!!answers" :title="$t('my_data.my_answers')" @close="answers = null">
      <template v-if="answers">
        <p class="hint">{{ answers.session.event_name }} · {{ $t('my_data.appointment_n', { n: answers.session.phase_order }) }}</p>
        <div v-for="(form, index) in answers.forms" :key="index" class="answer-form">
          <h3 class="answer-title">{{ form.name }}</h3>
          <dl class="facts">
            <template v-for="(item, i) in form.answers" :key="i">
              <dt>{{ item.question }}</dt>
              <dd><strong>{{ formatAnswer(item.type, item.answer, t, null, locale) }}</strong></dd>
            </template>
          </dl>
        </div>
        <p v-if="!answers.forms.length" class="text-muted">{{ $t('my_data.no_answers') }}</p>
      </template>
      <div class="modal-actions">
        <button type="button" class="btn-primary" @click="answers = null">{{ $t('actions.close') }}</button>
      </div>
    </BaseModal>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import BaseModal from '@/components/ui/BaseModal.vue'
import { useFormatters } from '@/composables/useFormatters'
import { formatAnswer } from '@/utils/forms/metadataValues'

const { t, locale } = useI18n()
const { formatDate, formatDay } = useFormatters()

const data = ref(null)
const loading = ref(true)
const answers = ref(null)

const openCount = computed(() => (data.value?.sessions || []).filter(session => session.status === 'open').length)

const statusClass = (status) => ({
  open: 'badge-warning', done: 'badge-success', team: 'badge-neutral', nothing: 'badge-neutral'
}[status] || 'badge-neutral')

const genderLabel = (code) => ({
  M: t('master_data.gender_male'), F: t('master_data.gender_female'), O: t('master_data.gender_other')
}[code] || '-')

const load = async () => {
  try {
    data.value = (await api.get('my/data/')).data
  } catch (error) {
    reportApiError(error)
  } finally {
    loading.value = false
  }
}

const showAnswers = async (row) => {
  try {
    answers.value = (await api.get(`my/sessions/${row.id}/answers/`)).data
  } catch (error) { reportApiError(error) }
}

onMounted(load)
</script>

<style scoped>
.block { padding: var(--space-5); margin-bottom: var(--space-5); }
.block-title { font-size: var(--fs-lg); margin: 0 0 var(--space-3); }
.open-note { color: var(--warning-text); font-weight: var(--fw-medium); margin: 0 0 var(--space-3); }
.two-columns { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: var(--space-5); }
.two-columns .block { margin-bottom: 0; }
.facts { display: grid; grid-template-columns: max-content 1fr; gap: 6px var(--space-4); margin: 0; }
.facts dt { color: var(--text-2); font-size: var(--fs-sm); }
.facts dd { margin: 0; }
.hint { font-size: var(--fs-xs); color: var(--text-muted); margin: var(--space-3) 0 0; }
.plain-list { margin: 0; padding-left: 1.2em; }
.row-actions { display: flex; gap: var(--space-2); justify-content: flex-end; flex-wrap: wrap; }
.answer-form { margin-bottom: var(--space-4); }
.answer-title { font-size: var(--fs-base); margin: 0 0 var(--space-2); }
</style>
