import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { RestClientProvider } from '@/context/RestClientProvider'
import { ApiUrls } from '@/data/ApiUrls'
import { usePartnerActivities } from './usePartnerActivities'

test('Partner Activities read the canonical PTA collection', async () => {
  const page = Object.assign(
    [
      {
        id: 'activity-1',
        reference: 'ACT-001',
        name: 'Activité',
        planned_start: '2027-01-01',
        planned_end: '2027-02-01',
        allocation: '100000',
        state: 'approved',
        approved_revision: 1,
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
    () => usePartnerActivities({ userId: 'partner-user', ptaId: 'pta-1' }),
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
    ApiUrls.partnerPortalActivities('pta-1'),
    {},
  )
  expect(read).toHaveBeenCalledWith(
    expect.objectContaining({ signal: expect.any(AbortSignal) }),
  )
})
