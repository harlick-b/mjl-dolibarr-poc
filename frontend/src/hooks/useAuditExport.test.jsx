import { act, renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { RestClientProvider } from '@/context/RestClientProvider'
import { ApiUrls } from '@/data/ApiUrls'
import { auditExportUrl, useAuditExport } from './useAuditExport'

test('audit export uses the canonical protected resource with applied filters', async () => {
  const file = { blob: new Blob(['csv']), filename: 'history.csv' }
  const download = vi.fn(() => Promise.resolve(file))
  const onSuccess = vi.fn()
  const client = new QueryClient({
    defaultOptions: { mutations: { retry: false } },
  })
  const { result } = renderHook(
    () =>
      useAuditExport({
        csrf: 'csrf-token',
        filters: { action: 'activity.closed', date_from: '2028-02-01' },
        onSuccess,
      }),
    {
      wrapper: ({ children }) => (
        <QueryClientProvider client={client}>
          <RestClientProvider client={{ download }}>
            {children}
          </RestClientProvider>
        </QueryClientProvider>
      ),
    },
  )

  act(() => result.current.run())
  await waitFor(() => expect(result.current.isSuccess).toBe(true))
  expect(auditExportUrl({})).toBe(`${ApiUrls.auditExports}/`)
  expect(download).toHaveBeenCalledWith(
    `${ApiUrls.auditExports}/?action=activity.closed&date_from=2028-02-01`,
    expect.objectContaining({
      method: 'POST',
      csrf: 'csrf-token',
      body: { format: 'csv' },
    }),
  )
  expect(onSuccess.mock.calls[0][0]).toBe(file)
})
