import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { RestClientProvider } from '@/context/RestClientProvider'
import { ApiUrls } from '@/data/ApiUrls'
import { usePartnerProfile } from './usePartnerProfile'

test('Partner profile reads the canonical protected resource', async () => {
  const profile = { id: 'partner-1', name: 'Partenaire Démonstration' }
  const request = vi.fn(() => Promise.resolve(profile))
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const { result } = renderHook(
    () => usePartnerProfile({ userId: 'partner-user' }),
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

  await waitFor(() => expect(result.current.isSuccess).toBe(true))
  expect(result.current.data).toEqual(profile)
  expect(request).toHaveBeenCalledWith(`${ApiUrls.partnerPortalProfile}/`, {
    signal: expect.any(AbortSignal),
  })
})
