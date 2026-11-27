import { useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import { strings } from '@/locales/fr/PlanningView'
import useAPI from '@/hooks/useAPI'

const activityFilterKeys = ['q', 'state', 'review', 'agent', 'from', 'to']

export async function readPTAActivityCalendar(api, ptaId, filters, signal) {
  const pathname = ApiUrls.ptaActivities(ptaId)
  const shared = Object.fromEntries(
    activityFilterKeys
      .filter((key) => filters[key])
      .map((key) => [key, String(filters[key]).trim()]),
  )
  const params = new URLSearchParams({ limit: '100', ...shared })
  let path = `${pathname}?${params}`
  const visited = new Set()
  const ids = new Set()
  const data = []
  let count
  while (path) {
    signal.throwIfAborted()
    if (visited.has(path)) throw new Error(strings.calendarChanged)
    visited.add(path)
    const page = await api.request(path, { signal })
    if (
      !Number.isInteger(page.count) ||
      page.count < 0 ||
      !Array.isArray(page.data)
    )
      throw new Error(strings.calendarChanged)
    count ??= page.count
    if (page.count !== count) throw new Error(strings.calendarChanged)
    for (const row of page.data) {
      if (!row.id || ids.has(row.id)) throw new Error(strings.calendarChanged)
      ids.add(row.id)
      data.push(row)
    }
    if (data.length > count || (page.next && !page.data.length))
      throw new Error(strings.calendarChanged)
    if (!page.next) break
    const next = new URL(page.next, window.location.origin)
    if (
      next.origin !== window.location.origin ||
      next.pathname !== pathname ||
      !next.searchParams.get('cursor') ||
      next.searchParams.get('limit') !== '100' ||
      Object.entries(shared).some(
        ([key, value]) => (next.searchParams.get(key) || '') !== value,
      ) ||
      activityFilterKeys.some(
        (key) => !shared[key] && next.searchParams.has(key),
      )
    )
      throw new Error(strings.calendarChanged)
    path = next.pathname + next.search
  }
  if (data.length !== count) throw new Error(strings.calendarChanged)
  return { object: 'list', count, data, next: null, previous: null }
}

export function usePTAActivities({
  userId,
  ptaId,
  cursor = '',
  q = '',
  state = '',
  reviewMine = false,
  agent = '',
  from = '',
  to = '',
  calendar = false,
  enabled = true,
  onDenied = () => {},
}) {
  const { api } = useAPI()
  const client = useQueryClient()
  const queryKey = [
    'planning',
    userId,
    'activities',
    ptaId,
    calendar ? 'calendar' : cursor,
    q,
    state,
    reviewMine,
    agent,
    from,
    to,
  ]
  const filters = {
    ...(q ? { q } : {}),
    ...(state ? { state } : {}),
    ...(reviewMine ? { review: 'mine' } : {}),
    ...(agent ? { agent } : {}),
    ...(from ? { from } : {}),
    ...(to ? { to } : {}),
  }
  const list = calendar
    ? null
    : api.list(ApiUrls.ptaActivities(ptaId), {
        ...(cursor ? { cursor } : {}),
        ...filters,
      })

  return useQuery({
    queryKey,
    queryFn: async (context) => {
      try {
        if (calendar)
          return await readPTAActivityCalendar(
            api,
            ptaId,
            filters,
            context.signal,
          )
        const page = await list(context)
        return {
          object: page.object,
          count: page.count,
          data: [...page],
          next: page.next,
          previous: page.previous,
        }
      } catch (problem) {
        if ([403, 404].includes(problem.status))
          client.setQueryData(queryKey, null)
        if (problem.status === 401) await onDenied(problem.status)
        throw problem
      }
    },
    enabled: enabled && Boolean(ptaId),
    retry: false,
  })
}
