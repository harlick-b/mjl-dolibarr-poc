import { useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import useAPI from '@/hooks/useAPI'

export function useDashboardRead({
  userId,
  resource = '',
  params = {},
  enabled = true,
}) {
  const { api } = useAPI()
  const client = useQueryClient()
  const queryKey = ['planning', userId, 'dashboard', resource, params]
  return useQuery({
    queryKey,
    enabled: enabled && Boolean(userId),
    refetchOnMount: resource === 'attention' ? 'always' : true,
    queryFn: async ({ signal }) => {
      const query = new URLSearchParams(
        Object.entries(params).filter(
          ([, value]) => value !== '' && value !== undefined && value !== null,
        ),
      )
      try {
        return await api.request(
          `${{ '': ApiUrls.dashboard, options: ApiUrls.dashboardOptions, contributions: ApiUrls.dashboardContributions, attention: ApiUrls.dashboardAttention }[resource]}?${query}`,
          { signal },
        )
      } catch (error) {
        if ([403, 404].includes(error?.status)) {
          const protectedQueries = [
            {
              queryKey: ['planning', userId],
              predicate: (entry) =>
                JSON.stringify(entry.queryKey) !== JSON.stringify(queryKey),
            },
            { queryKey: ['execution', userId] },
            { queryKey: [ApiUrls.projects, userId] },
            { queryKey: [ApiUrls.ptas, userId] },
          ]
          await Promise.all(
            protectedQueries.map((filter) => client.cancelQueries(filter)),
          )
          protectedQueries.forEach((filter) => {
            client.setQueriesData(filter, null)
            client.removeQueries(filter)
          })
          client.setQueryData(queryKey, null)
        }
        throw error
      }
    },
  })
}
