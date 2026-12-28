import { ref } from 'vue'
import api from '@/services/api'

export function useAppointmentDevices ({ sessionId, eventId, eventGroupId, pageGroupId }) {
  const planned = ref([])
  const setups = ref([])
  const loading = ref(true)

  const setupsFor = (device) => setups.value.filter(setup => setup.device_model === device?.device_model_id)

  const load = async () => {
    const phase = eventGroupId ? { phase__event_group: eventGroupId } : { phase__event_group__event: eventId }
    try {
      if (!eventId || !pageGroupId) return
      const [devices, used] = await Promise.all([
        api.get('event-management/phase-device-configs/', { params: { phase__page_group: pageGroupId, ...phase } }),
        api.get('device-instances/', { params: { session: sessionId } })
      ])
      planned.value = devices.data
      setups.value = used.data
    } catch (error) { console.error(error) } finally {
      loading.value = false
    }
  }

  const addDevice = (device) => { planned.value.push(device) }
  const addSetup = (setup) => { setups.value.push(setup) }

  return { planned, loading, setupsFor, load, addDevice, addSetup }
}
