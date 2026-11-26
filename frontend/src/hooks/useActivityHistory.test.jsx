import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { RestClientProvider } from '@/context/RestClientProvider'
import { ApiUrls } from '@/data/ApiUrls'
import {
  activityHistoryPath,
  activityHistoryUrl,
  useActivityHistory,
} from './useActivityHistory'

test('Activity History uses its canonical list resource and retains cursor metadata', async () => {
  const page = Object.assign([{ id: 12, label: 'Activité clôturée' }], {
    object: 'list',
    count: 1,
    next: 'https://mjl.test/api/v1/activities/activity-1/history/?cursor=next-page',
    previous: null,
  })
  const list = vi.fn(() => async () => page)
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const { result } = renderHook(
    () =>
      useActivityHistory({
        userId: 'agent-1',
        activityId: 'activity-1',
        cursor: 'cursor-1',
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
  expect(activityHistoryUrl('activity-1')).toBe(
    `${ApiUrls.activities}/activity-1/history`,
  )
  expect(activityHistoryPath('activity-1')).toBe(
    '/activities/activity-1/history/',
  )
  expect(list).toHaveBeenCalledWith(
    `${ApiUrls.activities}/activity-1/history`,
    { cursor: 'cursor-1' },
  )
  expect(result.current.data).toBe(page)
})

test('an Activity History denial clears every cached cursor page', async () => {
  const list = vi.fn(() => async () => {
    throw Object.assign(new Error('Denied'), { status: 403 })
  })
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const rootKey = ['planning', 'agent-1', 'activity-history', 'activity-1']
  client.setQueryData([...rootKey, 'older'], [{ id: 10 }])
  client.setQueryData([...rootKey, 'newer'], [{ id: 12 }])
  const { result } = renderHook(
    () =>
      useActivityHistory({
        userId: 'agent-1',
        activityId: 'activity-1',
        cursor: 'current',
      }),
    {
      wrapper: ({ children }) => (
        <QueryClientProvider client={client}>
          <RestClientProvider client={{ list }}>{children}</RestClientProvider>
        </QueryClientProvider>
      ),
    },
  )

  await waitFor(() => expect(result.current.isError).toBe(true))
  expect(client.getQueryData([...rootKey, 'older'])).toBeNull()
  expect(client.getQueryData([...rootKey, 'newer'])).toBeNull()
})

test('an expired Activity History session notifies the workspace owner', async () => {
  const list = vi.fn(() => async () => {
    throw Object.assign(new Error('Expired'), { status: 401 })
  })
  const onDenied = vi.fn()
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const { result } = renderHook(
    () =>
      useActivityHistory({
        userId: 'agent-1',
        activityId: 'activity-1',
        onDenied,
      }),
    {
      wrapper: ({ children }) => (
        <QueryClientProvider client={client}>
          <RestClientProvider client={{ list }}>{children}</RestClientProvider>
        </QueryClientProvider>
      ),
    },
  )

  await waitFor(() => expect(result.current.isError).toBe(true))
  expect(onDenied).toHaveBeenCalledOnce()
})
