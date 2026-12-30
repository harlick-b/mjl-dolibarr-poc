import {
  act,
  fireEvent,
  render,
  screen,
  within,
  waitFor,
} from '@testing-library/react'
import { createMemoryHistory } from '@tanstack/react-router'
import { beforeEach, afterEach, test, expect, vi } from 'vitest'
import { App, makeRouter } from '@/App/router'
beforeEach(() => {
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
  }
})
afterEach(() => {
  delete HTMLDialogElement.prototype.showModal
  delete HTMLDialogElement.prototype.close
})
function mount({
  loseSaveResponse = false,
  admin = false,
  readOnly = false,
  denied = false,
  initialExceptions = {},
  dependencyScenario = false,
} = {}) {
  let failUsers = false
  let exceptions = initialExceptions
  let version = 1
  const writes = []
  const account = {
    id: 'target',
    email: 'target@example.test',
    full_name: 'Personne Test',
    role: admin ? 'ADMIN_PLATEFORME' : 'AGENT_SAISIE',
    role_name: admin ? 'Administrateur' : 'Agent de saisie',
    role_profile: admin ? 'ADMIN_PLATEFORME' : 'AGENT_SAISIE',
    state: 'active',
    version: 1,
    application_access: true,
    identity_source: 'standard',
    allowed_actions: ['permissions', 'access', 'role', 'deactivate'],
  }
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url, options = {}) => {
      let data
      const body = options.body ? JSON.parse(options.body) : null
      if (url.includes('/auth/'))
        data = {
          state: 'verified',
          csrf: 'fixture',
          user: {
            id: 'admin',
            email: 'admin@example.test',
            role: readOnly ? 'GARDE_DES_SCEAUX' : 'ADMIN_PLATEFORME',
            permissions: ['accounts.read'],
          },
          expires_at: new Date(Date.now() + 60000).toISOString(),
        }
      else if (url.includes('/permissions')) {
        if (options.method === 'PATCH') {
          exceptions = body.exceptions
          version++
          writes.push(body)
          if (loseSaveResponse) throw new TypeError('Network response lost')
        }
        const choices = url.endsWith('/preview') ? body.exceptions : exceptions
        data = {
          user_id: 'target',
          full_name: account.full_name,
          email: account.email,
          identity_source: 'standard',
          role_name: account.role_name,
          version,
          role_version: 1,
          editable: !admin && !readOnly,
          exceptions: choices,
          permissions: [
            {
              key: admin ? 'accounts.read' : 'partner.read',
              label: admin
                ? 'Consulter les comptes utilisateurs'
                : 'Consulter les partenaires',
              group: 'Partenaires',
              role_allowed: true,
              allowed: !denied && choices['partner.read'] !== 'deny',
              reason: denied
                ? 'access_denied'
                : choices['partner.read'] === 'deny'
                  ? 'individual_denial'
                  : 'allowed',
              dependencies: [],
            },
            ...(dependencyScenario
              ? [
                  {
                    key: 'pta.read',
                    label: 'Consulter les PTA',
                    group: 'PTA',
                    role_allowed: true,
                    allowed: true,
                    reason: 'allowed',
                    dependencies: [],
                  },
                  {
                    key: 'project.read',
                    label: 'Consulter les projets',
                    group: 'Projets',
                    role_allowed: true,
                    allowed: false,
                    reason: 'dependency_denied',
                    dependencies: ['partner.read', 'pta.read'],
                  },
                ]
              : []),
          ],
        }
      } else if (url.includes('/roles/'))
        data = {
          data: [
            {
              id: 'AGENT_SAISIE',
              name: 'Agent de saisie',
              profile: 'AGENT_SAISIE',
              active: true,
            },
          ],
          next: null,
          previous: null,
          count: 1,
          object: 'list',
        }
      else if (failUsers) return new Response('{}', { status: 503 })
      else data = { items: [account], total: 1, page: 1, size: 20 }
      return new Response(JSON.stringify(data), { status: 200 })
    }),
  )
  const router = makeRouter(
    createMemoryHistory({ initialEntries: ['/access/users'] }),
  )
  render(<App router={router} />)
  return {
    writes,
    router,
    failUsers: () => {
      failUsers = true
    },
  }
}
test('individual denial is previewed, saved and retained when reopening permissions', async () => {
  const { writes } = mount()
  fireEvent.click(
    await screen.findByRole('button', { name: 'Permissions', exact: true }),
  )
  const drawer = await screen.findByRole('dialog', {
    name: 'Permissions de Personne Test',
  })
  fireEvent.click(
    await within(drawer).findByRole('button', {
      name: /Consulter les partenaires/,
    }),
  )
  expect(
    within(drawer).getByLabelText('Selon le rôle (Autorisé)'),
  ).toBeChecked()
  expect(within(drawer).queryByText('Authentification')).not.toBeInTheDocument()
  expect(
    within(drawer).queryByText(
      'Cette permission suivra les changements du rôle.',
    ),
  ).not.toBeInTheDocument()
  expect(
    within(drawer).queryByRole('button', { name: 'Enregistrer' }),
  ).not.toBeInTheDocument()
  fireEvent.click(within(drawer).getByLabelText('Refuser', { exact: true }))
  await waitFor(() =>
    expect(
      within(drawer).getByRole('button', { name: 'Enregistrer' }),
    ).toBeEnabled(),
  )
  expect(
    within(drawer).getByRole('button', { name: /Consulter les partenaires/ }),
  ).toHaveTextContent('Refusé')
  fireEvent.click(within(drawer).getByRole('button', { name: 'Enregistrer' }))
  await waitFor(() =>
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument(),
  )
  expect(writes[0].exceptions).toEqual({ 'partner.read': 'deny' })
  fireEvent.click(
    screen.getByRole('button', { name: 'Permissions', exact: true }),
  )
  const again = await screen.findByRole('dialog', {
    name: 'Permissions de Personne Test',
  })
  fireEvent.click(
    await within(again).findByRole('button', {
      name: /Consulter les partenaires/,
    }),
  )
  expect(within(again).getByLabelText('Refuser', { exact: true })).toBeChecked()
  fireEvent.click(within(again).getByLabelText('Selon le rôle (Autorisé)'))
  await waitFor(() =>
    expect(
      within(again).getByRole('button', { name: 'Enregistrer' }),
    ).toBeEnabled(),
  )
  fireEvent.click(within(again).getByRole('button', { name: 'Enregistrer' }))
  await waitFor(() => expect(writes).toHaveLength(2))
  expect(writes[1].exceptions).toEqual({})
})

