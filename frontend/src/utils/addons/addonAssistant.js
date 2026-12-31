const WISH_MIN = 15
export const SAMPLE_MAX = 3000

export const sampleTable = (language = 'de') => {
  const english = String(language).toLowerCase().startsWith('en')
  const columns = [
    { key: 'proband', label: english ? 'Subject' : 'Proband', type: 'text' },
    { key: 'gruppe', label: english ? 'Group' : 'Gruppe', type: 'text' },
    { key: 'wert_a', label: english ? 'Value A' : 'Wert A', type: 'number' },
    { key: 'wert_b', label: english ? 'Value B' : 'Wert B', type: 'number' }
  ]
  const rows = [
    { proband: 'P-001', gruppe: 'A', wert_a: 12, wert_b: 3.5 },
    { proband: 'P-002', gruppe: 'A', wert_a: 18, wert_b: 4 },
    { proband: 'P-003', gruppe: 'B', wert_a: 9, wert_b: null },
    { proband: 'P-004', gruppe: 'B', wert_a: 24, wert_b: 6.25 },
    { proband: 'P-005', gruppe: 'A', wert_a: 15, wert_b: 5 },
    { proband: 'P-006', gruppe: 'B', wert_a: 21, wert_b: 2.75 }
  ]
  return { columns, rows }
}

export const wishReady = (form) => String(form?.wish || '').trim().length >= WISH_MIN

export function wishText (form, language = 'de') {
  const english = String(language).toLowerCase().startsWith('en')
  const wish = String(form?.wish || '').trim()
  const source = form?.kind === 'source'
  const parts = [wish]
  if (source) {
    parts.push(english
      ? 'Kind of add-on: "kind": "source". It reads files the person chooses and turns them into one table.'
      : 'Art des Add-ons: "kind": "source". Es liest Dateien ein, die die Person auswählt, und macht daraus eine Tabelle.')
    const sample = String(form?.sample || '').trim().slice(0, SAMPLE_MAX)
    if (sample) {
      parts.push(
        `${english ? 'This is how the first lines of such a file look:' : 'So sehen die ersten Zeilen einer solchen Datei aus:'}\n<<<\n${sample}\n>>>`
      )
    }
  } else {
    parts.push(
      english
        ? 'Kind of add-on: "kind": "step". It gets the table of the block above and returns a new table. The column to work on is chosen by the person in a setting of the type "column".'
        : 'Art des Add-ons: "kind": "step". Es bekommt die Tabelle des Bausteins darüber und gibt eine neue Tabelle zurück. Mit welcher Spalte gerechnet wird, wählt die Person in einer Einstellung vom Typ "column".'
    )
  }
  return parts.join('\n\n')
}

export function problemForAi (problem, language = 'de') {
  const english = String(language).toLowerCase().startsWith('en')
  const text = String(problem || '').trim()
  return english
    ? `The app reports this problem with your add-on:\n\n${text}\n\nPlease correct the file and answer again only with the complete HTML file, from <!DOCTYPE html> to </html>.`
    : `Die App meldet dieses Problem mit deinem Add-on:\n\n${text}\n\nBitte korrigiere die Datei und antworte wieder nur mit der vollständigen HTML-Datei, von <!DOCTYPE html> bis </html>.`
}
