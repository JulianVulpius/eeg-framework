export const MAIL_STATUSES = ['saved', 'sent', 'printed', 'disabled', 'no_address', 'failed']

export function mailStatusText(mail, t) {
  if (!mail) return ''
  const key = MAIL_STATUSES.includes(mail.status) ? mail.status : 'failed'
  return t(`mail.result.${key}`, { to: mail.to || '', error: mail.error || '' })
}

export const mailToastType = (mail) => {
  if (!mail) return 'info'
  if (mail.status === 'failed') return 'error'
  if (mail.status === 'no_address' || mail.status === 'disabled') return 'warning'
  return 'success'
}
