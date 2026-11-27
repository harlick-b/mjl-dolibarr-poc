import { useQuery } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import useAPI from '@/hooks/useAPI'

export function usePartnerActivity({
  userId,
  activityId,
  enabled = true,
  onDenied = () => {},
}) {
  const { api } = useAPI()
  const queryKey = ['partner-portal', userId, 'detail', activityId]
  const retrieve = api.retrieve(
    ApiUrls.partnerPortalActivitiesResource,
    activityId,
    {},
  )
  return useQuery({
    queryKey,
    queryFn: async (context) => {
      try {
        return await retrieve(context)
      } catch (error) {
        if ([401, 403, 404].includes(error?.status))
          await onDenied(error.status, queryKey)
        throw error
      }
    },
    enabled: enabled && Boolean(activityId),
    retry: false,
  })
}
