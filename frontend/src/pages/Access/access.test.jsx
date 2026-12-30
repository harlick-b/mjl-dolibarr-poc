import { onlineManager } from '@tanstack/react-query'
import { selectOption as selectLoadedOption } from '@/test/select-option'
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
import { toast } from 'sonner'

test('Admin sees the empty account view and invitation action', async () => {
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
  expect(
    await screen.findByRole('button', { name: 'Inviter un utilisateur' }),
  ).toBeVisible()
  expect(
    screen.getByRole('heading', { name: 'Administration', exact: true }),
  ).toBeVisible()
  expect(await screen.findByText('Aucun utilisateur')).toBeVisible()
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

test('successful invitation reports through a toast', async () => {
  const success = vi.spyOn(toast, 'success').mockImplementation(() => '')
  let invitationBody
  stubFetch(
    'fetch',
    vi.fn((url, options = {}) => {
      if (options.method === 'POST') invitationBody = JSON.parse(options.body)
      return Promise.resolve(
        new Response(
          JSON.stringify(
            url.includes('/auth/')
              ? session()
              : options.method === 'POST'
                ? { state: 'delivered' }
                : { items: [], total: 0, page: 1, size: 20 },
          ),
          { status: options.method === 'POST' ? 201 : 200 },
        ),
      )
    }),
  )
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '')
  }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open')
  }
  try {
    mount()
    fireEvent.click(
      await screen.findByRole('button', { name: 'Inviter un utilisateur' }),
    )
    const dialog = screen.getByRole('dialog')
    fireEvent.change(within(dialog).getByLabelText('Prénom *'), {
      target: { value: 'Olive' },
    })
    fireEvent.change(within(dialog).getByLabelText('Nom de famille *'), {
      target: { value: 'Agent' },
    })
    fireEvent.change(within(dialog).getByLabelText('Adresse e-mail *'), {
      target: { value: 'olive@example.test' },
    })
    await selectOption(within(dialog).getByLabelText('Rôle'), 'Admin technique')
    fireEvent.submit(dialog.querySelector('form'))
    await waitFor(() =>
      expect(success).toHaveBeenCalledWith('Invitation envoyée.'),
    )
    expect(invitationBody.role).toBe('ADMIN_PLATEFORME')
    expect(screen.queryByText('Invitation envoyée.')).not.toBeInTheDocument()
  } finally {
    delete HTMLDialogElement.prototype.showModal
    delete HTMLDialogElement.prototype.close
  }
})

test('failed invitation keeps the dialog and entered values available', async () => {
  let userReads = 0
  stubFetch(
    'fetch',
    vi.fn((url, options = {}) => {
      if (String(url).includes('/users?')) userReads += 1
      return Promise.resolve(
        new Response(
          JSON.stringify(
            url.includes('/auth/')
              ? session()
              : options.method === 'POST'
                ? {
                    code: 'invalid_invitation',
                    message: 'Invitation refusée.',
                  }
                : { items: [], total: 0, page: 1, size: 20 },
          ),
          { status: options.method === 'POST' ? 422 : 200 },
        ),
      )
    }),
  )
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '')
  }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open')
  }
  try {
    mount()
    fireEvent.click(
      await screen.findByRole('button', { name: 'Inviter un utilisateur' }),
    )
    const dialog = screen.getByRole('dialog')
    fireEvent.change(within(dialog).getByLabelText('Prénom *'), {
      target: { value: 'Olive' },
    })
    fireEvent.change(within(dialog).getByLabelText('Nom de famille *'), {
      target: { value: 'Agent' },
    })
    fireEvent.change(within(dialog).getByLabelText('Adresse e-mail *'), {
      target: { value: 'olive@example.test' },
    })
    fireEvent.submit(dialog.querySelector('form'))

    expect(await within(dialog).findByRole('alert')).toHaveTextContent(
      'Demande refusée. Vérifiez l’adresse e-mail et le rôle.',
    )
    expect(within(dialog).getByLabelText('Prénom *')).toHaveValue('Olive')
    expect(within(dialog).getByLabelText('Nom de famille *')).toHaveValue(
      'Agent',
    )
    expect(within(dialog).getByLabelText('Adresse e-mail *')).toHaveValue(
      'olive@example.test',
    )
    expect(userReads).toBe(1)
  } finally {
    delete HTMLDialogElement.prototype.showModal
    delete HTMLDialogElement.prototype.close
  }
})

