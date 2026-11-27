import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { RestClientProvider } from '@/context/RestClientProvider'
import { ApiUrls } from '@/data/ApiUrls'
import { usePartnerDocuments } from './usePartnerDocuments'

test('Partner documents read the canonical Activity collection', async () => {
  const page = Object.assign(
    [{ id: 'file-1', name: 'photo.png', media_type: 'image/png', size: 12 }],
    { object: 'list', count: 1, next: null, previous: null },
  )
  const read = vi.fn(() => Promise.resolve(page))
  const list = vi.fn(() => read)
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const { result } = renderHook(
    () =>
      usePartnerDocuments({
        userId: 'partner-user',
        activityId: 'activity/1',
      }),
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
    ApiUrls.partnerPortalActivityDocuments('activity/1'),
    {},
  )
  expect(read).toHaveBeenCalledWith(
    expect.objectContaining({ signal: expect.any(AbortSignal) }),
  )
})

test('Partner document denial reports the exact scoped key and settles delivery', async () => {
  const error = Object.assign(new Error('missing'), { status: 404 })
  const read = vi.fn(() => Promise.reject(error))
  const onDenied = vi.fn()
  const onSettled = vi.fn()
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const { result } = renderHook(
    () =>
      usePartnerDocuments({
        userId: 'partner-user',
        activityId: 'activity-1',
        onDenied,
        onSettled,
      }),
    {
      wrapper: ({ children }) => (
        <QueryClientProvider client={client}>
          <RestClientProvider client={{ list: vi.fn(() => read) }}>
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
    'documents',
    'activity-1',
    '',
  ])
  expect(onSettled).toHaveBeenCalledOnce()
})
