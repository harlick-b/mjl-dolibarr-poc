import { useQuery } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import useAPI from '@/hooks/useAPI'

export function usePartnerProfile({
  userId,
  enabled = true,
  onDenied = () => {},
}) {
  const { api } = useAPI()
  const queryKey = [ApiUrls.partnerPortalProfile, userId]
  return useQuery({
    queryKey,
    queryFn: async ({ signal }) => {
      try {
        return await api.request(`${ApiUrls.partnerPortalProfile}/`, { signal })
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
