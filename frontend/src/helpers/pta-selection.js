const key = (user, section) => `mjl.pta-selection:${user?.id || ''}:${section}`

export function readPTASelection(user, section) {
  if (!user?.id) return null
  try {
    const value = JSON.parse(localStorage.getItem(key(user, section)) || 'null')
    return value?.project && value?.pta
      ? { project: String(value.project), pta: String(value.pta) }
      : null
  } catch {
    return null
  }
}

export function writePTASelection(user, section, selection) {
  if (!user?.id || !selection?.project || !selection?.pta) return
  try {
    localStorage.setItem(
      key(user, section),
      JSON.stringify({
        project: String(selection.project),
        pta: String(selection.pta),
      }),
    )
  } catch {
    /* Optional preference: navigation remains fully usable. */
  }
}

export function clearPTASelection(user, section) {
  if (!user?.id) return
  try {
    localStorage.removeItem(key(user, section))
  } catch {
    /* Optional preference. */
  }
}
