import { useMutation, useQuery } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import { roleLabels } from '@/features/auth/session/authorization'
import useAPI from '@/hooks/useAPI'

function validProfile(result) {
  return (
    result &&
    typeof result.email === 'string' &&
    Boolean(roleLabels[result.role]) &&
    ['full_name', 'first_name', 'last_name'].every(
      (key) => result[key] === null || typeof result[key] === 'string',
    )
  )
}

export function useProfile({ userId, csrf, invalidMessage }) {
  const { api } = useAPI()
  const query = useQuery({
    queryKey: [ApiUrls.profile, userId],
    queryFn: async ({ signal }) => {
      const result = await api.request(`${ApiUrls.profile}/`, { signal })
      if (!validProfile(result)) throw new Error(invalidMessage)
      return result
    },
  })
  const mutation = useMutation({
    meta: { localError: true },
    mutationFn: ({ body, signal }) =>
      api.request(`${ApiUrls.profile}/`, {
        method: 'PATCH',
        body,
        csrf,
        signal,
      }),
  })

  return {
    query,
    update: mutation.mutateAsync,
    isUpdating: mutation.isPending,
  }
}
