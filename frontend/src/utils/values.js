export const isGiven = (value) => value !== '' && value !== null && value !== undefined
export const numberOrNull = (value) => (isGiven(value) && !Number.isNaN(Number(value)) ? Number(value) : null)
export const finiteOrNull = (value) => {
  const number = Number(value ?? NaN)
  return Number.isFinite(number) ? number : null
}
export const twoDigits = (number) => String(number).padStart(2, '0')
export const isSame = (one, other) => String(one) === String(other)
export const listOf = (data) => (Array.isArray(data) ? data : [])
export const withSwapped = (list, at, step) => {
  const to = at + step
  if (at < 0 || to < 0 || to >= list.length) return list
  const swapped = [...list]
  ;[swapped[at], swapped[to]] = [swapped[to], swapped[at]]
  return swapped
}
export const wait = (milliseconds) => new Promise(resolve => setTimeout(resolve, milliseconds))
