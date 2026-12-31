import { selectOption } from '@/test/select-option'
import {
  fireEvent,
  render,
  screen,
  within,
  waitFor,
} from '@testing-library/react'
import { createMemoryHistory } from '@tanstack/react-router'
import { beforeEach, afterEach, expect, test, vi } from 'vitest'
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
const catalogue = [
  {
    key: 'partner.read',
    label: 'Consulter les partenaires',
    group: 'Partenaires',
    profiles: ['AGENT_SAISIE'],
    dependencies: [],
    defaults: ['AGENT_SAISIE'],
  },
  {
    key: 'project.read',
    label: 'Consulter les projets',
    group: 'Projets',
    profiles: ['AGENT_SAISIE'],
    dependencies: ['partner.read'],
    defaults: ['AGENT_SAISIE'],
  },
]
const role = {
  id: 'AGENT_SAISIE',
  key: 'sigre_agent_saisie',
  name: 'Agent de saisie',
  profile: 'AGENT_SAISIE',
  version: 1,
  active: true,
  native: true,
  user_count: 2,
  permissions: ['partner.read', 'project.read'],
  allowed_actions: ['configure', 'restore', 'copy'],
}
function mount({
  staleCopy = false,
  lostCreate = false,
  reloadFailure = false,
  invalidCreate = false,
  catalogueFailure = false,
} = {}) {
  const rows = [{ ...role }]
  const writes = []
  let detailReads = 0
  let catalogueReads = 0
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url, options = {}) => {
      let data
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
      else if (url.includes('/permissions/')) {
        catalogueReads += 1
        if (catalogueFailure && catalogueReads === 2)
          throw new TypeError('Failed to fetch')
        data = { permissions: catalogue }
      } else if (reloadFailure && url.includes('/impact/'))
        return new Response(
          JSON.stringify({
            code: 'role_stale',
            message: 'Ce rôle a été modifié.',
          }),
          { status: 409 },
        )
      else if (options.method === 'POST') {
        writes.push(JSON.parse(options.body))
        if (invalidCreate && writes.length === 1)
          return new Response(
            JSON.stringify({
              code: 'invalid',
              message: 'Vérifiez les permissions.',
            }),
            { status: 422 },
          )
        if (lostCreate) throw new TypeError('Failed to fetch')
        if (staleCopy && writes.length === 1) {
          rows[0] = { ...rows[0], version: 2 }
          return new Response(
            JSON.stringify({
              code: 'role_stale',
              message: 'Ce rôle a été modifié.',
            }),
            { status: 409 },
          )
        }
        data = {
          ...role,
          id: 'custom',
          key: 'sigre_custom_test',
          name: writes.at(-1).name,
          permissions: writes.at(-1).permissions,
        }
        rows.push(data)
      } else if (url.includes('/AGENT_SAISIE/')) {
        detailReads += 1
        if (reloadFailure && detailReads === 2)
          throw new TypeError('Failed to fetch')
        data =
          reloadFailure && detailReads > 2
            ? { ...rows[0], version: 2, permissions: [] }
            : rows[0]
      } else
        data = {
          object: 'list',
          data: rows,
          count: rows.length,
          next: null,
          previous: null,
        }
      return new Response(JSON.stringify(data), {
        status: options.method === 'POST' ? 201 : 200,
      })
    }),
  )
  render(
    <App
      router={makeRouter(
        createMemoryHistory({ initialEntries: ['/access/roles'] }),
      )}
    />,
  )
  return writes
}

test('creating from scratch stays unsaved until the permission-page confirmation', async () => {
  const writes = mount()
  fireEvent.click(await screen.findByRole('button', { name: 'Créer un rôle' }))
  const modal = screen.getByRole('dialog', { name: 'Créer un rôle' })
  fireEvent.change(within(modal).getByLabelText('Nom du rôle *'), {
    target: { value: 'Lecture limitée' },
  })
  fireEvent.click(
    within(modal).getByLabelText('Définir les permissions manuellement'),
  )
  fireEvent.click(
    within(modal).getByRole('button', { name: 'Configurer les permissions' }),
  )
  expect(
    await screen.findByRole('heading', { name: 'Lecture limitée' }),
  ).toBeVisible()
  expect(screen.getByLabelText('Consulter les partenaires')).not.toBeChecked()
  expect(writes).toHaveLength(0)
  expect(screen.queryByText('Identifiant du rôle')).not.toBeInTheDocument()
  fireEvent.click(screen.getByLabelText('Consulter les partenaires'))
  fireEvent.click(screen.getByRole('button', { name: 'Créer le rôle' }))
  expect(
    await screen.findByRole('cell', { name: 'Lecture limitée' }),
  ).toBeVisible()
  expect(writes).toEqual([
    { name: 'Lecture limitée', permissions: ['partner.read'] },
  ])
})

