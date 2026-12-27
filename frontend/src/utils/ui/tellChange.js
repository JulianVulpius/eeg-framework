export const tellChange = (element) => element?.dispatchEvent(new Event('change', { bubbles: true }))
