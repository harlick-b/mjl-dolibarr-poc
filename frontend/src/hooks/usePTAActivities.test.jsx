import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { RestClientProvider } from '@/context/RestClientProvider'
import { usePTAActivities } from './usePTAActivities'

test('PTA activities use the canonical collection and preserve its page metadata', async () => {
  const page = Object.assign([{ id: 'activity-1' }], {
    object: 'list',
    count: 2,
    next: '/api/v1/ptas/pta-1/activities/?limit=60&cursor=next',
    previous: null,
  })
  const read = vi.fn().mockResolvedValue(page)
  const api = { list: vi.fn(() => read) }
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })

  const { result } = renderHook(
    () =>
      usePTAActivities({
        userId: 'agent-1',
        ptaId: 'pta-1',
        cursor: 'current',
        q: 'école',
        state: 'returned',
        reviewMine: true,
        agent: 'agent-2',
        from: '2028-01-01',
        to: '2028-12-31',
      }),
    {
      wrapper: ({ children }) => (
        <QueryClientProvider client={client}>
          <RestClientProvider client={api}>{children}</RestClientProvider>
        </QueryClientProvider>
      ),
    },
  )

  await waitFor(() => expect(result.current.isSuccess).toBe(true))
  expect(api.list).toHaveBeenCalledWith('/api/v1/ptas/pta-1/activities/', {
    cursor: 'current',
    q: 'école',
    state: 'returned',
    review: 'mine',
    agent: 'agent-2',
    from: '2028-01-01',
    to: '2028-12-31',
  })
  expect(result.current.data).toEqual({
    object: 'list',
    count: 2,
    data: [{ id: 'activity-1' }],
    next: '/api/v1/ptas/pta-1/activities/?limit=60&cursor=next',
    previous: null,
  })
})
