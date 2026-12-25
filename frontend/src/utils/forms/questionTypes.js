export const QUESTION_TYPES = Object.freeze([
  { id: 'SCALE', icon: 'sliders', labelKey: 'views.metadata.type_scale' },
  { id: 'CHOICE', icon: 'circle', labelKey: 'views.metadata.type_choice' },
  { id: 'MULTI_CHOICE', icon: 'checkSquare', labelKey: 'views.metadata.type_multi_choice' },
  { id: 'STRING', icon: 'text', labelKey: 'views.metadata.type_string' },
  { id: 'INTEGER', icon: 'calc', labelKey: 'views.metadata.type_integer' },
  { id: 'FLOAT', icon: 'calc', labelKey: 'views.metadata.type_float' },
  { id: 'BOOLEAN', icon: 'swap', labelKey: 'views.metadata.type_boolean' },
  { id: 'RANKING', icon: 'sort', labelKey: 'views.metadata.type_ranking' },
  { id: 'DATE', icon: 'calendar', labelKey: 'views.metadata.type_date' },
  { id: 'DATETIME', icon: 'calendar', labelKey: 'views.metadata.type_datetime' },
  { id: 'JSON', icon: 'layers', labelKey: 'views.metadata.type_json' }
])
export const NEW_QUESTION_TYPES = Object.freeze(QUESTION_TYPES.filter(type => type.id !== 'JSON'))
export const questionType = (id) => QUESTION_TYPES.find(type => type.id === id) || { id, icon: 'info', labelKey: '' }
export const questionTypeName = (id, t) => (questionType(id).labelKey ? t(questionType(id).labelKey) : String(id || ''))
