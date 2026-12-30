import { onlineManager } from '@tanstack/react-query'
import {
  act,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react'
import { beforeEach, expect, test, vi } from 'vitest'
import { createMemoryHistory } from '@tanstack/react-router'
import { App, makeRouter } from '@/App/router'

test('Admin sees consistent empty table headers without local account controls', async () => {
  stubFetch(
    'fetch',
    vi.fn((url) =>
      Promise.resolve(
        new Response(
          JSON.stringify(
            url.includes('/auth/')
              ? {
                  state: 'verified',
                  csrf: 'fixture',
                  user: {
                    id: 'admin',
                    email: 'admin@example.test',
                    role: 'ADMIN_PLATEFORME',
                  },
                  expires_at: new Date(Date.now() + 60000).toISOString(),
                }
              : { items: [], total: 0, page: 1, size: 20 },
          ),
        ),
      ),
    ),
  )
  render(
    <App
      router={makeRouter(
        createMemoryHistory({ initialEntries: ['/access/users'] }),
      )}
    />,
  )
  await screen.findByText('Aucun utilisateur')
  expect(
    screen.queryByRole('button', { name: 'Inviter un utilisateur' }),
  ).not.toBeInTheDocument()
  expect(
    screen.getByRole('heading', { name: 'Administration', exact: true }),
  ).toBeVisible()
  expect(await screen.findByText('Aucun utilisateur')).toBeVisible()
  expect(
    screen.getAllByRole('columnheader').map((cell) => cell.textContent),
  ).toEqual(['Nom', 'Rôle', 'Accès à SIGRE', 'État', 'Actions'])
})

test('Users exposes reference filters, count and no invitation delivery duplicate', async () => {
  const items = [
    {
      id: 'pending',
      full_name: 'Olive Agent',
      email: 'olive@example.test',
      role: 'AGENT_SAISIE',
      state: 'pending',
      version: 1,
      invitation: {
        id: 'invitation',
        state: 'delivered',
        delivery_status: 'delivered',
        expires_at: new Date(Date.now() + 60_000).toISOString(),
        version: 1,
      },
    },
  ]
  stubFetch(
    'fetch',
    vi.fn((url) =>
      Promise.resolve(
        new Response(
          JSON.stringify(
            url.includes('/auth/')
              ? session()
              : { items, total: 1, page: 1, size: 20 },
          ),
        ),
      ),
    ),
  )
  mount()
  expect(await screen.findByText('1 utilisateur')).toBeVisible()
  expect(
    screen.getByPlaceholderText('Rechercher par nom ou adresse e-mail'),
  ).toBeVisible()
  expect(screen.queryByText('Envoyée · Envoyée')).not.toBeInTheDocument()
  expect(screen.getByLabelText('Rôle')).toBeVisible()
  expect(screen.queryByLabelText('État du compte')).not.toBeInTheDocument()
})

test('Users keeps loaded rows and controls available during a filtered refresh', async () => {
  const initial = {
    items: [
      {
        id: 'olive',
        full_name: 'Olive Agent',
        email: 'olive@example.test',
        role: 'AGENT_SAISIE',
        state: 'active',
        version: 1,
      },
    ],
    total: 1,
    page: 1,
    size: 20,
  }
  let releaseSearch
  const filtered = new Promise((resolve) => {
    releaseSearch = () =>
      resolve(
        new Response(
          JSON.stringify({ items: [], total: 0, page: 1, size: 20 }),
        ),
      )
  })
  const fetch = vi.fn((url) => {
    if (url.includes('/auth/'))
      return Promise.resolve(new Response(JSON.stringify(session())))
    if (url.includes('q=absent')) return filtered
    return Promise.resolve(new Response(JSON.stringify(initial)))
  })
  stubFetch('fetch', fetch)
  mount()
  expect(await screen.findByText('Olive Agent')).toBeVisible()
  const search = screen.getByPlaceholderText(
    'Rechercher par nom ou adresse e-mail',
  )
  fireEvent.change(search, { target: { value: 'absent' } })
  await waitFor(() =>
    expect(
      fetch.mock.calls.some(([url]) => String(url).includes('q=absent')),
    ).toBe(true),
  )
  expect(screen.getByText('Olive Agent')).toBeVisible()
  expect(search).toBeEnabled()
  expect(
    screen.getByRole('status', { name: 'Actualisation des données' }),
  ).toBeVisible()
  releaseSearch()
  expect(
    await screen.findByRole('heading', { name: 'Aucun résultat' }),
  ).toBeVisible()
})

function session(role = 'ADMIN_PLATEFORME') {
  return {
    state: 'verified',
    csrf: 'fixture',
    user: { id: 'actor', email: 'actor@example.test', role },
    expires_at: new Date(Date.now() + 60000).toISOString(),
  }
}
function mount(initialEntry = '/access/users') {
  const router = makeRouter(
    createMemoryHistory({ initialEntries: [initialEntry] }),
  )
  render(<App router={router} />)
  return router
}

test('invitation links open the Users page without opening a dialog', async () => {
  stubFetch(
    'fetch',
    vi.fn((url) =>
      Promise.resolve(
        new Response(
          JSON.stringify(
            url.includes('/auth/')
              ? session()
              : { items: [], total: 0, page: 1, size: 20 },
          ),
        ),
      ),
    ),
  )
  mount('/access/users?invite=true')
  await screen.findByRole('heading', { name: 'Administration', exact: true })
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  delete HTMLDialogElement.prototype.showModal
  delete HTMLDialogElement.prototype.close
})

test('non-Admin sees denial and never requests the account lists', async () => {
  const fetch = vi.fn(() =>
    Promise.resolve(new Response(JSON.stringify(session('AGENT_SAISIE')))),
  )
  stubFetch('fetch', fetch)
  mount()
  expect(
    await screen.findByRole('heading', { name: 'Accès refusé' }),
  ).toBeVisible()
  expect(
    screen.getByRole('link', { name: 'Retour à mon espace' }),
  ).toHaveAttribute('href', '/dashboard')
  expect(
    screen.getByRole('navigation', { name: 'Espace de travail' }),
  ).toBeVisible()
  expect(
    screen.queryByRole('navigation', { name: 'Administration' }),
  ).toBeNull()
  expect(
    fetch.mock.calls.some(([url]) => String(url).includes('/api/v1/access/')),
  ).toBe(false)
})

test('unavailable identity shows login without a privileged view', async () => {
  stubFetch(
    'fetch',
    vi.fn(() => Promise.resolve(new Response('{}', { status: 503 }))),
  )
  mount()
  expect(
    await screen.findByRole('heading', {
      name: 'Connexion',
    }),
  ).toBeVisible()
  expect(
    screen.queryByRole('button', { name: 'Inviter un utilisateur' }),
  ).not.toBeInTheDocument()
})

test('malformed or unavailable account responses show retry instead of stale rows', async () => {
  stubFetch(
    'fetch',
    vi.fn((url) =>
      Promise.resolve(
        new Response(
          JSON.stringify(
            url.includes('/auth/') ? session() : { items: 'invalid', total: 0 },
          ),
        ),
      ),
    ),
  )
  mount()
  const alerts = await screen.findAllByRole('alert')
  expect(alerts).toHaveLength(1)
  expect(alerts[0]).toHaveTextContent('Liste indisponible')
})

test('pending identity redirects to the usable OTP screen', async () => {
  stubFetch(
    'fetch',
    vi.fn(() =>
      Promise.resolve(
        new Response(
          JSON.stringify({
            state: 'pending',
            csrf: 'fixture',
            email: 'a***@example.test',
          }),
        ),
      ),
    ),
  )
  mount()
  expect(
    await screen.findByRole('heading', { name: 'Vérification' }),
  ).toBeVisible()
  expect(screen.getByLabelText('Code de vérification')).toBeVisible()
})

test('offline invalidation cancels lists and ignores late responses', async () => {
  const pending = []
  stubFetch(
    'fetch',
    vi.fn((url) =>
      url.includes('/auth/')
        ? Promise.resolve(new Response(JSON.stringify(session())))
        : new Promise((resolve) => pending.push(resolve)),
    ),
  )
  const router = mount()
  await screen.findByRole('heading', { name: 'Administration', exact: true })
  await waitFor(() => expect(pending).toHaveLength(1))
  await act(async () => {
    window.dispatchEvent(new Event('offline'))
  })
  await screen.findByRole('heading', { name: 'Connexion indisponible' })
  await act(async () => {
    for (const resolve of pending)
      resolve(
        new Response(
          JSON.stringify({
            items: [
              {
                id: 'private',
                email: 'private@example.test',
                role: 'AGENT_SAISIE',
                state: 'pending',
                version: 1,
              },
            ],
            total: 1,
            page: 1,
            size: 20,
          }),
        ),
      )
  })
  expect(screen.queryByText('private@example.test')).not.toBeInTheDocument()
  expect(
    router.options.context.queryClient.getQueriesData({ queryKey: ['access'] }),
  ).toEqual([])
})

test('a direct list denial stays local to the Admin view', async () => {
  stubFetch(
    'fetch',
    vi.fn((url) =>
      Promise.resolve(
        url.includes('/auth/')
          ? new Response(JSON.stringify(session()))
          : new Response('{}', { status: 403 }),
      ),
    ),
  )
  const router = mount()
  expect((await screen.findAllByRole('alert')).length).toBeGreaterThan(0)
  expect(
    screen.getByRole('heading', { name: 'Administration', exact: true }),
  ).toBeVisible()
  expect(router.options.context.access.getSnapshot().status).toBe('verified')
})

// Real dialog focus and network behavior are covered by the browser journey.

test('Admin navigation keeps filters but never exposes pagination', async () => {
  stubFetch(
    'fetch',
    vi.fn((url) =>
      Promise.resolve(
        new Response(
          JSON.stringify(
            url.includes('/auth/')
              ? session()
              : { items: [], total: 0, page: 1, size: 20 },
          ),
        ),
      ),
    ),
  )
  const router = mount()
  await screen.findByRole('heading', { name: 'Administration', exact: true })
  await act(() => router.navigate({ to: '/access/users' }))
  expect(router.state.location.searchStr).toBe('')
  await act(() =>
    router.navigate({
      to: '/access/users',
      search: { role: 'AGENT_SAISIE' },
    }),
  )
  expect(router.state.location.searchStr).toBe('?role=AGENT_SAISIE')
  await act(() =>
    router.navigate({ to: '/access/users', search: { role: '' } }),
  )
  expect(router.state.location.searchStr).toBe('')
})

test('users page session failure clears the stale session and opens login without a retry click', async () => {
  const fetch = vi
    .fn()
    .mockResolvedValueOnce(new Response('{}', { status: 503 }))
    .mockResolvedValueOnce(
      new Response(JSON.stringify({ state: 'anonymous', csrf: 'fresh' })),
    )
    .mockResolvedValueOnce(new Response(null, { status: 204 }))
    .mockResolvedValueOnce(
      new Response(JSON.stringify({ state: 'anonymous', csrf: 'new' })),
    )
  stubFetch('fetch', fetch)
  mount()
  expect(
    await screen.findByLabelText('Mot de passe *', { exact: true }),
  ).toBeVisible()
  expect(
    screen.queryByRole('button', { name: 'Réessayer la connexion' }),
  ).not.toBeInTheDocument()
  expect(
    screen.queryByRole('button', { name: 'Inviter un utilisateur' }),
  ).not.toBeInTheDocument()
  expect(fetch).toHaveBeenCalledTimes(4)
})

test('an admitted account without a role sees only the waiting message and logout on a direct business URL', async () => {
  const waiting = {
    ...session(),
    user: {
      id: 'waiting',
      email: 'waiting@example.test',
      role: null,
      application_access: true,
    },
  }
  const fetch = vi.fn(async (url) => {
    if (String(url).includes('/auth/session'))
      return new Response(JSON.stringify(waiting))
    throw new Error(`Unexpected protected request: ${url}`)
  })
  stubFetch('fetch', fetch)
  mount('/planning')
  expect(
    await screen.findByRole('heading', {
      name: 'Votre accès est en préparation',
    }),
  ).toBeVisible()
  expect(screen.getByRole('link', { name: 'Se déconnecter' })).toHaveAttribute(
    'href',
    '/logout',
  )
  expect(screen.queryByRole('navigation')).not.toBeInTheDocument()
  expect(
    fetch.mock.calls.every(([url]) => String(url).includes('/auth/session')),
  ).toBe(true)
})

test('GS reads accounts without invitation or account mutation controls', async () => {
  stubFetch(
    'fetch',
    vi.fn((url) =>
      Promise.resolve(
        new Response(
          JSON.stringify(
            url.includes('/auth/')
              ? {
                  ...session('GARDE_DES_SCEAUX'),
                  user: {
                    ...session('GARDE_DES_SCEAUX').user,
                    permissions: ['accounts.read'],
                  },
                }
              : {
                  items: [
                    {
                      id: 'reader-account',
                      full_name: 'Compte consultable',
                      email: 'reader@example.test',
                      role: 'AGENT_SAISIE',
                      state: 'active',
                      version: 1,
                    },
                  ],
                  total: 1,
                  page: 1,
                  size: 20,
                },
          ),
        ),
      ),
    ),
  )
  mount()
  expect(await screen.findByText('Compte consultable')).toBeVisible()
  expect(
    screen.queryByRole('button', { name: 'Inviter un utilisateur' }),
  ).toBeNull()
  expect(
    screen.queryByRole('button', {
      name: /Modifier le rôle|Désactiver|Actions pour/,
    }),
  ).toBeNull()
})

async function openActions(name) {
  fireEvent.click(
    await screen.findByRole('button', { name: `Actions pour ${name}` }),
  )
}
function stubFetch(name, handler) {
  const roles = [
    ['ADMIN_PLATEFORME', 'Admin technique'],
    ['AGENT_SAISIE', 'Agent de saisie'],
    ['AGENT_VERIFICATEUR', 'Agent superviseur et prévalidateur'],
    ['VALIDATEUR_DEFINITIF', 'Validateur définitif'],
    ['PARTENAIRE', 'Partenaire technique et financier'],
  ].map(([id, name]) => ({ id, name, profile: id, active: true }))
  vi.stubGlobal(
    name,
    vi.fn((url, options) =>
      String(url).includes('/access/roles/')
        ? Promise.resolve(
            new Response(
              JSON.stringify({
                data: roles,
                count: roles.length,
                next: null,
                previous: null,
                object: 'list',
              }),
            ),
          )
        : handler(url, options),
    ),
  )
}

// Offline tests unmount Query's event listener before the global cleanup event.
beforeEach(() => onlineManager.setOnline(true))

test('old authentication URLs cannot silently filter the users list', async () => {
  const fetch = vi.fn((url) =>
    Promise.resolve(
      new Response(
        JSON.stringify(
          url.includes('/auth/')
            ? session()
            : { items: [], total: 0, page: 1, size: 20 },
        ),
      ),
    ),
  )
  stubFetch('fetch', fetch)
  const router = mount(
    '/access/users?identity_source=standard&application_access=false',
  )
  await screen.findByRole('heading', { name: 'Aucun résultat' })
  expect(
    screen.getAllByRole('columnheader').map((cell) => cell.textContent),
  ).toEqual(['Nom', 'Rôle', 'Accès à SIGRE', 'État', 'Actions'])
  expect(screen.queryByLabelText('Authentification')).not.toBeInTheDocument()
  await waitFor(() =>
    expect(router.state.location.searchStr).not.toContain('identity_source'),
  )
  const urls = fetch.mock.calls
    .map(([url]) => String(url))
    .filter((url) => url.includes('/access/users'))
  expect(urls.length).toBeGreaterThan(0)
  expect(
    urls.every(
      (url) =>
        !url.includes('identity_source') &&
        url.includes('application_access=false'),
    ),
  ).toBe(true)
  fireEvent.click(screen.getByRole('button', { name: 'Réinitialiser' }))
  expect(await screen.findByText('Aucun utilisateur')).toBeVisible()
})

test('Users retains permissions and eligible PTF linking but ignores old account commands', async () => {
  const items = ['agent', 'ptf'].map((id) => ({
    id,
    full_name: id,
    email: `${id}@example.test`,
    role: id === 'ptf' ? 'PARTENAIRE' : 'AGENT_SAISIE',
    state: 'active',
    version: 1,
    application_access: id !== 'agent',
    allowed_actions: [
      'role',
      'access',
      'deactivate',
      ...(id === 'ptf' ? ['link_partner'] : []),
    ],
    invitation: { state: 'delivered', allowed_actions: ['resend', 'revoke'] },
  }))
  stubFetch(
    'fetch',
    vi.fn((url) =>
      Promise.resolve(
        new Response(
          JSON.stringify(
            url.includes('/auth/')
              ? session()
              : { items, total: 2, page: 1, size: 20 },
          ),
        ),
      ),
    ),
  )
  mount()
  await screen.findByText('agent')
  expect(screen.getAllByRole('button', { name: 'Permissions' })).toHaveLength(2)
  expect(
    screen.queryByRole('button', { name: 'Actions pour agent' }),
  ).not.toBeInTheDocument()
  const row = screen.getByText('agent').closest('tr')
  expect(within(row).getByText('Retiré')).toBeVisible()
  expect(within(row).getByText('Actif')).toBeVisible()
  await openActions('ptf')
  expect(
    screen.getByRole('button', { name: 'Associer un partenaire' }),
  ).toBeVisible()
  expect(
    screen.queryByRole('button', {
      name: /Modifier le rôle|Modifier l’accès|Désactiver|Renvoyer|Révoquer/,
    }),
  ).not.toBeInTheDocument()
})

test.each([false, true])(
  'a saved filter displays its selected role before loading later role pages (retry: %s)',
  async (failOnce) => {
    const role = {
      id: 'a1111111111111111111111111111111',
      name: 'Chargé de suivi',
      profile: 'AGENT_SAISIE',
      active: true,
    }
    const fetch = vi.fn(async (url) => {
      const path = new URL(url, 'http://local')
      if (failOnce && path.pathname === `/api/v1/access/roles/${role.id}/`) {
        failOnce = false
        return new Response(JSON.stringify({ detail: 'Indisponible' }), {
          status: 503,
        })
      }
      const data = path.pathname.includes('/auth/')
        ? session()
        : path.pathname === `/api/v1/access/roles/${role.id}/`
          ? role
          : path.pathname === '/api/v1/access/roles/'
            ? {
                data: path.searchParams.has('cursor')
                  ? [role]
                  : [
                      {
                        id: 'AGENT_SAISIE',
                        name: 'Agent de saisie',
                        profile: 'AGENT_SAISIE',
                        active: true,
                      },
                    ],
                count: 2,
                next: path.searchParams.has('cursor')
                  ? null
                  : '/api/v1/access/roles/?cursor=next',
                previous: null,
                object: 'list',
              }
            : { items: [], total: 0, page: 1, size: 20 }
      return new Response(JSON.stringify(data))
    })
    vi.stubGlobal('fetch', fetch)
    const needsRetry = failOnce
    mount(`/access/users?role=${role.id}`)
    const selector = await screen.findByRole('combobox', { name: /Rôle/ })
    if (needsRetry) {
      await waitFor(() =>
        expect(selector).toHaveTextContent('Rôle indisponible'),
      )
      fireEvent.click(screen.getByRole('button', { name: 'Réessayer' }))
    }
    await waitFor(() => expect(selector).toHaveTextContent('Chargé de suivi'))
    expect(
      fetch.mock.calls.some(([url]) => String(url).includes(`role=${role.id}`)),
    ).toBe(true)
    fireEvent.click(
      screen.getByRole('button', { name: 'Charger d’autres rôles' }),
    )
    await waitFor(() =>
      expect(
        screen.queryByRole('button', { name: 'Charger d’autres rôles' }),
      ).not.toBeInTheDocument(),
    )
    fireEvent.click(selector)
    expect(
      await screen.findAllByRole('option', { name: 'Chargé de suivi' }),
    ).toHaveLength(1)
  },
)