test('cancelling an invitation returns focus to its opening action', async () => {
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
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '')
  }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open')
  }
  try {
    mount()
    const invite = await screen.findByRole('button', {
      name: 'Inviter un utilisateur',
    })
    invite.focus()
    fireEvent.click(invite)
    fireEvent.click(
      within(screen.getByRole('dialog')).getByRole('button', {
        name: 'Annuler',
      }),
    )
    await waitFor(() => expect(invite).toHaveFocus())
  } finally {
    delete HTMLDialogElement.prototype.showModal
    delete HTMLDialogElement.prototype.close
  }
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
    screen.getByRole('button', { name: 'Inviter un utilisateur' }),
  ).toBeVisible()
  expect(router.options.context.access.getSnapshot().status).toBe('verified')
})

// Real dialog focus and network behavior are covered by the browser journey.
test('ordinary active rows expose lifecycle actions but Admin and inactive rows do not', async () => {
  const items = [
    {
      id: 'actor',
      email: 'actor@example.test',
      role: 'ADMIN_PLATEFORME',
      state: 'active',
      version: 2,
    },
    {
      id: 'invited-admin',
      email: 'invited-admin@example.test',
      role: 'ADMIN_PLATEFORME',
      state: 'pending',
      version: 1,
      invitation: {
        id: 'admin-invitation',
        state: 'delivered',
        delivery_status: 'delivered',
        expires_at: new Date(Date.now() + 60_000).toISOString(),
        version: 1,
        allowed_actions: ['resend', 'revoke'],
      },
    },
    {
      id: 'ordinary',
      email: 'ordinary@example.test',
      role: 'AGENT_SAISIE',
      state: 'active',
      version: 2,
    },
    {
      id: 'inactive',
      email: 'inactive@example.test',
      role: 'AGENT_SAISIE',
      state: 'inactive',
      version: 3,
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
              : {
                  items: url.includes('/users?') ? items : [],
                  total: url.includes('/users?') ? 4 : 0,
                },
          ),
        ),
      ),
    ),
  )
  mount()
  await openActions('ordinary@example.test')
  expect(
    await screen.findAllByRole('button', { name: 'Désactiver' }),
  ).toHaveLength(1)
  expect(
    screen.getAllByRole('button', { name: 'Modifier le rôle' }),
  ).toHaveLength(1)
  fireEvent.keyDown(screen.getByRole('button', { name: 'Désactiver' }), {
    key: 'Escape',
  })
  await openActions('invited-admin@example.test')
  expect(screen.getByRole('button', { name: 'Renvoyer' })).toBeVisible()
  expect(screen.getByRole('button', { name: 'Révoquer' })).toBeVisible()
  expect(screen.getAllByText('Actif')).toHaveLength(2)
  expect(screen.getByText('Inactif')).toBeVisible()
  expect(
    screen.queryByRole('button', { name: /réactiver|réinviter/i }),
  ).not.toBeInTheDocument()
})

test('an open role-change dialog follows the current query record', async () => {
  let submittedBody
  let account = {
    id: 'ordinary',
    email: 'ordinary@example.test',
    role: 'AGENT_SAISIE',
    state: 'active',
    version: 2,
  }
  stubFetch(
    'fetch',
    vi.fn((url, options = {}) => {
      if (String(url).includes('/auth/'))
        return Promise.resolve(new Response(JSON.stringify(session())))
      if (options.method === 'PATCH') {
        submittedBody = JSON.parse(options.body)
        return Promise.resolve(
          new Response(JSON.stringify({ ...account, ...submittedBody })),
        )
      }
      return Promise.resolve(
        new Response(
          JSON.stringify({ items: [account], total: 1, page: 1, size: 20 }),
        ),
      )
    }),
  )
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '')
  }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open')
  }
  try {
    const router = mount()
    await openActions('ordinary@example.test')
    fireEvent.click(
      await screen.findByRole('button', { name: 'Modifier le rôle' }),
    )
    const dialog = screen.getByRole('dialog', { name: 'Modifier le rôle' })
    const usersQuery = router.options.context.queryClient
      .getQueryCache()
      .getAll()
      .find((query) => query.queryKey[2] === 'users')
    account = {
      ...account,
      email: 'updated@example.test',
      version: 3,
    }
    await act(async () =>
      router.options.context.queryClient.setQueryData(usersQuery.queryKey, {
        items: [account],
        total: 1,
        page: 1,
        size: 20,
      }),
    )
    expect(
      await within(dialog).findByText('updated@example.test'),
    ).toBeVisible()
    await selectOption(
      within(dialog).getByLabelText(/^Nouveau rôle/),
      'Agent superviseur et prévalidateur',
    )
    account = { ...account, email: 'latest@example.test', version: 4 }
    await act(async () =>
      router.options.context.queryClient.setQueryData(usersQuery.queryKey, {
        items: [account],
        total: 1,
        page: 1,
        size: 20,
      }),
    )
    expect(await within(dialog).findByText('latest@example.test')).toBeVisible()
    fireEvent.submit(dialog.querySelector('form'))
    await waitFor(() =>
      expect(submittedBody).toEqual({
        expected_version: 3,
        role: 'AGENT_VERIFICATEUR',
      }),
    )
  } finally {
    delete HTMLDialogElement.prototype.showModal
    delete HTMLDialogElement.prototype.close
  }
})

