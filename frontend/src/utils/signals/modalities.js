export const STANDARD_MODALITY_NAMES = {
  EEG: 'EEG',
  HR: 'Heart rate',
  PPG: 'PPG',
  EDA: 'Electrodermal activity',
  RESP: 'Respiration',
  MOTION: 'Motion',
  EYE: 'Eye tracking',
  OTHER: 'Other'
}

const IDENTIFIER_OF = Object.fromEntries(Object.entries(STANDARD_MODALITY_NAMES).map(([identifier, name]) => [name, identifier]))

export function modalityKey (name) {
  const identifier = IDENTIFIER_OF[String(name ?? '').trim()]
  return identifier ? `modalities.${identifier}` : ''
}

export function modalityName (name, t) {
  const key = modalityKey(name)
  return key ? t(key) : String(name ?? '')
}

export const withModalityName = (text, t) => text.replace(/^[^·]+(?= · )/, name => modalityName(name, t))
