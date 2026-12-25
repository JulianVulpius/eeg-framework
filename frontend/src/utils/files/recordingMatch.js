export const RECORDING_KINDS = '.xdf,.csv,.bdf,.edf'

export const foreignName = (named, own) => (!own || !named?.length || named.includes(own) ? '' : named[0])

export const targetLabel = (session, dayOf) =>
  [session.subject_identifier, session.page_group_name, dayOf(session.start_datetime), session.event_name].filter(Boolean).join(' · ')

export const sessionLabel = (session, dateOf) =>
  [session.subject_identifier, session.event_name, session.event_group_name, session.page_group_name, dateOf(session.start_datetime)]
    .filter(Boolean).join(' · ')
