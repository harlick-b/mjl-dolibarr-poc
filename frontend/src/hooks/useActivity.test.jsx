import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { RestClientProvider } from '@/context/RestClientProvider'
import { ApiUrls } from '@/data/ApiUrls'
import { useActivity } from './useActivity'

function wrapper(api, client) {
  return ({ children }) => (
    <QueryClientProvider client={client}>
      <RestClientProvider client={api}>{children}</RestClientProvider>
    </QueryClientProvider>
  )
}

test('Activity detail uses the canonical retrieve resource', async () => {
  const retrieve = vi.fn(() => async () => ({ id: 'activity-1' }))
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const { result } = renderHook(
    () => useActivity({ userId: 'agent-1', activityId: 'activity-1' }),
    { wrapper: wrapper({ retrieve }, client) },
  )

  await waitFor(() => expect(result.current.isSuccess).toBe(true))
  expect(retrieve).toHaveBeenCalledWith(ApiUrls.activities, 'activity-1')
  expect(result.current.data).toEqual({ id: 'activity-1' })
})

test('an Activity denial clears its retained detail, History and documents', async () => {
  const denied = Object.assign(new Error('Denied'), { status: 404 })
  const retrieve = vi.fn(() => async () => Promise.reject(denied))
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const detailKey = ['planning', 'agent-1', 'activity', 'activity-1']
  const historyKey = [
    'planning',
    'agent-1',
    'activity-history',
    'activity-1',
    'older',
  ]
  const documentsKey = [
    'planning',
    'agent-1',
    'documents',
    'activity-1',
    'older',
  ]
  client.setQueryData(detailKey, { id: 'activity-1', name: 'Private' })
  client.setQueryData(historyKey, [{ id: 1 }])
  client.setQueryData(documentsKey, { data: [{ id: 'document-1' }] })

  const { result } = renderHook(
    () => useActivity({ userId: 'agent-1', activityId: 'activity-1' }),
    { wrapper: wrapper({ retrieve }, client) },
  )

  await waitFor(() => expect(result.current.isError).toBe(true))
  expect(client.getQueryData(detailKey)).toBeNull()
  expect(client.getQueryData(historyKey)).toBeUndefined()
  expect(client.getQueryData(documentsKey)).toBeUndefined()
})
