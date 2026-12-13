const LOCAL_HOSTS = ['localhost', '127.0.0.1', '::1', '[::1]']

export function engineBaseUrl (configured, pageHost) {
  const url = new URL(configured || 'http://localhost:8001/')
  if (LOCAL_HOSTS.includes(url.hostname) && pageHost && !LOCAL_HOSTS.includes(pageHost)) url.hostname = pageHost
  return url.toString().replace(/\/?$/, '/')
}
