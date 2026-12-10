import { act, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryHistory } from '@tanstack/react-router'
import { afterEach, expect, test, vi } from 'vitest'
import { toast } from 'sonner'
import { App, makeRouter } from '@/App/router'

afterEach(() => {
  toast.dismiss()
  window.dispatchEvent(new Event('online'))
  vi.unstubAllGlobals()
})

function renderPartnersForEdit({
  failCreateOnce = false,
  failEditOnce = false,
  loseLogoResponseOnce = false,
} = {}) {
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
  }
  let partner = {
    id: 'partner-1',
    name: 'Partenaire initial',
    description: 'Description initiale',
    active: true,
    project_count: 1,
    allowed_actions: ['edit'],
    has_logo: false,
    logo_version: 1,
  }
  const update = vi.fn()
  let createAttempts = 0
  let editAttempts = 0
  let logoAttempts = 0
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url, options = {}) => {
      const path = new URL(url, window.location.origin).pathname
      if (path.endsWith('/auth/session'))
        return new Response(
          JSON.stringify({
            state: 'verified',
            csrf: 'csrf',
            user: {
              id: 'validator',
              email: 'validator@example.test',
              role: 'VALIDATEUR_DEFINITIF',
            },
            expires_at: new Date(Date.now() + 60_000).toISOString(),
          }),
        )
      if (path === '/api/v1/partners/partner-1/') {
        const body = JSON.parse(options.body)
        update(body)
        editAttempts += 1
        if (failEditOnce && editAttempts === 1)
          return new Response(
            JSON.stringify({ message: 'Modification indisponible.' }),
            { status: 503 },
          )
        partner = { ...partner, ...body }
        delete partner.expected
        return new Response(JSON.stringify(partner))
      }
      if (path.endsWith('/logo/') && options.method === 'PUT') {
        logoAttempts += 1
        const expected = new URL(url, window.location.origin).searchParams.get(
          'expected_version',
        )
        if (Number(expected) !== partner.logo_version)
          return new Response('{}', { status: 409 })
        partner = {
          ...partner,
          has_logo: true,
          logo_version: partner.logo_version + 1,
        }
        if (loseLogoResponseOnce && logoAttempts === 1)
          throw new TypeError('Lost response')
        return new Response(
          JSON.stringify({ has_logo: true, version: partner.logo_version }),
        )
      }
      if (path.endsWith('/partners/') && options.method === 'POST') {
        createAttempts += 1
        if (failCreateOnce && createAttempts === 1)
          return new Response(
            JSON.stringify({ message: 'Création indisponible.' }),
            { status: 503 },
          )
        partner = {
          ...partner,
          id: 'partner-created',
          ...JSON.parse(options.body),
        }
        return new Response(JSON.stringify(partner), { status: 201 })
      }
      if (path.endsWith('/partners/'))
        return new Response(
          JSON.stringify({
            object: 'list',
            data: [partner],
            count: 1,
            next: null,
            previous: null,
          }),
        )
      return new Response('{}', { status: 404 })
    }),
  )
  const router = makeRouter(
    createMemoryHistory({ initialEntries: ['/partners'] }),
  )
  render(<App router={router} />)
  const replacePartners = (data) => {
    if (data[0]) partner = data[0]
    const [entry] = router.options.context.queryClient.getQueriesData({
      queryKey: ['/api/v1/partners', 'validator'],
    })
    act(() => {
      router.options.context.queryClient.setQueryData(
        entry[0],
        Object.assign([...data], {
          object: 'list',
          count: data.length,
          next: null,
          previous: null,
        }),
      )
    })
  }
  return {
    update,
    replacePartners,
    partner: () => partner,
    createAttempts: () => createAttempts,
  }
}

