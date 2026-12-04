import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import useAPI from '@/hooks/useAPI'

export function useAuditGroups({
  userId,
  cursor = '',
  filters = {},
  enabled = true,
  onDenied,
}) {
  const { api } = useAPI()
  const params = { ...filters, ...(cursor ? { cursor } : {}) }
  const list = api.list(ApiUrls.auditGroups, params)
  return useQuery({
    enabled,
    placeholderData: keepPreviousData,
    queryKey: ['audit-groups', userId, params],
    queryFn: async (context) => {
      try {
        return await list(context)
      } catch (error) {
        if ([401, 403, 404].includes(error.status)) onDenied?.(error)
        throw error
      }
    },
  })
}