test('Admin can invite an Admin and select a PTF without binding it during invitation', async () => {
  let invitationBody
  const fetch = vi.fn((url, options = {}) => {
    if (options.method === 'POST') {
      invitationBody = JSON.parse(options.body)
      return Promise.resolve(
        new Response(
          JSON.stringify({
            id: 'invitation',
            user_id: 'new-admin',
            email: invitationBody.email,
            role: invitationBody.role,
            state: 'delivered',
            delivery_status: 'delivered',
            version: 1,
          }),
        ),
      )
    }
    if (String(url).includes('/auth/'))
      return Promise.resolve(new Response(JSON.stringify(session())))
    return Promise.resolve(
      new Response(JSON.stringify({ items: [], total: 0, page: 1, size: 20 })),
    )
  })
  stubFetch('fetch', fetch)
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '')
  }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open')
  }
  mount()
  fireEvent.click(
    await screen.findByRole('button', { name: 'Inviter un utilisateur' }),
  )
  const dialog = screen.getByRole('dialog')
  fireEvent.change(within(dialog).getByLabelText('Prénom *'), {
    target: { value: 'John' },
  })
  fireEvent.change(within(dialog).getByLabelText('Nom de famille *'), {
    target: { value: 'Doe' },
  })
  fireEvent.change(within(dialog).getByLabelText('Adresse e-mail *'), {
    target: { value: 'admin@example.test' },
  })
  await waitFor(() =>
    expect(within(dialog).getByLabelText('Rôle')).toBeEnabled(),
  )
  fireEvent.keyDown(within(dialog).getByLabelText('Rôle'), { key: 'ArrowDown' })
  expect(
    await screen.findByRole('option', { name: 'Admin technique' }),
  ).toBeVisible()
  expect(
    screen.getByRole('option', { name: 'Partenaire technique et financier' }),
  ).toBeVisible()
  fireEvent.click(screen.getByRole('option', { name: 'Admin technique' }))
  fireEvent.click(
    within(dialog).getByRole('button', { name: 'Envoyer l’invitation' }),
  )
  await waitFor(() =>
    expect(invitationBody).toEqual({
      email: 'admin@example.test',
      full_name: 'John Doe',
      first_name: 'John',
      last_name: 'Doe',
      role: 'ADMIN_PLATEFORME',
    }),
  )
  expect(
    fetch.mock.calls.some(([url]) => String(url).includes('/partners')),
  ).toBe(false)
})

test('late lifecycle completion after offline invalidation cannot restore protected queries', async () => {
  let finish
  const items = [
    {
      id: 'ordinary',
      email: 'ordinary@example.test',
      role: 'AGENT_SAISIE',
      state: 'active',
      version: 2,
    },
  ]
  const fetch = vi.fn((url, options) => {
    if (options?.method === 'PATCH')
      return new Promise((resolve) => {
        finish = resolve
      })
    return Promise.resolve(
      new Response(
        JSON.stringify(
          url.includes('/auth/')
            ? session()
            : { items: url.includes('/users?') ? items : [], total: 1 },
        ),
      ),
    )
  })
  stubFetch('fetch', fetch)
  // jsdom lacks native dialog methods; browser tests verify the real behavior.
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '')
  }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open')
  }
  try {
    const router = mount()
    await openActions('ordinary@example.test')
    fireEvent.click(await screen.findByRole('button', { name: 'Désactiver' }))
    fireEvent.click(
      screen.getByRole('button', { name: 'Confirmer la désactivation' }),
    )
    await waitFor(() => expect(finish).toBeTypeOf('function'))
    expect(
      fetch.mock.calls.find(([, o]) => o?.method === 'PATCH')[1],
    ).toMatchObject({
      method: 'PATCH',
      body: JSON.stringify({ expected_version: 2, deactivate: true }),
    })
    await act(async () => window.dispatchEvent(new Event('offline')))
    await screen.findByRole('heading', { name: 'Connexion indisponible' })
    await act(async () =>
      finish(
        new Response(
          JSON.stringify({ ...items[0], state: 'inactive', version: 3 }),
        ),
      ),
    )
    expect(screen.queryByText('Compte désactivé.')).not.toBeInTheDocument()
    expect(
      router.options.context.queryClient.getQueriesData({
        queryKey: ['access'],
      }),
    ).toEqual([])
    expect(
      fetch.mock.calls.filter(([, o]) => o?.method === 'PATCH'),
    ).toHaveLength(1)
  } finally {
    delete HTMLDialogElement.prototype.showModal
    delete HTMLDialogElement.prototype.close
  }
})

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