test('failed Users refresh keeps the open permission draft and offers retry', async () => {
  const { router, failUsers } = mount()
  fireEvent.click(
    await screen.findByRole('button', { name: 'Permissions', exact: true }),
  )
  const drawer = await screen.findByRole('dialog')
  fireEvent.click(
    await within(drawer).findByRole('button', {
      name: /Consulter les partenaires/,
    }),
  )
  fireEvent.click(within(drawer).getByLabelText('Refuser', { exact: true }))
  await waitFor(() =>
    expect(
      within(drawer).getByRole('button', { name: 'Enregistrer' }),
    ).toBeEnabled(),
  )
  failUsers()
  await act(() =>
    router.options.context.queryClient.invalidateQueries({
      queryKey: ['access'],
    }),
  )
  expect(screen.getByRole('dialog')).toBe(drawer)
  expect(
    within(drawer).getByLabelText('Refuser', { exact: true }),
  ).toBeChecked()
  expect(
    await screen.findByRole('button', { name: 'Réessayer' }),
  ).toBeInTheDocument()
})

test('lost save response requires reconciliation and reloads committed rights', async () => {
  const { writes } = mount({ loseSaveResponse: true })
  fireEvent.click(
    await screen.findByRole('button', { name: 'Permissions', exact: true }),
  )
  const drawer = await screen.findByRole('dialog')
  fireEvent.click(
    await within(drawer).findByRole('button', {
      name: /Consulter les partenaires/,
    }),
  )
  fireEvent.click(within(drawer).getByLabelText('Refuser', { exact: true }))
  const save = within(drawer).getByRole('button', { name: 'Enregistrer' })
  await waitFor(() => expect(save).toBeEnabled())
  fireEvent.click(save)
  expect(await within(drawer).findByRole('alert')).toHaveTextContent(
    'L’enregistrement n’a pas pu être confirmé',
  )
  expect(save).toBeDisabled()
  expect(
    within(drawer).getByLabelText('Refuser', { exact: true }),
  ).toBeChecked()
  expect(writes).toHaveLength(1)
  fireEvent.click(within(drawer).getByLabelText('Selon le rôle (Autorisé)'))
  expect(
    within(drawer).queryByRole('button', { name: 'Enregistrer' }),
  ).not.toBeInTheDocument()
  expect(within(drawer).getByRole('alert')).toHaveTextContent(
    'L’enregistrement n’a pas pu être confirmé',
  )
  fireEvent.click(within(drawer).getByRole('button', { name: 'Recharger' }))
  await waitFor(() =>
    expect(within(drawer).queryByRole('alert')).not.toBeInTheDocument(),
  )
  fireEvent.click(
    within(drawer).getByRole('button', { name: /Consulter les partenaires/ }),
  )
  expect(
    within(drawer).getByLabelText('Refuser', { exact: true }),
  ).toBeChecked()
  expect(
    within(drawer).queryByRole('button', { name: 'Enregistrer' }),
  ).not.toBeInTheDocument()
  expect(writes).toHaveLength(1)
})

