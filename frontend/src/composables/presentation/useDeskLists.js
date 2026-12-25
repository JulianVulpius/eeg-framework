import { computed, ref } from 'vue'
import { useFormatters } from '@/composables/useFormatters'
import api from '@/services/api'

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
    name: [session.subject_identifier, session.event_name, session.event_group_name, session.page_group_name, formatDate(session.start_datetime)]
      .filter(Boolean).join(' · ')
  })))

  const find = (name, id) => lists[name].value.find(entry => entry.id === id)
  const nameOf = (name, id) => find(name, id)?.name || ''

  return { ...lists, load, find, nameOf, playlistOptions, groupOptions, sessionOptions }
}