test('a committed logo with a lost response retries without creating another Partner', async () => {
  const user = userEvent.setup()
  const state = renderPartnersForEdit({ loseLogoResponseOnce: true })
  await user.click(
    await screen.findByRole('button', { name: 'Créer un partenaire' }),
  )
  const dialog = screen.getByRole('dialog')
  await user.type(
    within(dialog).getByRole('textbox', { name: 'Nom *' }),
    'Nouveau partenaire',
  )
  await user.upload(
    within(dialog).getByLabelText('Logo (PNG ou JPEG)'),
    new File(['png'], 'logo.png', { type: 'image/png' }),
  )
  await user.click(within(dialog).getByRole('button', { name: 'Enregistrer' }))
  await within(dialog).findByText(
    'Le partenaire est créé. Vous pouvez réessayer l’envoi du logo.',
    {},
    { timeout: 5000 },
  )
  await within(dialog).findByRole('alert')
  await user.click(within(dialog).getByRole('button', { name: 'Enregistrer' }))
  await waitFor(() =>
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument(),
  )
  expect(state.createAttempts()).toBe(1)
  expect(state.partner().has_logo).toBe(true)
  expect(document.querySelector('img[src*="/logo/"]')).toHaveAttribute(
    'src',
    expect.stringContaining('version=3'),
  )
})

test('failed Partner creation keeps its draft visible for retry', async () => {
  const user = userEvent.setup()
  const errorToast = vi.spyOn(toast, 'error')
  renderPartnersForEdit({ failCreateOnce: true })
  await user.click(
    await screen.findByRole('button', { name: 'Créer un partenaire' }),
  )
  const dialog = screen.getByRole('dialog')
  const name = within(dialog).getByRole('textbox', { name: 'Nom *' })
  await user.type(name, 'Nouveau partenaire')

  await user.click(within(dialog).getByRole('button', { name: 'Enregistrer' }))

  expect(await within(dialog).findByRole('alert')).toHaveTextContent(
    'Service indisponible. Réessayez plus tard.',
  )
  expect(name).toHaveValue('Nouveau partenaire')
  expect(errorToast).not.toHaveBeenCalled()

  await user.click(within(dialog).getByRole('button', { name: 'Enregistrer' }))
  await waitFor(() =>
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument(),
  )
  expect(await screen.findByText('Nouveau partenaire')).toBeVisible()
})

test('failed Partner edit keeps the draft visible and retries with its starting values', async () => {
  const user = userEvent.setup()
  const errorToast = vi.spyOn(toast, 'error')
  const { update, replacePartners, partner } = renderPartnersForEdit({
    failEditOnce: true,
  })
  await user.click(await screen.findByRole('button', { name: 'Modifier' }))
  const dialog = screen.getByRole('dialog')
  const name = within(dialog).getByRole('textbox', { name: 'Nom *' })
  const description = within(dialog).getByRole('textbox', {
    name: 'Description',
  })
  await user.clear(name)
  await user.type(name, 'Partenaire saisi')
  await user.clear(description)
  await user.type(description, 'Description saisie')

  replacePartners([
    {
      ...partner(),
      name: 'Partenaire actualisé',
      description: 'Description actualisée',
    },
  ])
  expect(name).toHaveValue('Partenaire saisi')
  expect(description).toHaveValue('Description saisie')

  await user.click(within(dialog).getByRole('button', { name: 'Enregistrer' }))
  expect(await within(dialog).findByRole('alert')).toHaveTextContent(
    'Service indisponible. Réessayez plus tard.',
  )
  expect(name).toHaveValue('Partenaire saisi')
  expect(errorToast).not.toHaveBeenCalled()

  await user.click(within(dialog).getByRole('button', { name: 'Enregistrer' }))
  await waitFor(() => expect(update).toHaveBeenCalledTimes(2))
  expect(update).toHaveBeenLastCalledWith({
    name: 'Partenaire saisi',
    description: 'Description saisie',
    expected: {
      name: 'Partenaire initial',
      description: 'Description initiale',
    },
  })
  await waitFor(() =>
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument(),
  )
  expect(await screen.findByText('Partenaire saisi')).toBeVisible()
})

test('removing the Partner being edited closes the dialog and focuses the heading', async () => {
  const user = userEvent.setup()
  const { replacePartners } = renderPartnersForEdit()
  const heading = await screen.findByRole('heading', {
    name: 'Partenaires',
    level: 1,
  })
  await user.click(screen.getByRole('button', { name: 'Modifier' }))

  replacePartners([])

  await waitFor(() =>
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument(),
  )
  await waitFor(() => expect(heading).toHaveFocus())
})
