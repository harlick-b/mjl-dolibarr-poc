import { useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import useAPI from '@/hooks/useAPI'

export function useActivity({
  userId,
  activityId,
  enabled = true,
  onDenied = () => {},
}) {
  const { api } = useAPI()
  const client = useQueryClient()
  const queryKey = ['planning', userId, 'activity', activityId]
  const retrieve = api.retrieve(ApiUrls.activities, activityId)

  return useQuery({
    queryKey,
    queryFn: async (context) => {
      try {
        return await retrieve(context)
      } catch (problem) {
        if ([403, 404].includes(problem.status)) {
          client.setQueryData(queryKey, null)
          for (const resource of ['activity-history', 'documents']) {
            const dependent = ['planning', userId, resource, activityId]
            await client.cancelQueries({ queryKey: dependent })
            client.removeQueries({ queryKey: dependent })
          }
        }
        if (problem.status === 401) await onDenied(problem.status)
        throw problem
      }
    },
    enabled: enabled && Boolean(activityId),
    retry: false,
  })
}
