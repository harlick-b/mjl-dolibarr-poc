import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { RestClientProvider } from '@/context/RestClientProvider'
import { ApiUrls } from '@/data/ApiUrls'
import { useFilterOptions } from './useFilterOptions'

test('filter options use the canonical list resource and retain cursor metadata', async () => {
  const page = Object.assign([{ id: 'activity.create', label: 'Créée' }], {
    object: 'list',
    count: 1,
    next: 'https://mjl.test/api/v1/audit-events/filter-options/?cursor=next',
    previous: null,
  })
  const list = vi.fn(() => async () => page)
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const { result } = renderHook(
    () =>
      useFilterOptions({
        userId: 'validator-1',
        resource: ApiUrls.auditFilterOptions,
        path: '/audit-events/filter-options',
        kind: 'action',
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

  await waitFor(() => expect(result.current.query.isSuccess).toBe(true))
  expect(list).toHaveBeenCalledWith(ApiUrls.auditFilterOptions, {
    kind: 'action',
    cursor: 'cursor-1',
  })
  expect(result.current.query.data).toBe(page)
})

test('PTA Activity Agent options use the scoped canonical resource', async () => {
  const page = Object.assign([{ id: 'agent-1', label: 'Agent un' }], {
    object: 'list',
    count: 1,
    next: null,
    previous: null,
  })
  const list = vi.fn(() => async () => page)
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const resource = ApiUrls.ptaActivityAgents('pta/1')
  const { result } = renderHook(
    () =>
      useFilterOptions({
        userId: 'agent-1',
        resource,
        path: resource,
        kind: 'agent',
        search: 'agent',
        selected: 'agent-1',
        searchable: true,
      }),
    {
      wrapper: ({ children }) => (
        <QueryClientProvider client={client}>
          <RestClientProvider client={{ list }}>{children}</RestClientProvider>
        </QueryClientProvider>
      ),
    },
  )

  await waitFor(() => expect(result.current.query.isSuccess).toBe(true))
  expect(list).toHaveBeenCalledWith(resource, { q: 'agent' })
  expect(list).toHaveBeenCalledWith(resource, {
    limit: 1,
    selected: 'agent-1',
  })
})
