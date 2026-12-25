export function hasSeveralCreators (items) {
  const names = new Set()
  for (const item of items || []) names.add(String(item?.creator || ''))
  return names.size > 1
}