test.each([false, true])(
  'protected Admin shows plain capabilities with access restriction when needed (%s)',
  async (denied) => {
    mount({ admin: true, denied })
    fireEvent.click(
      await screen.findByRole('button', { name: 'Consulter', exact: true }),
    )
    const drawer = await screen.findByRole('dialog')
    expect(
      await within(drawer).findByText('Consulter les comptes utilisateurs'),
    ).toBeVisible()
    expect(within(drawer).queryByRole('searchbox')).not.toBeInTheDocument()
    expect(within(drawer).queryByRole('checkbox')).not.toBeInTheDocument()
    expect(
      within(drawer).queryByRole('button', { name: /Consulter les comptes/ }),
    ).not.toBeInTheDocument()
    expect(
      within(drawer).queryByText(/^(Autorisé|Refusé)$/),
    ).not.toBeInTheDocument()
    expect(
      within(drawer).queryByText('Authentification'),
    ).not.toBeInTheDocument()
    expect(
      within(drawer).queryAllByText(
        'Le compte ou son accès est désactivé, ou son rôle est indisponible.',
      ),
    ).toHaveLength(denied ? 1 : 0)
  },
)

test('GS inspection keeps effective rights and explanations without editable choices', async () => {
  mount({ readOnly: true, denied: true })
  fireEvent.click(
    await screen.findByRole('button', { name: 'Consulter', exact: true }),
  )
  const drawer = await screen.findByRole('dialog')
  fireEvent.click(
    await within(drawer).findByRole('button', {
      name: /Consulter les partenaires/,
    }),
  )
  expect(within(drawer).getByText('Refusé')).toBeVisible()
  expect(
    within(drawer).getByText(
      'Le compte ou son accès est désactivé, ou son rôle est indisponible.',
    ),
  ).toBeVisible()
  expect(within(drawer).queryByRole('radio')).not.toBeInTheDocument()
  expect(
    within(drawer).queryByRole('button', { name: 'Enregistrer' }),
  ).not.toBeInTheDocument()
})

test('custom filter retains a redundant explicit allow and permits returning to inheritance', async () => {
  const { writes } = mount({ initialExceptions: { 'partner.read': 'allow' } })
  fireEvent.click(
    await screen.findByRole('button', { name: 'Permissions', exact: true }),
  )
  const drawer = await screen.findByRole('dialog')
  fireEvent.click(
    await within(drawer).findByLabelText('Permissions personnalisées (1)'),
  )
  fireEvent.click(
    within(drawer).getByRole('button', { name: /Consulter les partenaires/ }),
  )
  expect(
    within(drawer).getByLabelText('Autoriser', { exact: true }),
  ).toBeChecked()
  expect(
    within(drawer).getByText(
      'Cette autorisation sera conservée si les permissions du rôle évoluent.',
    ),
  ).toBeVisible()
  fireEvent.click(within(drawer).getByLabelText('Selon le rôle (Autorisé)'))
  expect(
    within(drawer).getByRole('button', { name: /Consulter les partenaires/ }),
  ).toBeVisible()
  expect(
    within(drawer).queryByText(
      'Cette autorisation sera conservée si les permissions du rôle évoluent.',
    ),
  ).not.toBeInTheDocument()
  const save = within(drawer).getByRole('button', { name: 'Enregistrer' })
  await waitFor(() => expect(save).toBeEnabled())
  fireEvent.click(save)
  await waitFor(() => expect(writes).toHaveLength(1))
  expect(writes[0].exceptions).toEqual({})
})

test('a blocked action names only its denied prerequisites', async () => {
  mount({
    dependencyScenario: true,
    initialExceptions: { 'partner.read': 'deny' },
  })
  fireEvent.click(
    await screen.findByRole('button', { name: 'Permissions', exact: true }),
  )
  const drawer = await screen.findByRole('dialog')
  fireEvent.click(
    await within(drawer).findByRole('button', {
      name: /Consulter les projets/,
    }),
  )
  expect(
    within(drawer).getByText('Nécessite : Consulter les partenaires.'),
  ).toBeVisible()
  expect(
    within(drawer).queryByText(/Nécessite :.*Consulter les PTA/),
  ).not.toBeInTheDocument()
})
