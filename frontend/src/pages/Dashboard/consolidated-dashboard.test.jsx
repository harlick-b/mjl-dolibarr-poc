import { render, screen, waitFor } from '@testing-library/react'
import { createMemoryHistory } from '@tanstack/react-router'
import { expect, test, vi } from 'vitest'
import { App, makeRouter } from '@/App/router'

const metric = (value) => ({ value, availability: 'complete', reason: null })
const missing = {
  value: null,
  availability: 'unavailable',
  reason: 'historical_data_unavailable',
}
const list = (data) => ({
  object: 'list',
  count: data.length,
  data,
  next: null,
  previous: null,
})

test('period Dashboard shows unavailable expenses without loading personal attention', async () => {
  const fetcher = vi.fn(async (url) => {
    const request = new URL(url, window.location.origin)
    let data = list([])
    if (request.pathname.endsWith('/auth/session'))
      data = {
        state: 'verified',
        csrf: 'fixture',
        user: {
          id: 'agent',
          role: 'AGENT_SAISIE',
          email: 'agent@example.test',
        },
        expires_at: new Date(Date.now() + 60000).toISOString(),
      }
    if (request.pathname === '/api/v1/dashboard/')
      data = {
        object: 'dashboard_report',
        scope: { view: 'period' },
        metrics: {
          authorized_disbursements: metric('100000'),
          confirmed_transfers: metric('0'),
          recorded_spending: missing,
          accepted_spending: missing,
        },
        total: {
          authorized_disbursements: metric('100000'),
          authorized_transfers: metric('0'),
          confirmed_transfers: metric('0'),
          recorded_spending: missing,
          accepted_spending: missing,
          completed_returns: metric('0'),
        },
        comparison: list([]),
        can_group_by_partner: false,
      }
    return new Response(JSON.stringify(data))
  })
  vi.stubGlobal('fetch', fetcher)
  const router = makeRouter(
    createMemoryHistory({
      initialEntries: ['/dashboard?view=period&from=2026-01-01&to=2026-12-28'],
    }),
  )
  render(<App router={router} />)
  expect(
    await screen.findByRole('button', { name: 'Bilan financier par période' }),
  ).toHaveAttribute('aria-pressed', 'true')
  await screen.findAllByText('Indisponible')
  expect(screen.queryByText('À votre attention')).not.toBeInTheDocument()
  await waitFor(() =>
    expect(
      fetcher.mock.calls.some(([url]) =>
        String(url).includes('/api/v1/dashboard/?'),
      ),
    ).toBe(true),
  )
  expect(
    fetcher.mock.calls.some(([url]) =>
      String(url).includes('/dashboard/attention/'),
    ),
  ).toBe(false)
})

test('legacy PTA links resolve their year and returning from the period view refreshes attention', async () => {
  const { default: userEvent } = await import('@testing-library/user-event')
  const fetcher = vi.fn(async (url) => {
    const request = new URL(url, window.location.origin)
    let data = list([])
    if (request.pathname.endsWith('/auth/session'))
      data = {
        state: 'verified',
        csrf: 'fixture',
        user: {
          id: 'agent',
          role: 'AGENT_SAISIE',
          email: 'agent@example.test',
        },
        expires_at: new Date(Date.now() + 60000).toISOString(),
      }
    if (request.pathname === '/api/v1/dashboard/')
      data = {
        scope: {
          view: request.searchParams.get('view'),
          year: 2027,
          project: 'project-historical',
        },
        metrics: {},
        total: {},
        comparison: list([]),
      }
    return new Response(JSON.stringify(data))
  })
  vi.stubGlobal('fetch', fetcher)
  const router = makeRouter(
    createMemoryHistory({ initialEntries: ['/dashboard?pta=historical-pta'] }),
  )
  render(<App router={router} />)
  await waitFor(() => expect(router.state.location.search.year).toBe('2027'))
  expect(router.state.location.search.project).toBe('project-historical')
  expect(router.state.location.search.pta).toBeFalsy()
  const firstReport = fetcher.mock.calls
    .map(([url]) => new URL(url, window.location.origin))
    .find((url) => url.pathname === '/api/v1/dashboard/')
  expect(firstReport.searchParams.get('pta')).toBe('historical-pta')
  expect(firstReport.searchParams.has('year')).toBe(false)
  const attentionCalls = () =>
    fetcher.mock.calls.filter(([url]) =>
      String(url).includes('/dashboard/attention/'),
    ).length
  await waitFor(() => expect(attentionCalls()).toBe(1))
  const user = userEvent.setup()
  await user.click(
    screen.getByRole('button', { name: 'Bilan financier par période' }),
  )
  await waitFor(() => expect(router.state.location.search.view).toBe('period'))
  expect(router.state.location.search.year).toBe('2027')
  expect(attentionCalls()).toBe(1)
  await user.click(screen.getByRole('button', { name: 'Suivi des PTA' }))
  await waitFor(() => expect(attentionCalls()).toBe(2))
  expect(router.state.location.search.year).toBe('2027')
})
