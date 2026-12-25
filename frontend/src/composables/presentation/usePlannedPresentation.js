import { computed, ref } from 'vue'
import api from '@/services/api'
import { choosePlanned } from '@/utils/sessions/presentationFlow'

export function usePlannedPresentation ({ session, playlist, group, lists, locked, firstPlace }) {
  const plan = ref(null)
  const state = ref('ready')
  const suggested = ref(null)
  const place = ref(firstPlace)
  const filled = { playlist: null, group: null }

  const wanted = computed(() => choosePlanned(plan.value?.planned || [], { playlist: playlist.value, ...place.value }))
  const current = computed(() => (wanted.value?.playlist === playlist.value ? wanted.value : null))
  const otherPlaylist = computed(() => {
    const differs = wanted.value && playlist.value && wanted.value.playlist !== playlist.value
    return differs ? lists.nameOf('playlists', wanted.value.playlist) : ''
  })
  const otherGroup = computed(() => {
    if (!wanted.value?.trigger_group || otherPlaylist.value || !group.value) return ''
    return wanted.value.trigger_group === group.value ? '' : lists.nameOf('groups', wanted.value.trigger_group)
  })

  const fill = (target, key, name, id) => {
    if (!id || !lists.find(name, id)) return
    if (target.value && target.value !== filled[key]) return
    target.value = id
    filled[key] = id
  }

  const load = async () => {
    plan.value = null
    suggested.value = null
    const id = session.value
    state.value = id ? 'loading' : 'ready'
    if (!id) return
    try {
      const { data } = await api.get(`sessions/${id}/presentation/`, { silentErrors: true })
      if (id !== session.value) return
      plan.value = data
      state.value = 'ready'
    } catch {
      if (id === session.value) state.value = 'failed'
      return
    }
    choose()
  }

  const choose = () => {
    const { planned, last } = plan.value
    if (locked.value || (place.value.next && planned.every(entry => entry.shown))) return
    const entry = choosePlanned(planned, place.value) || last
    if (!entry) return
    if (!planned.length) suggested.value = entry.playlist
    fill(group, 'group', 'groups', entry.trigger_group)
    fill(playlist, 'playlist', 'playlists', entry.playlist)
  }

  const goOn = async () => {
    if (plan.value?.planned.length < 2) return
    place.value = { next: true }
    await load()
  }

  return { plan, state, suggested, current, otherPlaylist, otherGroup, load, goOn }
}
