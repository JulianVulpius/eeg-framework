export const pathOnly = (address) => String(address || '').split(/[?#]/)[0].replace(/\/+$/, '') || '/'

export const isUnder = (path, start) => path === start || path.startsWith(`${start}/`)
