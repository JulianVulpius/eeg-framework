export const isGiven = (value) => value !== '' && value !== null && value !== undefined
export const numberOrNull = (value) => (isGiven(value) && !Number.isNaN(Number(value)) ? Number(value) : null)
export const isSame = (one, other) => String(one) === String(other)
export const listOf = (data) => (Array.isArray(data) ? data : [])
export const wait = (milliseconds) => new Promise(resolve => setTimeout(resolve, milliseconds))
