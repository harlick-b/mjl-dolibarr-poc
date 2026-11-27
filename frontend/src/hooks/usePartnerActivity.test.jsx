import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { RestClientProvider } from '@/context/RestClientProvider'
import { ApiUrls } from '@/data/ApiUrls'
import { usePartnerActivity } from './usePartnerActivity'

test('Partner Activity reads the canonical detail resource', async () => {
  const activity = {
    id: 'activity-1',
    reference: 'ACT-001',
    name: 'Activité',
  }
  const read = vi.fn(() => Promise.resolve(activity))
  const retrieve = vi.fn(() => read)
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const { result } = renderHook(
    () =>
      usePartnerActivity({
        userId: 'partner-user',
        activityId: 'activity-1',
      }),
    {
      wrapper: ({ children }) => (
        <QueryClientProvider client={client}>
          <RestClientProvider client={{ retrieve }}>
            {children}
          </RestClientProvider>
        </QueryClientProvider>
      ),
    },
  )

  await waitFor(() => expect(result.current.isSuccess).toBe(true))
  expect(result.current.data).toEqual(activity)
  expect(retrieve).toHaveBeenCalledWith(
    ApiUrls.partnerPortalActivitiesResource,
    'activity-1',
    {},
  )
  expect(read).toHaveBeenCalledWith(
    expect.objectContaining({ signal: expect.any(AbortSignal) }),
  )
})

test('Partner Activity hands a scoped denial to protected cache cleanup', async () => {
  const denied = Object.assign(new Error('denied'), { status: 404 })
  const read = vi.fn(() => Promise.reject(denied))
  const retrieve = vi.fn(() => read)
  const onDenied = vi.fn(() => Promise.resolve())
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const { result } = renderHook(
    () =>
      usePartnerActivity({
        userId: 'partner-user',
        activityId: 'activity-1',
        onDenied,
      }),
    {
      wrapper: ({ children }) => (
        <QueryClientProvider client={client}>
          <RestClientProvider client={{ retrieve }}>
            {children}
          </RestClientProvider>
        </QueryClientProvider>
      ),
    },
  )

  await waitFor(() => expect(result.current.isError).toBe(true))
  expect(onDenied).toHaveBeenCalledWith(404, [
    'partner-portal',
    'partner-user',
    'detail',
    'activity-1',
  ])
})
