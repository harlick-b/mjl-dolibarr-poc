import { useQuery } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import useAPI from '@/hooks/useAPI'

export function useAuditGroupEvents({
  userId,
  recordType,
  recordId,
  cursor = '',
  enabled = false,
  onDenied,
}) {
  const { api } = useAPI()
  const resource =
    recordType && recordId
      ? ApiUrls.auditGroupEvents(recordType, recordId)
      : ApiUrls.auditGroups
  const list = api.list(resource, cursor ? { cursor } : {})
  return useQuery({
    enabled: enabled && Boolean(recordType && recordId),
    placeholderData: (previous, previousQuery) => {
      const previousKey = previousQuery?.queryKey || []
      return previousKey[1] === userId &&
        previousKey[2] === recordType &&
        previousKey[3] === recordId
        ? previous
        : undefined
    },
    queryKey: ['audit-group-events', userId, recordType, recordId, cursor],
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
