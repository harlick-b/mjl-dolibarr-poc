import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { RestClientProvider } from '@/context/RestClientProvider'
import { ApiUrls } from '@/data/ApiUrls'
import { useAuditHistory } from './useAuditHistory'

test('audit history uses the canonical list resource and retains cursor metadata', async () => {
  const page = Object.assign([{ id: 12, label: 'Activité clôturée' }], {
    object: 'list',
    count: 1,
    next: 'https://mjl.test/api/v1/audit-events/?cursor=next-page',
    previous: null,
  })
  const list = vi.fn(() => async () => page)
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const { result } = renderHook(
    () =>
      useAuditHistory({
        userId: 'validator-1',
        cursor: 'cursor-1',
        filters: { action: 'activity.closed' },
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
  expect(list).toHaveBeenCalledWith(ApiUrls.auditEvents, {
    action: 'activity.closed',
    cursor: 'cursor-1',
  })
  expect(result.current.data).toBe(page)
})
