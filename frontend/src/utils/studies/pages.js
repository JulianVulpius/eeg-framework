export const PAGE_SCOPES = Object.freeze(['ALL', 'SUBJECT', 'ADMIN'])

export const sessionsOf = (appointments) => appointments.reduce((sum, appointment) => sum + (appointment.session_count || 0), 0)