test('a hidden missing prerequisite still gives visible feedback without writing', async () => {
  const writes = mount()
  fireEvent.click(await screen.findByRole('button', { name: 'Créer un rôle' }))
  fireEvent.change(screen.getByLabelText('Nom du rôle *'), {
    target: { value: 'Projet seulement' },
  })
  fireEvent.click(
    screen.getByRole('button', { name: 'Configurer les permissions' }),
  )
  fireEvent.click(await screen.findByLabelText('Consulter les projets'))
  fireEvent.change(screen.getByLabelText('Rechercher une permission'), {
    target: { value: 'partenaires' },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Créer le rôle' }))
  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Vérifiez les informations saisies.',
  )
  expect(writes).toHaveLength(0)
  await waitFor(() =>
    expect(screen.getByLabelText('Consulter les projets')).toHaveFocus(),
  )
  expect(screen.getByLabelText('Consulter les partenaires')).not.toBeChecked()
})

test('copy creation recovers from a changed source and preserves chosen permissions', async () => {
  const writes = mount({ staleCopy: true })
  fireEvent.click(await screen.findByRole('button', { name: 'Créer un rôle' }))
  fireEvent.change(screen.getByLabelText('Nom du rôle *'), {
    target: { value: 'Copie limitée' },
  })
  fireEvent.click(screen.getByLabelText('Copier les permissions d’un rôle'))
  await selectOption(
    screen.getByRole('combobox', { name: 'Rôle à copier' }),
    'Agent de saisie',
  )
  fireEvent.click(
    screen.getByRole('button', { name: 'Configurer les permissions' }),
  )
  fireEvent.click(await screen.findByLabelText('Consulter les projets'))
  fireEvent.click(screen.getByRole('button', { name: 'Créer le rôle' }))
  fireEvent.click(
    await screen.findByRole('button', { name: 'Recharger le rôle' }),
  )
  const dialog = await screen.findByRole('dialog', { name: 'Créer un rôle' })
  expect(within(dialog).getByLabelText('Nom du rôle *')).toHaveValue(
    'Copie limitée',
  )
  const configure = within(dialog).getByRole('button', {
    name: 'Configurer les permissions',
  })
  await waitFor(() => expect(configure).toBeEnabled())
  fireEvent.click(configure)
  expect(
    await screen.findByLabelText('Consulter les projets'),
  ).not.toBeChecked()
  fireEvent.click(screen.getByRole('button', { name: 'Créer le rôle' }))
  expect(
    await screen.findByRole('cell', { name: 'Copie limitée' }),
  ).toBeVisible()
  expect(writes.at(-1)).toMatchObject({
    source_version: 2,
    permissions: ['partner.read'],
  })
  expect(
    fetch.mock.calls.some(([url]) => String(url).includes('/roles/new/')),
  ).toBe(false)
})

test('uncertain creation cannot be retried after editing draft information', async () => {
  const writes = mount({ lostCreate: true })
  fireEvent.click(await screen.findByRole('button', { name: 'Créer un rôle' }))
  fireEvent.change(screen.getByLabelText('Nom du rôle *'), {
    target: { value: 'Lecture' },
  })
  fireEvent.click(
    screen.getByRole('button', { name: 'Configurer les permissions' }),
  )
  fireEvent.click(await screen.findByRole('button', { name: 'Créer le rôle' }))
  await screen.findByRole('alert')
  expect(screen.getByRole('button', { name: 'Créer le rôle' })).toBeDisabled()
  fireEvent.click(
    screen.getByRole('button', { name: 'Modifier les informations' }),
  )
  fireEvent.change(screen.getByLabelText('Nom du rôle *'), {
    target: { value: 'Lecture modifiée' },
  })
  fireEvent.click(
    screen.getByRole('button', { name: 'Configurer les permissions' }),
  )
  expect(
    await screen.findByRole('button', { name: 'Créer le rôle' }),
  ).toBeDisabled()
  expect(writes).toHaveLength(1)
})

test('a failed conflict reload retains edits until an explicit reload succeeds', async () => {
  mount({ reloadFailure: true })
  fireEvent.click(await screen.findByRole('link', { name: 'Configurer' }))
  fireEvent.click(await screen.findByLabelText('Consulter les projets'))
  fireEvent.click(
    screen.getByRole('button', { name: 'Enregistrer les modifications' }),
  )
  fireEvent.click(
    await screen.findByRole('button', { name: 'Recharger le rôle' }),
  )
  await screen.findByText(/Le rechargement a échoué/)
  expect(screen.getByLabelText('Consulter les partenaires')).toBeChecked()
  expect(screen.getByLabelText('Consulter les projets')).not.toBeChecked()
  expect(
    screen.getByRole('button', { name: 'Enregistrer les modifications' }),
  ).toBeDisabled()
  fireEvent.click(screen.getByRole('button', { name: 'Recharger le rôle' }))
  await waitFor(() =>
    expect(
      screen.getByLabelText('Consulter les partenaires'),
    ).not.toBeChecked(),
  )
  expect(screen.queryByText(/Le rechargement a échoué/)).not.toBeInTheDocument()
})

test('a definitive create validation rejection remains correctable', async () => {
  const writes = mount({ invalidCreate: true })
  fireEvent.click(await screen.findByRole('button', { name: 'Créer un rôle' }))
  fireEvent.change(screen.getByLabelText('Nom du rôle *'), {
    target: { value: 'Lecture corrigée' },
  })
  fireEvent.click(
    screen.getByRole('button', { name: 'Configurer les permissions' }),
  )
  fireEvent.click(await screen.findByRole('button', { name: 'Créer le rôle' }))
  await screen.findByRole('alert')
  fireEvent.click(screen.getByLabelText('Consulter les partenaires'))
  fireEvent.click(screen.getByRole('button', { name: 'Créer le rôle' }))
  expect(
    await screen.findByRole('cell', { name: 'Lecture corrigée' }),
  ).toBeVisible()
  expect(writes).toHaveLength(2)
})

test('creating recovers a failed catalogue refresh without losing its draft', async () => {
  mount({ catalogueFailure: true, staleCopy: true })
  fireEvent.click(await screen.findByRole('button', { name: 'Créer un rôle' }))
  fireEvent.change(screen.getByLabelText('Nom du rôle *'), {
    target: { value: 'Lecture conservée' },
  })
  fireEvent.click(
    screen.getByRole('button', { name: 'Configurer les permissions' }),
  )
  fireEvent.click(await screen.findByLabelText('Consulter les partenaires'))
  fireEvent.click(screen.getByRole('button', { name: 'Créer le rôle' }))
  fireEvent.click(
    await screen.findByRole('button', { name: 'Recharger le rôle' }),
  )
  const firstModal = await screen.findByRole('dialog', {
    name: 'Créer un rôle',
  })
  await waitFor(() =>
    expect(
      fetch.mock.calls.filter(([url]) => url.includes('/permissions/')),
    ).toHaveLength(2),
  )
  fireEvent.click(
    within(firstModal).getByRole('button', {
      name: 'Configurer les permissions',
    }),
  )
  await screen.findByText(/Le rechargement a échoué/)
  expect(screen.getByLabelText('Consulter les partenaires')).toBeChecked()
  fireEvent.click(screen.getByRole('button', { name: 'Recharger le rôle' }))
  const modal = await screen.findByRole('dialog', { name: 'Créer un rôle' })
  fireEvent.click(
    within(modal).getByRole('button', { name: 'Configurer les permissions' }),
  )
  await waitFor(() =>
    expect(screen.getByRole('button', { name: 'Créer le rôle' })).toBeEnabled(),
  )
  expect(screen.getByLabelText('Consulter les partenaires')).toBeChecked()
  fireEvent.click(screen.getByRole('button', { name: 'Créer le rôle' }))
  expect(
    await screen.findByRole('cell', { name: 'Lecture conservée' }),
  ).toBeVisible()
})
