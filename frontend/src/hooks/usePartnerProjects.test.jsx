import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { RestClientProvider } from '@/context/RestClientProvider'
import { ApiUrls } from '@/data/ApiUrls'
import { usePartnerProjects } from './usePartnerProjects'

test('Partner projects read the canonical paginated collection', async () => {
  const page = Object.assign(
    [
      {
        id: 'project-1',
        reference: 'PRJ-001',
        name: 'Projet',
        state: 'active',
      },
    ],
    { object: 'list', count: 1, next: null, previous: null },
  )
  const read = vi.fn(() => Promise.resolve(page))
  const list = vi.fn(() => read)
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const { result } = renderHook(
    () => usePartnerProjects({ userId: 'partner-user' }),
    {
      wrapper: ({ children }) => (
        <QueryClientProvider client={client}>
          <RestClientProvider client={{ list }}>{children}</RestClientProvider>
        </QueryClientProvider>
      ),
    },
  )

  await waitFor(() => expect(result.current.isSuccess).toBe(true))
  expect(result.current.data).toEqual(page)
  expect(list).toHaveBeenCalledWith(ApiUrls.partnerPortalProjects, {})
  expect(read).toHaveBeenCalledWith(
    expect.objectContaining({ signal: expect.any(AbortSignal) }),
  )
})
