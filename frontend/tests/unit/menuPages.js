import { menuStructure } from '@/config/menuConfig'

const pagesOf = (item) => (item.pages ? item.pages.flatMap(pagesOf).concat(item.match ? [item] : []) : [item])

export const menuPages = menuStructure.flatMap(section => section.items.flatMap(pagesOf))
export const menuRoutes = [...new Set(menuPages.map(page => page.route))]
