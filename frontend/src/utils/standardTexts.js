export const STANDARD_DESCRIPTIONS = {
  component_types: {
    TEXT_BLOCK: 'A formatted text: a welcome, an instruction, a debriefing.',
    METADATA_FORM: 'A form (Metadata Group) the subject or the team fills in; the answers are saved with the session.',
    RECORDING_UPLOAD: 'A slot of the session for the file of a measurement (EEG, heart rate or another recording).',
    DEVICE_SETUP: 'Set up the planned devices of the phase (channel quality, settings) without an upload.',
    MEDIA: 'Shows an image or plays audio / video from the media library.',
    DOCUMENT: 'Shows a document (e.g. a PDF with participant information) from the media library; optionally the reader confirms having read it.',
    GALLERY: 'Shows several images from the media library as a grid or a slideshow.',
    ADDON: 'Own building block written as one HTML file (e.g. by an AI from the template in the app); runs sealed off in the runner, stores its results like questionnaire answers and may send triggers.'
  },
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
