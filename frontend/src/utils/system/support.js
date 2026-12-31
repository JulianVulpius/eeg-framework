export const DEMO_ACTIONS = ['create', 'reset', 'delete']
export const HELP_PACKAGE_FALLBACK = 'EEG-Framework-Help-Package.zip'

export function labNetworkLinks(user) {
  const network = user && user.lab_network
  if (!network || !network.on || !Array.isArray(network.addresses)) return []
  return network.addresses.filter(address => typeof address === 'string' && /^https?:\/\/[^\s/"'<>]+(:\d+)?\/?$/.test(address))
}

export function labNetworkOn(user) {
  return Boolean(user && user.lab_network && user.lab_network.on)
}

export function helpPackageFileName(header) {
  const text = String(header || '')
  const quoted = /filename="([^"]+)"/i.exec(text)
  const plain = /filename=([^;\s]+)/i.exec(text)
  const name = (quoted && quoted[1]) || (plain && plain[1]) || ''
  return /^EEG-Framework-Help-Package[\w.-]*\.zip$/.test(name) ? name : HELP_PACKAGE_FALLBACK
}
