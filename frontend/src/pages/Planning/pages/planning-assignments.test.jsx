import {
  act,
  render,
  screen,
  waitFor,
  userEvent,
  createMemoryHistory,
  expect,
  test,
  vi,
  App,
  makeRouter,
} from './planning.test-support'

test.each(['AGENT_VERIFICATEUR', 'AGENT_SAISIE'])(
  'assignment edits use server actions for %s and retain their base version',
  async (role) => {
    const user = userEvent.setup()
    HTMLDialogElement.prototype.showModal = function () {
      this.open = true
    }
    HTMLDialogElement.prototype.close = function () {
      this.open = false
      this.dispatchEvent(new Event('close'))
    }
    let activity = {
      id: 'assignment-1',
      project_id: 'project-1',
      reference: 'ACT-1',
      name: 'Coordination',
      state: 'draft',
      version: 1,
      planned_start: '2027-01-01',
      planned_end: null,
      allocation: '100',
      tasks: [
        {
          id: 'task-1',
          name: 'Préparation saisie',
          allocation: '100',
          weight: null,
          planned_start: null,
          planned_end: null,
          subtasks: [],
        },
      ],
      agent_ids: [],
      agents: [],
      creator: {
        id: 'supervisor',
        email: 'supervisor@example.test',
        full_name: 'Sali Superviseure',
      },
      latest_decision_actor: null,
      allowed_actions: ['read', 'assign_agents'],
    }
    let assigned
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url, options = {}) => {
        const path = String(url)
        if (options.method === 'PUT') {
          assigned = JSON.parse(options.body)
          return new Response(JSON.stringify({ code: 'activity_stale' }), {
            status: 409,
          })
        }
        let body = {
          object: 'list',
          count: 0,
          data: [],
          next: null,
          previous: null,
        }
        if (path.includes('/auth/session'))
          body = {
            state: 'verified',
            csrf: 'csrf',
            user: {
              id: 'supervisor',
              email: 'user@example.test',
              role,
              permissions: [
                'partner.read',
                'project.read',
                'pta.read',
                'activity.read',
                'execution.read',
                'expense.read',
                'finance.read',
                'activity.assign',
              ],
            },
            expires_at: new Date(Date.now() + 60000).toISOString(),
          }
        else if (path.endsWith('/activities/assignment-1/')) body = activity
        else if (path.includes('/assignment-agents'))
          body = {
            ...body,
            count: path.includes('q=nobody') ? 0 : 1,
            data: path.includes('q=nobody')
              ? []
              : [{ id: 'agent-1', email: 'agent@example.test' }],
          }
        return new Response(JSON.stringify(body))
      }),
    )
    const router = makeRouter(
      createMemoryHistory({
        initialEntries: ['/planning/activities/assignment-1'],
      }),
    )
    render(<App router={router} />)
    await screen.findByRole('heading', { name: 'Coordination' })
    expect(screen.getByText(/Tâches et budget à compléter\./)).toBeVisible()
    expect(
      screen.queryByText(/Brief créé par Sali Superviseure\./),
    ).not.toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Tâches' })).toBeVisible()
    expect(screen.getByText('Préparation saisie')).toBeVisible()
    expect(screen.getAllByText('Montant prévu')).not.toHaveLength(0)
    expect(screen.getAllByText('100 F CFA')).not.toHaveLength(0)
    activity = { ...activity, planned_end: '2027-04-01' }
    await act(async () => {
      await router.options.context.queryClient.invalidateQueries({
        queryKey: ['planning', 'supervisor', 'activity', 'assignment-1'],
      })
    })
    expect(screen.getByText(/Tâches et budget à compléter\./)).toBeVisible()
    expect(
      fetch.mock.calls.some(([url]) => String(url).includes('/history')),
    ).toBe(false)
    expect(
      fetch.mock.calls.some(([url]) => String(url).includes('/documents/')),
    ).toBe(false)
    expect(
      fetch.mock.calls.some(([url]) => String(url).includes('/revisions/')),
    ).toBe(false)
    const editOwners = await screen.findByRole('button', {
      name: 'Affectations',
    })
    expect(editOwners).toHaveTextContent('Affectations')
    expect(editOwners.querySelector('svg')).toBeNull()
    await user.click(editOwners)
    await user.click(
      screen.getByRole('button', { name: 'Rechercher et ajouter un Agent' }),
    )
    await user.click(
      await screen.findByRole('option', { name: 'agent@example.test' }),
    )
    await user.type(
      screen.getByRole('searchbox', {
        name: 'Rechercher et ajouter un Agent',
      }),
      'nobody',
    )
    await screen.findByText('Aucun Agent ne correspond à votre recherche.')
    expect(screen.getByText('agent@example.test')).toBeVisible()
    await act(async () => {
      router.options.context.queryClient.setQueryData(
        ['planning', 'supervisor', 'activity', 'assignment-1'],
        { ...activity, version: 2 },
      )
    })
    await user.click(
      screen.getByRole('button', { name: 'Enregistrer les affectations' }),
    )
    await waitFor(() =>
      expect(assigned).toEqual({ expected_version: 1, agent_ids: ['agent-1'] }),
    )
    await user.click(screen.getByRole('button', { name: 'Annuler' }))
    expect(
      screen.queryByRole('dialog', { name: 'Responsables de l’activité' }),
    ).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Affectations' }))
    expect(
      screen.queryByRole('button', { name: 'Retirer agent@example.test' }),
    ).not.toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: 'Enregistrer les affectations' }),
    ).toBeDisabled()
  },
)
