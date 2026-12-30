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
function mount({ loseSaveResponse = false } = {}) {
  let failUsers = false
  let exceptions = {}
  let version = 1
  const writes = []
  const account = {
    id: 'target',
    email: 'target@example.test',
    full_name: 'Personne Test',
    role: 'AGENT_SAISIE',
    role_name: 'Agent de saisie',
    role_profile: 'AGENT_SAISIE',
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
            role: 'ADMIN_PLATEFORME',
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
          role_name: 'Agent de saisie',
          version,
          role_version: 1,
          editable: true,
          exceptions: choices,
          permissions: [
            {
              key: 'partner.read',
              label: 'Consulter les partenaires',
              group: 'Partenaires',
              role_allowed: true,
              allowed: choices['partner.read'] !== 'deny',
              reason:
                choices['partner.read'] === 'deny'
                  ? 'individual_denial'
                  : 'allowed',
              dependencies: [],
            },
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
  expect(save).toBeDisabled()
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
    within(drawer).getByRole('button', { name: 'Enregistrer' }),
  ).toBeDisabled()
  expect(writes).toHaveLength(1)
})
