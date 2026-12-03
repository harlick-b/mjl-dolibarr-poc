import { useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import useAPI from '@/hooks/useAPI'

export function useAssignmentAgents({
  userId,
  q = '',
  cursor = '',
  limit = 60,
  enabled = true,
  onUnauthorized = () => {},
  onUnavailable = () => {},
  role = 'AGENT_SAISIE',
}) {
  const { api } = useAPI()
  const client = useQueryClient()
  const resourceKey = [ApiUrls.assignmentAgents, userId]
  const queryKey = [...resourceKey, { q, cursor, limit, role }]
  const list = api.list(ApiUrls.assignmentAgents, {
    limit,
    ...(q ? { q } : {}),
    ...(cursor ? { cursor } : {}),
    role,
  })
  return useQuery({
    queryKey,
    queryFn: async (context) => {
      try {
        return await list(context)
      } catch (problem) {
        if (problem.status === 401) await onUnauthorized(problem.status)
        if ([403, 404].includes(problem.status)) {
          const current = client.getQueryCache().find({ queryKey, exact: true })
          const sibling = (query) => query !== current
          await client.cancelQueries({
            queryKey: resourceKey,
            predicate: sibling,
          })
          client.removeQueries({ queryKey: resourceKey, predicate: sibling })
          client.setQueryData(queryKey, null)
          await onUnavailable(problem.status, queryKey)
        }
        throw problem
      }
    },
    enabled,
    retry: false,
  })
}
