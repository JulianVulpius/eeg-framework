export const helpTopics = [
  ['/', 'einstieg-der-weg-zur-ersten-studie'],
  ['/account', '1-erste-schritte'],
  ['/guides', '1a-kurze-anleitungen'],
  ['/events', '3-eine-studie-aufbauen-studienleitung'],
  ['/stimuli', '3-eine-studie-aufbauen-studienleitung'],
  ['/triggers', '3-eine-studie-aufbauen-studienleitung'],
  ['/masterdata', '3c-stammdaten-und-kategorien'],
  ['/categories', '3c-stammdaten-und-kategorien'],
  ['/metadata', '4-formulare-und-zusatzangaben'],
  ['/sessions/launcher', '5-eine-sitzung-durchfuhren-versuchsleitung'],
  ['/sessions/runner', '5-eine-sitzung-durchfuhren-versuchsleitung'],
  ['/sessions/control', '5-eine-sitzung-durchfuhren-versuchsleitung'],
  ['/sessions/heartrate', '5-eine-sitzung-durchfuhren-versuchsleitung'],
  ['/sessions/lsl', '5-eine-sitzung-durchfuhren-versuchsleitung'],
  ['/sessions/take-home', '5a-fragebogen-fur-zu-hause'],
  ['/sessions/history', '6-nach-der-sitzung-verlauf-berichte-export-import'],
  ['/sessions/reports', '6-nach-der-sitzung-verlauf-berichte-export-import'],
  ['/sessions/export', '6-nach-der-sitzung-verlauf-berichte-export-import'],
  ['/sessions/import', '6-nach-der-sitzung-verlauf-berichte-export-import'],
  ['/sessions/analysis', '7-auswertung'],
  ['/sessions/analysis/builder', '7a-analyse-baukasten'],
  ['/admin', '8-administration'],
  ['/admin/backups', '9-sicherung-und-wiederherstellung'],
  ['/admin/server', '9b-mehrere-laborrechner-mit-einem-server'],
  ['/admin/tests', '8a-testzentrum'],
  ['/my-data', '11-meine-daten-probanden']
]

export function helpAnchorFor (path) {
  const route = String(path || '/')
  if (route === '/help' || route.startsWith('/help/')) return null
  let best = null
  for (const [start, anchor] of helpTopics) {
    const fits = start === '/' ? true : (route === start || route.startsWith(`${start}/`))
    if (fits && (!best || start.length > best[0].length)) best = [start, anchor]
  }
  return best ? best[1] : null
}
