import {
  act,
  render,
  screen,
  waitFor,
  createMemoryHistory,
  expect,
  test,
  vi,
  App,
  makeRouter,
  annualPageFetch,
} from './planning.test-support'

test('a PTA read denial clears cached content and shows access denied without logging out', async () => {
  let denied = false
  const base = annualPageFetch(vi.fn())
  vi.stubGlobal(
    'fetch',
    vi.fn((url, options) => {
      if (denied && String(url).includes('/projects/project-1/ptas/2027'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              code: 'permission_denied',
              message: 'Vous n’avez pas accès à ces PTA.',
            }),
            { status: 403 },
          ),
        )
      return base(url, options)
    }),
  )
  const router = makeRouter(
    createMemoryHistory({ initialEntries: ['/projects/project-1/ptas/2027'] }),
  )
  render(<App router={router} />)
  await screen.findByRole('heading', { name: 'Projet métriques' })
  const client = router.options.context.queryClient
  denied = true
  await act(async () => {
    await client.invalidateQueries({ queryKey: ['planning', 'agent', 'pta'] })
  })
  expect(
    await screen.findByRole('heading', { name: 'Accès refusé' }),
  ).toBeVisible()
  expect(screen.queryByRole('heading', { name: 'Projet métriques' })).toBeNull()
  await waitFor(() =>
    expect(
      client.getQueryData(['planning', 'agent', 'pta', 'project-1', 2027]),
    ).toBeNull(),
  )
  expect(screen.queryByLabelText('Mot de passe')).toBeNull()
  denied = false
  await act(async () => {
    await client.invalidateQueries({ queryKey: ['planning', 'agent', 'pta'] })
  })
  expect(
    await screen.findByRole('heading', { name: 'Projet métriques' }),
  ).toBeVisible()
})

test('a denied PTA index removes previously loaded rows', async () => {
  let denied = false
  const base = annualPageFetch(vi.fn())
  vi.stubGlobal(
    'fetch',
    vi.fn((url, options) => {
      if (new URL(String(url), 'http://localhost').pathname === '/api/v1/ptas/')
        return Promise.resolve(
          new Response(
            JSON.stringify(
              denied
                ? { code: 'permission_denied' }
                : {
                    object: 'list',
                    count: 1,
                    next: null,
                    previous: null,
                    data: [
                      {
                        id: 'pta-1',
                        project_id: 'project-1',
                        project_name: 'Projet à protéger',
                        partner_name: 'Partenaire',
                        year: 2027,
                        name: 'PTA protégé',
                        allowed_actions: ['read'],
                      },
                    ],
                  },
            ),
            { status: denied ? 403 : 200 },
          ),
        )
      return base(url, options)
    }),
  )
  const router = makeRouter(
    createMemoryHistory({ initialEntries: ['/planning?all=1'] }),
  )
  render(<App router={router} />)
  await screen.findByRole('link', { name: 'Projet à protéger' })
  denied = true
  await act(async () => {
    await router.options.context.queryClient.invalidateQueries({
      queryKey: ['/api/v1/ptas', 'agent'],
    })
  })
  expect(
    await screen.findByRole('heading', { name: 'Accès refusé' }),
  ).toBeVisible()
  expect(screen.queryByText('PTA protégé')).toBeNull()
  denied = false
  await act(async () => {
    await router.options.context.queryClient.invalidateQueries({
      queryKey: ['/api/v1/ptas', 'agent'],
    })
  })
  expect(
    await screen.findByRole('link', { name: 'Projet à protéger' }),
  ).toBeVisible()
})
