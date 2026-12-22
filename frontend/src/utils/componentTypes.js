export const STANDARD_TYPE_NAMES = {
  TEXT_BLOCK: 'Text',
  METADATA_FORM: 'Questionnaire',
  RECORDING_UPLOAD: 'Recording Upload',
  DEVICE_SETUP: 'Device Setup',
  MEDIA: 'Media',
  DOCUMENT: 'Document',
  GALLERY: 'Gallery',
  PRESENTATION: 'Presentation',
  ADDON: 'Add-on'
}

export function componentTypeKey (type) {
  const standard = STANDARD_TYPE_NAMES[type?.identifier]
  return standard && String(type.name ?? '').trim() === standard ? `component_types.${type.identifier}` : ''
}

export function componentTypeName (type, t) {
  const key = componentTypeKey(type)
  return key ? t(key) : String(type?.name ?? '')
}
