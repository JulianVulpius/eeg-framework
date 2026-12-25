import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import api from '@/services/api'
import { PULSE_KIND } from '@/utils/signals/biosignal'
import { modalityName } from '@/utils/signals/modalities'

export function useSignalKinds () {
  const { t } = useI18n()
  const modalities = ref([])

  const loadModalities = async () => {
    try { modalities.value = (await api.get('modalities/')).data } catch {}
  }
  const modalityOf = (kind) => modalities.value.find(modality => String(modality.identifier || '').toUpperCase() === kind) || null
  const kindName = (kind) => (kind === PULSE_KIND ? t('signals.pulse') : modalityName(modalityOf(kind)?.name, t) || kind)
  const kindUnit = (kind) => (kind === PULSE_KIND ? 'bpm' : modalityOf(kind)?.unit || '')

  return { modalities, loadModalities, modalityOf, kindName, kindUnit }
}
