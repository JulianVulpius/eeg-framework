import { computed, ref } from 'vue'
import { useFormatters } from '@/composables/useFormatters'
import api from '@/services/api'
import { sessionLabel } from '@/utils/files/recordingMatch'

const SOURCES = {
  playlists: 'playlists/', groups: 'triggers/groups/', definitions: 'triggers/definitions/', hotkeys: 'triggers/hotkeys/',
  stimuli: 'stimuli/', sessions: 'sessions/', playlistCategories: 'category/playlist/', groupCategories: 'category/trigger-group/'
}

const withCategory = (entries, categories) => entries.map(entry => (
  { ...entry, also: categories.find(category => category.id === entry.category)?.name || '' }))

export function useDeskLists () {
  const { formatDate } = useFormatters()
  const lists = Object.fromEntries(Object.keys(SOURCES).map(name => [name, ref([])]))

  const load = async () => {
    const answers = await Promise.all(Object.values(SOURCES).map(url => api.get(url)))
    Object.values(lists).forEach((list, index) => { list.value = answers[index].data })
  }

  const playlistOptions = computed(() => withCategory(lists.playlists.value, lists.playlistCategories.value))
  const groupOptions = computed(() => withCategory(lists.groups.value, lists.groupCategories.value))
  const sessionOptions = computed(() => lists.sessions.value.map(session => ({
    id: session.id,
    event: session.event,
    name: sessionLabel(session, formatDate)
  })))

  const find = (name, id) => lists[name].value.find(entry => entry.id === id)
  const nameOf = (name, id) => find(name, id)?.name || ''

  return { ...lists, load, find, nameOf, playlistOptions, groupOptions, sessionOptions }
}
