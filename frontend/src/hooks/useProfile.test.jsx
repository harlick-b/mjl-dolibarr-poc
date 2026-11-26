import { act, renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { RestClientProvider } from '@/context/RestClientProvider'
import { ApiUrls } from '@/data/ApiUrls'
import { useProfile } from './useProfile'

const profile = {
  full_name: 'Jean de Souza',
  first_name: 'Jean',
  last_name: 'de Souza',
  email: 'actor@example.test',
  role: 'AGENT_SAISIE',
}

test('profile reads and updates the canonical protected resource', async () => {
  const request = vi
    .fn()
    .mockResolvedValueOnce(profile)
    .mockResolvedValueOnce({ ...profile, first_name: 'Jeanne' })
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  const { result } = renderHook(
    () =>
      useProfile({
        userId: 'actor',
        csrf: 'csrf-token',
        invalidMessage: 'Profil indisponible.',
      }),
    {
      wrapper: ({ children }) => (
        <QueryClientProvider client={client}>
          <RestClientProvider client={{ request }}>
            {children}
          </RestClientProvider>
        </QueryClientProvider>
      ),
    },
  )

  await waitFor(() => expect(result.current.query.isSuccess).toBe(true))
  expect(request).toHaveBeenNthCalledWith(1, `${ApiUrls.profile}/`, {
    signal: expect.any(AbortSignal),
  })

  await act(() =>
    result.current.update({
      body: {
        first_name: 'Jeanne',
        last_name: 'de Souza',
        expected: {
          full_name: profile.full_name,
          first_name: profile.first_name,
          last_name: profile.last_name,
        },
      },
      signal: new AbortController().signal,
    }),
  )
  expect(request).toHaveBeenNthCalledWith(2, `${ApiUrls.profile}/`, {
    method: 'PATCH',
    body: expect.objectContaining({ first_name: 'Jeanne' }),
    csrf: 'csrf-token',
    signal: expect.any(AbortSignal),
  })
})
