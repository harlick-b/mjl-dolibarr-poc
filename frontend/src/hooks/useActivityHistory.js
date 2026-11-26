import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import useAPI from '@/hooks/useAPI'

export const activityHistoryUrl = (activityId) =>
  `${ApiUrls.activities}/${encodeURIComponent(activityId)}/history`

export const activityHistoryPath = (activityId) =>
  `${activityHistoryUrl(activityId).slice('/api/v1'.length)}/`

export function useActivityHistory({
  userId,
  activityId,
  cursor = '',
  enabled = true,
  onDenied,
}) {
  const { api } = useAPI()
  const rootKey = ['planning', userId, 'activity-history', activityId]
  const params = { ...(cursor ? { cursor } : {}) }
  const list = api.list(activityHistoryUrl(activityId), params)
  return useQuery({
    enabled,
    placeholderData: keepPreviousData,
    queryKey: [...rootKey, cursor],
    queryFn: async ({ client, ...context }) => {
      try {
        return await list(context)
      } catch (error) {
        if ([403, 404].includes(error.status))
          client.setQueriesData({ queryKey: rootKey }, null)
        if (error.status === 401) onDenied?.()
        throw error
      }
    },
    retry: false,
  })
}
