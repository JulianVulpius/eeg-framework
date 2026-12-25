export const withName = (entries, text) => entries.filter(entry => String(entry.name ?? '').toLowerCase().includes(text.trim().toLowerCase()))

export const plainName = (name) => String(name || '').replace(/^(Vorlage|Template)(?:: | – )(Experiment:? )?/, '')
