import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { launchRequest, nextInLine, plannedRows } from '@/utils/sessions/sessionPlan'

export function useNextSession (sessionId, scope) {
  const router = useRouter()
  const auth = useAuth()
  const next = ref(null)
  const isStarting = ref(false)
  const read = async (path, params) => (await api.get(path, { params, silentErrors: true })).data

  const find = async () => {
    const session = await read(`sessions/${sessionId}/`)
    const event = session.event
    const [sessions, statuses, groups, assignments, subjects] = await Promise.all([
      read('sessions/', { event }), read('sessions/status/', { event }), read('event-management/groups/', { event }),
      read('event-management/subject-assignments/', { event }), read('subjects/')
    ])
    const identifiers = new Map(subjects.map(person => [person.id, person.identifier]))
    const rows = plannedRows({ assignments, groups, sessions, statuses, events: [{ id: event }], study: event })
      .filter(row => identifiers.has(row.subjectId) && auth.can('sessions', 'edit', { event, group: row.eventGroupId }))
      .map(row => ({ ...row, identifier: identifiers.get(row.subjectId), location: session.location }))
    next.value = nextInLine(rows, session)
  }

  const start = async () => {
    if (isStarting.value) return
    isStarting.value = true
    const { eventId, identifier } = next.value
    try {
      const { status, data } = await api.post('sessions/', launchRequest(next.value), { hideToast: true })
      if (status === 201) router.push({ path: '/sessions/runner', query: { sessionId: data.id, scope } })
      else router.push({ path: '/sessions/list', query: { study: eventId, q: identifier } })
    } catch (error) {
      reportApiError(error)
    } finally {
      isStarting.value = false
    }
  }

  onMounted(() => find().catch(error => console.warn('The next session is not known:', error)))
  return { next, isStarting, start }
}
