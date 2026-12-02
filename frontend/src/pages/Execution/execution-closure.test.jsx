import {
  render,
  screen,
  waitFor,
  within,
  userEvent,
  createMemoryHistory,
  expect,
  test,
  vi,
  App,
  makeExecutionRouter,
  detail,
} from './execution.test-support'

test('Agent confirms eligible Activity closure and sees terminal evidence', async () => {
  const user = userEvent.setup()
  let current = {
    ...detail({ started: true, completed: true }),
    version: 11,
    closure_blockers: [],
    required_reversement: '20000',
    reversement_status: 'required',
    allowed_actions: ['read', 'close'],
  }
  const emptyList = {
    object: 'list',
    count: 0,
    data: [],
    next: null,
    previous: null,
  }
  const fetch = vi.fn((url, options = {}) => {
    const path = String(url)
    if (path.includes('/funding-requests'))
      return new Response(
        JSON.stringify({
          object: 'list',
          count: 0,
          data: [],
          next: null,
          previous: null,
          pending: [],
          allowed_actions: [],
          activity_version: 0,
          approved_revision_id: null,
        }),
      )
    if (path.includes('/auth/session'))
      return Promise.resolve(
        new Response(
          JSON.stringify({
            state: 'verified',
            csrf: 'csrf',
            user: {
              id: 'agent',
              email: 'user@example.test',
              role: 'AGENT_SAISIE',
            },
            expires_at: new Date(Date.now() + 60000).toISOString(),
          }),
        ),
      )
    if (path.endsWith('/closure/') && options.method === 'POST') {
      current = {
        ...current,
        state: 'closed',
        version: 12,
        closure: {
          closed_by_id: 'agent',
          closed_by_name: 'Agent de test',
          closed_at: '2026-10-30T15:00:00Z',
        },
        allowed_actions: ['read'],
      }
      return Promise.resolve(new Response(JSON.stringify(current)))
    }
    if (path.endsWith('/activities/activity-1/execution/'))
      return Promise.resolve(new Response(JSON.stringify(current)))
    if (
      path.endsWith('/execution/history/') ||
      path.endsWith('/disbursement-requests/') ||
      path.endsWith('/virement-requests/')
    )
      return Promise.resolve(new Response(JSON.stringify(emptyList)))
    return Promise.resolve(new Response('{}', { status: 404 }))
  })
  vi.stubGlobal('fetch', fetch)
  render(
    <App
      router={makeExecutionRouter(
        createMemoryHistory({
          initialEntries: ['/execution/activities/activity-1'],
        }),
      )}
    />,
  )
  const button = await screen.findByRole('button', {
    name: 'Clôturer l’activité',
  })
  const closureStep = button.closest('section')
  expect(closureStep).toHaveAttribute('data-administrative-state', 'pending')
  expect(closureStep).toHaveTextContent(
    'Les travaux sont terminés et les virements externes sont confirmés. Le reversement reste à enregistrer.',
  )
  await user.click(button)
  const dialog = screen.getByRole('dialog', { name: 'Clôturer l’activité' })
  expect(
    within(dialog).getByText('Former les équipes', { exact: true }),
  ).toBeVisible()
  expect(within(dialog).getByText('Dépenses finales :')).toHaveTextContent(
    '100 000 F CFA',
  )
  expect(
    within(dialog).getByText('Le bilan et la chronologie seront conservés.'),
  ).toBeVisible()
  expect(
    within(dialog).getByText(
      'Le reversement de 20 000 F CFA pourra être enregistré après la clôture.',
    ),
  ).toBeVisible()
  const confirmation = within(dialog).getByLabelText(
    /Je confirme que l’Activité est entièrement réalisée/,
  )
  expect(confirmation).not.toBeChecked()
  await user.click(confirmation)
  await user.click(
    within(dialog).getByRole('button', { name: 'Confirmer la clôture' }),
  )
  await waitFor(() =>
    expect(
      screen.queryByRole('button', { name: 'Clôturer l’activité' }),
    ).toBeNull(),
  )
  const completedClosureStep = screen
    .getByText('Clôture de l’activité', { exact: true, selector: 'strong' })
    .closest('section')
  expect(completedClosureStep).toHaveAttribute(
    'data-administrative-state',
    'complete',
  )
  expect(completedClosureStep).toHaveTextContent(
    'Les travaux sont terminés et les virements externes sont confirmés. Le reversement reste à enregistrer.',
  )
  expect(within(completedClosureStep).queryByRole('button')).toBeNull()
  expect(fetch).toHaveBeenCalledWith(
    '/api/v1/activities/activity-1/closure/',
    expect.objectContaining({
      method: 'POST',
      body: JSON.stringify({ expected_version: 11 }),
    }),
  )
})

test.each(['AGENT_VERIFICATEUR', 'VALIDATEUR_DEFINITIF'])(
  '%s sees closed evidence without closure controls',
  async (role) => {
    const current = {
      ...detail({ started: true, completed: true }),
      state: 'closed',
      version: 12,
      closure: {
        closed_by_id: 'agent',
        closed_by_name: 'Agent de test',
        closed_at: '2026-10-30T15:00:00Z',
      },
      closure_blockers: [],
      allowed_actions: ['read'],
    }
    const emptyList = {
      object: 'list',
      count: 0,
      data: [],
      next: null,
      previous: null,
    }
    const fetch = vi.fn((url) => {
      const path = String(url)
      if (path.includes('/funding-requests'))
        return new Response(
          JSON.stringify({
            object: 'list',
            count: 0,
            data: [],
            next: null,
            previous: null,
            pending: [],
            allowed_actions: [],
            activity_version: 0,
            approved_revision_id: null,
          }),
        )
      if (path.includes('/funding-requests'))
        return new Response(
          JSON.stringify({
            object: 'list',
            count: 0,
            data: [],
            next: null,
            previous: null,
            pending: [],
            allowed_actions: [],
            activity_version: 0,
            approved_revision_id: null,
          }),
        )
      if (path.includes('/auth/session'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              state: 'verified',
              csrf: 'csrf',
              user: { id: 'reviewer', email: 'reviewer@example.test', role },
              expires_at: new Date(Date.now() + 60000).toISOString(),
            }),
          ),
        )
      if (path.endsWith('/activities/activity-1/execution/'))
        return Promise.resolve(new Response(JSON.stringify(current)))
      if (
        path.endsWith('/execution/history/') ||
        path.endsWith('/disbursement-requests/') ||
        path.endsWith('/virement-requests/')
      )
        return Promise.resolve(new Response(JSON.stringify(emptyList)))
      return Promise.resolve(new Response('{}', { status: 404 }))
    })
    vi.stubGlobal('fetch', fetch)
    render(
      <App
        router={makeExecutionRouter(
          createMemoryHistory({
            initialEntries: ['/execution/activities/activity-1'],
          }),
        )}
      />,
    )
    const closureRow = (
      await screen.findByText('Clôture de l’activité', {
        exact: true,
        selector: 'strong',
      })
    ).closest('section')
    expect(closureRow).toHaveAttribute('data-administrative-state', 'complete')
    expect(within(closureRow).queryByRole('button')).toBeNull()
  },
)
