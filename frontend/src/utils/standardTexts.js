export const STANDARD_DESCRIPTIONS = {
  modalities: {
    EEG: 'Electroencephalography (usually recorded as a file by the EEG software).',
    HR: 'Beats per minute, e.g. from a smartwatch or chest strap.',
    PPG: 'Photoplethysmography (raw pulse wave of optical sensors).',
    EDA: 'Skin conductance.',
    RESP: 'Breathing rate.',
    MOTION: 'Acceleration / movement.',
    EYE: 'Gaze or pupil data.',
    OTHER: 'Any other signal.'
  },
  roles: {
    admin: 'May do everything. Cannot be changed or deleted.',
    study_lead: 'Plans and runs studies, manages subjects, stimuli and forms.',
    experimenter: 'Runs sessions, adds subjects, reads everything a session needs.',
    analyst: 'Reads reports, exports data and builds own analyses; changes no research data.'
  }
}

export function standardDescriptionKey (kind, identifier, description) {
  const standard = STANDARD_DESCRIPTIONS[kind]?.[identifier]
  return standard && String(description ?? '').trim() === standard ? `standard_descriptions.${kind}.${identifier}` : ''
}

export function standardDescription (kind, identifier, description, t) {
  const key = standardDescriptionKey(kind, identifier, description)
  return key ? t(key) : String(description ?? '')
}
