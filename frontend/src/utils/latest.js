export const latestOnly = () => {
  let turn = 0
  return () => {
    const mine = ++turn
    return () => mine === turn
  }
}
