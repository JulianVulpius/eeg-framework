import { ref } from 'vue'

const isSame = (a, b) => String(a) === String(b)
const nameIn = (list, id) => list.find(entry => isSame(entry.id, id))?.name || ''

export function useStudyLists () {
  const events = ref([])
  const groups = ref([])
  const phases = ref([])

  const set = (allEvents, allGroups, allPhases) => {
    events.value = [...allEvents].sort((a, b) => Number(Boolean(a.is_practice)) - Number(Boolean(b.is_practice)))
    groups.value = allGroups
    phases.value = allPhases
  }

  return {
    events, set,
    groupsOf: (eventId) => groups.value.filter(group => isSame(group.event, eventId)),
    phasesOf: (eventId) => {
      const ids = events.value.find(event => isSame(event.id, eventId))?.page_groups || []
      return phases.value.filter(phase => ids.includes(phase.id))
    },
    eventName: (id) => nameIn(events.value, id),
    groupName: (id) => nameIn(groups.value, id),
    phaseName: (id) => nameIn(phases.value, id)
  }
}
