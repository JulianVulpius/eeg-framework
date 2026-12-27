export const fullName = (person) => [person?.firstname, person?.lastname].filter(Boolean).join(' ')

export const nameWithIdentifier = (person) => (fullName(person) ? `${person.identifier} (${fullName(person)})` : person.identifier)

export const GENDERS = Object.freeze({ M: 'master_data.gender_male', F: 'master_data.gender_female', O: 'master_data.gender_other' })
