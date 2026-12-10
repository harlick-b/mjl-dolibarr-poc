export function activeCorrection(request) {
  if (request?.state !== 'returned') return null
  const decision = [...(request.decisions || [])]
    .reverse()
    .find((entry) => entry.outcome === 'returned' && entry.reason)
  return decision
    ? {
        ...decision,
        actor_name: decision.actor_name,
        actor_role: decision.actor_role,
      }
    : null
}
