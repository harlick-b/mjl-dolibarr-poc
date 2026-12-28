import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { RestClientProvider } from '@/context/RestClientProvider'
import { ApiUrls } from '@/data/ApiUrls'
import { usePTAList } from './usePTAs'

test('a denied PTA list removes every cached page for that user', async () => {
  const denied = Object.assign(new Error('denied'), { status: 403 })
  const api = { list: vi.fn(() => async () => Promise.reject(denied)) }
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const retainedPage = [
    ApiUrls.ptas,
    'agent',
    { projectId: 'project-private', cursor: 'older' },
  ]
  client.setQueryData(retainedPage, [{ id: 'pta-private' }])
  const onDenied = vi.fn()

  const { result } = renderHook(
    () =>
      usePTAList({
        userId: 'agent',
        projectId: 'project-denied',
        onDenied,
      }),
    {
      wrapper: ({ children }) => (
        <QueryClientProvider client={client}>
          <RestClientProvider client={api}>{children}</RestClientProvider>
        </QueryClientProvider>
      ),
    },
  )

  await waitFor(() => expect(onDenied).toHaveBeenCalledWith(403))
  expect(client.getQueryData(retainedPage)).toBeUndefined()
  await waitFor(() => expect(result.current.isError).toBe(true))
  expect(result.current.error.status).toBe(403)
  expect(client.getQueriesData({ queryKey: [ApiUrls.ptas, 'agent'] })).toEqual([
    [
      [
        ApiUrls.ptas,
        'agent',
        { projectId: 'project-denied', cursor: '', all: false },
      ],
      null,
    ],
  ])
})
