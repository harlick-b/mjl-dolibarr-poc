import { act, renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { RestClientProvider } from '@/context/RestClientProvider'
import { ApiUrls } from '@/data/ApiUrls'
import { useNotifications } from './useNotifications'

test('the notification hook keeps cursor metadata and marks one item read', async () => {
  const page = Object.assign([{ id: 'notice-1', version: 1 }], {
    count: 2,
    next: 'https://mjl.test/api/v1/notifications/?cursor=next',
    previous: null,
  })
  const list = vi.fn(() => async () => page)
  const request = vi.fn(async () => ({ id: 'notice-1', version: 2 }))
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })

  const { result } = renderHook(
    () =>
      useNotifications({
        userId: 'agent-1',
        csrf: 'csrf',
        cursor: 'cursor-1',
      }),
    {
      wrapper: ({ children }) => (
        <QueryClientProvider client={client}>
          <RestClientProvider client={{ list, request }}>
            {children}
          </RestClientProvider>
        </QueryClientProvider>
      ),
    },
  )

  await waitFor(() => expect(result.current.query.isSuccess).toBe(true))
  expect(list).toHaveBeenCalledWith(ApiUrls.notifications, {
    cursor: 'cursor-1',
    state: 'all',
    limit: 60,
  })
  expect(result.current.query.data).toBe(page)

  await act(async () => {
    await result.current.markRead(page[0])
  })
  expect(request).toHaveBeenCalledWith(
    '/api/v1/notifications/notice-1/',
    expect.objectContaining({
      method: 'PATCH',
      csrf: 'csrf',
      body: { expected_version: 1 },
    }),
  )
})

test('closing notifications cancels completion after the read refresh', async () => {
  const page = Object.assign([{ id: 'notice-1', version: 1 }], {
    count: 1,
    next: null,
    previous: null,
  })
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const { result, unmount } = renderHook(
    () => useNotifications({ userId: 'agent-1', csrf: 'csrf' }),
    {
      wrapper: ({ children }) => (
        <QueryClientProvider client={client}>
          <RestClientProvider
            client={{
              list: vi.fn(() => async () => page),
              request: vi.fn(async () => ({ id: 'notice-1', version: 2 })),
            }}
          >
            {children}
          </RestClientProvider>
        </QueryClientProvider>
      ),
    },
  )
  await waitFor(() => expect(result.current.query.isSuccess).toBe(true))

  let finishRefresh
  const refresh = new Promise((resolve) => {
    finishRefresh = resolve
  })
  const invalidate = vi
    .spyOn(client, 'invalidateQueries')
    .mockImplementation(() => refresh)
  let readPromise
  act(() => {
    readPromise = result.current.markRead(page[0])
  })
  await waitFor(() => expect(invalidate).toHaveBeenCalled())
  const rejection = expect(readPromise).rejects.toMatchObject({
    name: 'AbortError',
  })

  unmount()
  await act(async () => finishRefresh())
  await rejection
})

test('a scoped denial redacts every active notification page for that user', async () => {
  const denied = Object.assign(new Error('denied'), { status: 403 })
  let rejectUnread
  const unread = new Promise((_, reject) => {
    rejectUnread = reject
  })
  const currentPage = Object.assign([{ id: 'current-notice' }], {
    count: 1,
    next: null,
    previous: null,
  })
  const list = vi.fn(
    (_resource, params) => async () =>
      params.state === 'unread' ? unread : currentPage,
  )
  const onDenied = vi.fn()
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const stalePage = [
    ApiUrls.notifications,
    'agent-1',
    { cursor: 'stale', state: 'all', limit: 60 },
  ]
  const otherUserPage = [
    ApiUrls.notifications,
    'agent-2',
    { cursor: '', state: 'unread', limit: 1 },
  ]
  client.setQueryData(stalePage, [{ id: 'stale-notice' }])
  client.setQueryData(otherUserPage, [{ id: 'other-notice' }])

  const { result } = renderHook(
    () => ({
      all: useNotifications({
        userId: 'agent-1',
        csrf: 'csrf',
      }),
      unread: useNotifications({
        userId: 'agent-1',
        csrf: 'csrf',
        state: 'unread',
        limit: 1,
        onDenied,
      }),
    }),
    {
      wrapper: ({ children }) => (
        <QueryClientProvider client={client}>
          <RestClientProvider client={{ list, request: vi.fn() }}>
            {children}
          </RestClientProvider>
        </QueryClientProvider>
      ),
    },
  )

  await waitFor(() => expect(result.current.all.query.isSuccess).toBe(true))
  await act(async () => rejectUnread(denied))
  await waitFor(() => expect(result.current.unread.query.isError).toBe(true))
  expect(result.current.all.isDenied).toBe(true)
  expect(result.current.all.query.data).toBeNull()
  expect(client.getQueryData(stalePage)).toBeUndefined()
  expect(client.getQueryData(otherUserPage)).toEqual([{ id: 'other-notice' }])
  expect(onDenied).toHaveBeenCalledWith(403)
})
