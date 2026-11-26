import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { RestClientProvider } from '@/context/RestClientProvider'
import { ApiUrls } from '@/data/ApiUrls'
import { QueryFilterSelect } from './QueryFilterSelect'

vi.mock('@/features/auth/session/access-verification', () => ({
  useAccess: () => ({ user: { id: 'validator-1' } }),
}))

test('the canonical audit option link loads its next cursor page', async () => {
  const first = Object.assign([{ id: 'one', label: 'Première' }], {
    object: 'list',
    count: 2,
    next: `${window.location.origin}/api/v1/audit-events/filter-options/?kind=action&cursor=next-page`,
    previous: null,
  })
  const second = Object.assign([{ id: 'two', label: 'Deuxième' }], {
    object: 'list',
    count: 2,
    next: null,
    previous: `${window.location.origin}/api/v1/audit-events/filter-options/?kind=action&cursor=previous-page`,
  })
  const list = vi.fn(
    (_resource, params) => async () =>
      params.cursor === 'next-page' ? second : first,
  )
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  render(
    <QueryClientProvider client={client}>
      <RestClientProvider client={{ list }}>
        <QueryFilterSelect kind="action" onChange={() => {}} />
      </RestClientProvider>
    </QueryClientProvider>,
  )

  await waitFor(() =>
    expect(list).toHaveBeenCalledWith(ApiUrls.auditFilterOptions, {
      kind: 'action',
    }),
  )
  await userEvent.click(await screen.findByRole('button', { name: 'Suivant' }))

  await waitFor(() =>
    expect(list).toHaveBeenCalledWith(ApiUrls.auditFilterOptions, {
      kind: 'action',
      cursor: 'next-page',
    }),
  )
})
