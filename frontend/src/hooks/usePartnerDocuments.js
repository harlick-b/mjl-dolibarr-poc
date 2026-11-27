import { useQuery } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import useAPI from '@/hooks/useAPI'

export function usePartnerDocuments({
  userId,
  activityId,
  cursor = '',
  enabled = true,
  onDenied = () => {},
  onSettled = () => {},
}) {
  const { api } = useAPI()
  const queryKey = ['partner-portal', userId, 'documents', activityId, cursor]
  const list = api.list(ApiUrls.partnerPortalActivityDocuments(activityId), {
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
      } finally {
        onSettled()
      }
    },
    enabled: enabled && Boolean(activityId),
    retry: false,
    gcTime: 0,
  })
}
