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

test.each([true, false])(
  'project change preserves the selected year only when available: %s',
  async (available) => {
    const { default: userEvent } = await import('@testing-library/user-event')
    const current = String(new Date().getFullYear())
    const historical = String(Number(current) - 1)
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
          scope: { view: 'pta', year: request.searchParams.get('year') },
          metrics: {},
          total: {},
          comparison: list([]),
        }
      if (request.pathname === '/api/v1/dashboard/options/') {
        const kind = request.searchParams.get('kind')
        const selected = request.searchParams.get('selected')
        const project = request.searchParams.get('project')
        const choices =
          kind === 'project'
            ? [
                { id: 'one', label: 'Projet Un' },
                { id: 'two', label: 'Projet Deux' },
              ]
            : kind === 'year'
              ? [
                  current,
                  ...(project !== 'two' || available ? [historical] : []),
                ].map((id) => ({ id, label: id }))
              : []
        data = list(
          selected ? choices.filter((row) => row.id === selected) : choices,
        )
      }
      return new Response(JSON.stringify(data))
    })
    vi.stubGlobal('fetch', fetcher)
    const router = makeRouter(
      createMemoryHistory({
        initialEntries: [`/dashboard?year=${historical}&project=one`],
      }),
    )
    render(<App router={router} />)
    const user = userEvent.setup()
    await waitFor(() =>
      expect(
        screen.getByRole('combobox', { name: 'Projet' }),
      ).toHaveTextContent('Projet Un'),
    )
    await user.click(screen.getByRole('combobox', { name: 'Projet' }))
    await user.click(screen.getByRole('option', { name: 'Projet Deux' }))
    const expected = available ? historical : current
    await waitFor(() =>
      expect(router.state.location.search.year).toBe(expected),
    )
    expect(router.state.location.search.project).toBe('two')
    await waitFor(() =>
      expect(
        fetcher.mock.calls.some(([url]) => {
          const request = new URL(url, window.location.origin)
          return (
            request.pathname === '/api/v1/dashboard/' &&
            request.searchParams.get('project') === 'two' &&
            request.searchParams.get('year') === expected
          )
        }),
      ).toBe(true),
    )
    expect(screen.getAllByText(expected).length).toBeGreaterThan(0)
  },
)

test('spending drawer keeps the partial-total warning when contributor pages differ', async ({
  onTestFinished,
}) => {
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '')
  }
  onTestFinished(() => {
    delete HTMLDialogElement.prototype.showModal
  })
  const { default: userEvent } = await import('@testing-library/user-event')
  const { within } = await import('@testing-library/react')
  const partial = {
    value: '50000',
    availability: 'partial',
    reason: 'missing_task_spending',
    coverage: { unit: 'task', known: 1, expected: 2 },
  }
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url) => {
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
          scope: { view: 'pta' },
          metrics: { recorded_spending: partial },
          total: {},
          comparison: list([]),
        }
      if (request.pathname === '/api/v1/dashboard/contributions/')
        data = {
          ...list([
            {
              id: 'one',
              activity_id: 'one',
              name: 'Activité renseignée',
              metric: metric('50000'),
            },
          ]),
          summary: partial,
          count: 2,
          next: '/api/v1/dashboard/contributions/?cursor=second',
        }
      return new Response(JSON.stringify(data))
    }),
  )
  render(
    <App
      router={makeRouter(
        createMemoryHistory({ initialEntries: ['/dashboard'] }),
      )}
    />,
  )
  const user = userEvent.setup()
  await user.click(
    await screen.findByRole('button', { name: /Dépenses enregistrées :/ }),
  )
  const drawer = await screen.findByRole('dialog', {
    name: 'Dépenses enregistrées',
  })
  await within(drawer).findByText('Activité renseignée')
  expect(within(drawer).getByText(/Données partielles/)).toHaveTextContent(
    '1/2',
  )
})
