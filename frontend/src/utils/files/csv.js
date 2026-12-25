const FORMULA = /^'*[=+\-@\t\r]/
const NUMBER = /^[+-]?(\d+([.,]\d*)?|[.,]\d+)([eE][+-]?\d+)?$/

const numberText = (value) => String(Number(value.toPrecision(10))).replace('.', ',')

const quoted = (text) => (/[";\n\r]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text)

export function csvCell (value) {
  if (value === null || value === undefined) return ''
  if (typeof value === 'number') return Number.isFinite(value) ? quoted(numberText(value)) : ''
  const text = String(value)
  return quoted(text.length > 1 && FORMULA.test(text) && !NUMBER.test(text) ? `'${text}` : text)
}

export const csvText = (rows) => `\uFEFF${rows.map(row => row.map(csvCell).join(';')).join('\r\n')}\r\n`

export const tableToCsv = (table, labelOf = (column) => column.label) => csvText([
  table.columns.map(labelOf),
  ...table.rows.map(row => table.columns.map(column => row[column.key]))
])
