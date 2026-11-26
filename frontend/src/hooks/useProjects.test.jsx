import { act, renderHook } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { RestClientProvider } from '@/context/RestClientProvider'
import { ApiUrls } from '@/data/ApiUrls'
import { useProjects } from './useProjects'

test('creating a Project invalidates cached Partner counts', async () => {
  const api = {
    list: vi.fn(() => async () => []),
    create: vi.fn(async () => ({ data: { id: 'project-1' } })),
    update: vi.fn(),
  }
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const partnerKey = [ApiUrls.partners, 'validator', { cursor: '' }]
  client.setQueryData(partnerKey, [{ id: 'partner-1', project_count: 0 }])

  const { result } = renderHook(
    () =>
      useProjects({
        userId: 'validator',
        csrf: 'csrf',
      }),
    {
      wrapper: ({ children }) => (
        <QueryClientProvider client={client}>
          <RestClientProvider client={api}>{children}</RestClientProvider>
        </QueryClientProvider>
      ),
    },
  )

  await act(async () => {
    await result.current.create({ partner_id: 'partner-1', name: 'Projet' })
  })

  expect(client.getQueryState(partnerKey).isInvalidated).toBe(true)
})
