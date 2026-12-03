import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { RestClientProvider } from '@/context/RestClientProvider'
import { ApiUrls } from '@/data/ApiUrls'
import { useAssignmentAgents } from './useAssignmentAgents'

test('assignment Agents use the canonical searchable collection', async () => {
  const page = Object.assign(
    [{ id: 'agent-1', email: 'agent@example.test', full_name: 'Aïcha' }],
    {
      object: 'list',
      count: 1,
      next: 'https://mjl.test/api/v1/assignment-agents/?cursor=next',
      previous: null,
    },
  )
  const read = vi.fn(() => Promise.resolve(page))
  const list = vi.fn(() => read)
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const { result } = renderHook(
    () =>
      useAssignmentAgents({
        userId: 'supervisor-1',
        q: 'aïcha',
        cursor: 'cursor-1',
        limit: 10,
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
  expect(result.current.data).toBe(page)
  expect(list).toHaveBeenCalledWith('/api/v1/assignment-agents/', {
    limit: 10,
    q: 'aïcha',
    cursor: 'cursor-1',
    role: 'AGENT_SAISIE',
  })
  expect(read).toHaveBeenCalledWith(
    expect.objectContaining({ signal: expect.any(AbortSignal) }),
  )
})

test('assignment Agent denial clears every cached variant for the user', async () => {
  const denied = Object.assign(new Error('denied'), { status: 403 })
  const list = vi.fn(() => async () => {
    throw denied
  })
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const currentKey = [
    ApiUrls.assignmentAgents,
    'supervisor-1',
    { q: 'denied', cursor: '', limit: 60, role: 'AGENT_SAISIE' },
  ]
  const siblingKey = [
    ApiUrls.assignmentAgents,
    'supervisor-1',
    { q: 'previous', cursor: 'older', limit: 60, role: 'AGENT_SAISIE' },
  ]
  client.setQueryData(currentKey, [{ id: 'private-current' }])
  client.setQueryData(siblingKey, [{ id: 'private-sibling' }])
  const onUnavailable = vi.fn()
  const { result } = renderHook(
    () =>
      useAssignmentAgents({
        userId: 'supervisor-1',
        q: 'denied',
        onUnavailable,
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
  expect(client.getQueryData(currentKey)).toBeNull()
  expect(client.getQueryData(siblingKey)).toBeUndefined()
  expect(onUnavailable).toHaveBeenCalledWith(403, currentKey)
})

test('assignment Agent authentication loss invokes its dedicated callback', async () => {
  const list = vi.fn(() => async () => {
    throw Object.assign(new Error('expired'), { status: 401 })
  })
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const onUnauthorized = vi.fn()
  const onUnavailable = vi.fn()
  const { result } = renderHook(
    () =>
      useAssignmentAgents({
        userId: 'supervisor-1',
        onUnauthorized,
        onUnavailable,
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
  expect(onUnauthorized).toHaveBeenCalledWith(401)
  expect(onUnavailable).not.toHaveBeenCalled()
})
