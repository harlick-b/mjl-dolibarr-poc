import { useQuery } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import useAPI from '@/hooks/useAPI'

export function usePartnerProjects({
  userId,
  cursor = '',
  enabled = true,
  onDenied = () => {},
}) {
  const { api } = useAPI()
  const queryKey = ['partner-portal', userId, 'projects', cursor]
  const list = api.list(ApiUrls.partnerPortalProjects, {
    ...(cursor ? { cursor } : {}),
  })
  return useQuery({
    queryKey,
    queryFn: async (context) => {
      try {
        return await list(context)
      } catch (error) {
        if ([401, 403, 404].includes(error?.status))
          await onDenied(error.status, queryKey)
        throw error
      }
    },
    enabled,
    retry: false,
  })
}
