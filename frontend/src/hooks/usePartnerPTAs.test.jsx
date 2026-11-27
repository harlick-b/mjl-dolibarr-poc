import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { RestClientProvider } from '@/context/RestClientProvider'
import { usePartnerPTAs } from './usePartnerPTAs'

test('Partner PTAs read the canonical project collection', async () => {
  const page = Object.assign(
    [
      {
        id: 'pta-1',
        year: 2027,
        metrics: {
          pta_id: 'pta-1',
          as_of: '2026-11-27T10:00:00+00:00',
          physical: { closed_activities: 0, approved_activities: 1 },
          financial: { closed_spending: '0', approved_allocation: '100000' },
        },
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
    () => usePartnerPTAs({ userId: 'partner-user', projectId: 'project-1' }),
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
  expect(list).toHaveBeenCalledWith(
    '/api/v1/partner-portal/projects/project-1/ptas',
    {},
  )
  expect(read).toHaveBeenCalledWith(
    expect.objectContaining({ signal: expect.any(AbortSignal) }),
  )
})
