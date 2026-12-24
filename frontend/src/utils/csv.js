const FORMULA = /^'*[=+\-@\t\r]/
const NUMBER = /^[+-]?(\d+([.,]\d*)?|[.,]\d+)([eE][+-]?\d+)?$/

const numberText = (value) => String(Number(value.toPrecision(10))).replace('.', ',')

export function csvCell (value) {
  if (value === null || value === undefined) return ''
  let text = typeof value === 'number' ? (Number.isFinite(value) ? numberText(value) : '') : String(value)
  if (typeof value !== 'number' && text.length > 1 && FORMULA.test(text) && !NUMBER.test(text)) text = `'${text}`
  return /[";\n\r]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text
}

export const csvText = (rows) => `\uFEFF${rows.map(row => row.map(csvCell).join(';')).join('\r\n')}\r\n`

export const tableToCsv = (table, labelOf = (column) => column.label) => csvText([
  table.columns.map(labelOf),
  ...table.rows.map(row => table.columns.map(column => row[column.key]))
])
