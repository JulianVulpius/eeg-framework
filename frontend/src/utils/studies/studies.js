export function onlyStudy (studies) {
  const real = (Array.isArray(studies) ? studies : []).filter(study => !study.is_practice)
  return real.length === 1 ? real[0].id : null
}
