export const fullName = (person) => [person?.firstname, person?.lastname].filter(Boolean).join(' ')

export const nameWithIdentifier = (person) => (fullName(person) ? `${person.identifier} (${fullName(person)})` : person.identifier)

const folded = (text) => String(text ?? '').normalize('NFC').replace(/\p{Cf}/gu, '').trim().replace(/\s+/g, ' ').toLowerCase()
export const personWith = (identifier, people) => {
  const wanted = folded(identifier)
  return (wanted && people.find(person => folded(person.identifier) === wanted)) || null
}

export const GENDERS = Object.freeze({ M: 'master_data.gender_male', F: 'master_data.gender_female', O: 'master_data.gender_other' })