test('Admin withdraws application access and sees the persisted access state after refresh', async () => {
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '')
  }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open')
  }
  let user = {
    id: 'agent-access',
    email: 'agent@example.test',
    full_name: 'Access Agent',
    role: 'AGENT_SAISIE',
    state: 'active',
    version: 2,
    application_access: true,
    identity_source: 'standard',
  }
  stubFetch(
    'fetch',
    vi.fn(async (url, options = {}) => {
      if (String(url).includes('/auth/session'))
        return new Response(JSON.stringify(session()))
      if (options.method === 'PATCH') {
        const body = JSON.parse(options.body)
        expect(body).toEqual({ expected_version: 2, application_access: false })
        user = { ...user, application_access: false, version: 3 }
        return new Response(JSON.stringify(user))
      }
      return new Response(
        JSON.stringify({ items: [user], total: 1, page: 1, size: 20 }),
      )
    }),
  )
  mount()
  await openActions('Access Agent')
  fireEvent.click(
    await screen.findByRole('button', { name: 'Modifier l’accès' }),
  )
  fireEvent.click(
    screen.getByRole('checkbox', { name: 'Autoriser l’accès à SIGRE' }),
  )
  fireEvent.click(screen.getByRole('button', { name: 'Enregistrer' }))
  expect(await screen.findByRole('cell', { name: 'Retiré' })).toBeVisible()
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  delete HTMLDialogElement.prototype.showModal
  delete HTMLDialogElement.prototype.close
})

test('Admin assigns a waiting account only after choosing a role and cannot edit SSO roles', async () => {
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '')
  }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open')
  }
  const success = vi.spyOn(toast, 'success').mockImplementation(() => '')
  let account = {
    id: 'waiting-role',
    email: 'waiting@example.test',
    full_name: 'Waiting Role',
    role: null,
    state: 'active',
    version: 2,
    application_access: true,
    identity_source: 'standard',
  }
  const sso = {
    ...account,
    id: 'sso',
    email: 'sso@example.test',
    full_name: 'SSO User',
    role: 'AGENT_SAISIE',
    identity_source: 'keycloak',
  }
  const writes = []
  stubFetch(
    'fetch',
    vi.fn(async (url, options = {}) => {
      if (String(url).includes('/auth/session'))
        return new Response(JSON.stringify(session()))
      if (options.method === 'PATCH') {
        const body = JSON.parse(options.body)
        writes.push(body)
        account = { ...account, role: body.role, version: 3 }
        return new Response(JSON.stringify(account))
      }
      return new Response(
        JSON.stringify({ items: [account, sso], total: 2, page: 1, size: 20 }),
      )
    }),
  )
  try {
    mount()
    await openActions('Waiting Role')
    const buttons = await screen.findAllByRole('button', {
      name: 'Modifier le rôle',
    })
    expect(buttons).toHaveLength(1)
    expect(
      within(screen.getByText('SSO User').closest('tr')).queryByRole('button', {
        name: 'Modifier le rôle',
      }),
    ).not.toBeInTheDocument()
    fireEvent.click(buttons[0])
    const dialog = screen.getByRole('dialog', { name: 'Modifier le rôle' })
    fireEvent.submit(dialog.querySelector('form'))
    expect(await within(dialog).findByText('Choisissez un rôle.')).toBeVisible()
    expect(writes).toHaveLength(0)
    await selectOption(
      within(dialog).getByLabelText(/^Nouveau rôle/),
      'Agent superviseur et prévalidateur',
    )
    fireEvent.submit(dialog.querySelector('form'))
    expect(
      await screen.findByRole('cell', {
        name: 'Agent superviseur et prévalidateur',
      }),
    ).toBeVisible()
    expect(writes).toEqual([
      { expected_version: 2, role: 'AGENT_VERIFICATEUR' },
    ])
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(success).toHaveBeenCalledWith(
      'Rôle modifié. Une nouvelle connexion est nécessaire.',
    )
  } finally {
    success.mockRestore()
    delete HTMLDialogElement.prototype.showModal
    delete HTMLDialogElement.prototype.close
  }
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

async function selectOption(control, label) {
  await waitFor(() => expect(control).toBeEnabled())
  return selectLoadedOption(control, label)
}

// Offline tests unmount Query's event listener before the global cleanup event.
beforeEach(() => onlineManager.setOnline(true))
