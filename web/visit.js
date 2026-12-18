function visitStep(old, now, action) {
  const visitGap = 30 * 60 * 1000
  const previous = old !== null && typeof old === 'object' && !Array.isArray(old) ? old : {}
  const valid = Number.isSafeInteger(previous.n) && previous.n > 0 &&
    Number.isSafeInteger(previous.at) && previous.at >= 0
  const state = {
    n: valid ? previous.n : 0,
    at: valid ? previous.at : null,
    seen: previous.seen === true,
    declined: previous.declined === true || action === 'decline',
    has: previous.has === true || action === 'contact'
  }
  let invite = false
  if (action === 'visit') {
    if (state.at === null || now - state.at > visitGap) {
      state.n = Math.min(state.n + 1, Number.MAX_SAFE_INTEGER)
      invite = state.n === 2 && !state.seen && !state.declined && !state.has
      if (invite) {
        state.seen = true
      }
    }
    state.at = state.at === null ? now : Math.max(state.at, now)
  }
  return {state, invite}
}
