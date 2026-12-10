import {
  render,
  screen,
  fireEvent,
  waitFor,
  within,
} from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { RestClientProvider } from '@/context/RestClientProvider'
import { UserContext } from '@/context/UserProvider'
import { Projects } from './Projects'

vi.mock('@tanstack/react-router', () => ({
  Link: ({ children }) => <a>{children}</a>,
}))

test('Supervisor search retains selected names across searches and saves optional assignments with a frozen Validator draft', async () => {
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
  }
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  const page = (rows) =>
    Object.assign(rows, { count: rows.length, next: null, previous: null })
  const list = vi.fn(
    (path, params) => async () =>
      path.includes('partners')
        ? page([{ id: 'partner', name: 'Partenaire', active: true }])
        : page(params.q ? [] : [{ id: 'supervisor', full_name: 'Aïcha' }]),
  )
  const edit = vi.fn().mockResolvedValue({})
  const project = {
    id: 'project',
    partner_name: 'Partenaire',
    name: 'Projet',
    reference: 'PRJ',
    state: 'active',
    version: 1,
    supervisor_ids: [],
    allowed_actions: ['edit'],
  }
  const options = {
    supervisors: [{ id: 'supervisor', full_name: 'Aïcha', eligible: true }],
    validators: [{ id: 'validator', full_name: 'Jeanne', eligible: true }],
    reviewer_version: 1,
    validator_recipient_id: null,
  }
  const view = (reviewers) => (
    <QueryClientProvider client={client}>
      <RestClientProvider client={{ list }}>
        <UserContext.Provider value={{ data: { user: { id: 'validator' } } }}>
          <Projects
            result={[project]}
            canCreate
            onEdit={edit}
            reviewerChoices={reviewers}
          />
        </UserContext.Provider>
      </RestClientProvider>
    </QueryClientProvider>
  )
  const { rerender } = render(view(options))
  fireEvent.click(screen.getByRole('button', { name: 'Modifier' }))
  const dialog = screen.getByRole('dialog')
  expect(
    within(dialog).getByText('Partenaire', { selector: 'p' }),
  ).toBeVisible()
  fireEvent.click(
    within(dialog).getByRole('button', { name: 'Rechercher un superviseur' }),
  )
  fireEvent.click(await within(dialog).findByRole('option', { name: 'Aïcha' }))
  fireEvent.change(within(dialog).getByRole('searchbox'), {
    target: { value: 'absent' },
  })
  await waitFor(() =>
    expect(
      within(dialog).queryByRole('option', { name: 'Aïcha', selected: false }),
    ).toBeNull(),
  )
  expect(within(dialog).getByRole('button', { name: /Aïcha/ })).toBeVisible()
  fireEvent.keyDown(
    within(dialog).getByLabelText(
      'Validateur destinataire des emails - tous les projets',
    ),
    { key: 'ArrowDown' },
  )
  fireEvent.click(await screen.findByRole('option', { name: 'Jeanne' }))
  rerender(view({ ...options, reviewer_version: 2 }))
  fireEvent.click(within(dialog).getByRole('button', { name: 'Enregistrer' }))
  await waitFor(() =>
    expect(edit).toHaveBeenCalledWith(
      project,
      'Projet',
      1,
      null,
      'validator',
      1,
      ['supervisor'],
      null,
    ),
  )
})
