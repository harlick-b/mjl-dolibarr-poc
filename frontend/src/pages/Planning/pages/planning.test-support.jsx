/* eslint-disable react-refresh/only-export-components */

import { selectOption } from '@/test/select-option'

import {
  act,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react'

import userEvent from '@testing-library/user-event'

import { ApiUrls } from '@/data/ApiUrls'

import { createMemoryHistory } from '@tanstack/react-router'

import { afterEach, expect, test, vi } from 'vitest'

import { toast } from 'sonner'

import { App, makeRouter } from '@/App/router'

import { ActivityForm } from './PlanningView'

import { physicalExecutionLabel } from '../lib/physical-execution'

import {
  addThreeMonths,
  formatDate,
  formatExactPercentage,
  formatPercentage,
  localDateInput,
} from '@/helpers/format'

afterEach(() => {
  toast.dismiss()
  window.dispatchEvent(new Event('online'))
  vi.unstubAllGlobals()
})

export function annualPageFetch(exportReply, role = 'AGENT_SAISIE') {
  return vi.fn((url, options = {}) => {
    const path = String(url)
    if (path.endsWith('/ptas/pta-1/exports/')) return exportReply(options)
    if (path.includes('/auth/session'))
      return Promise.resolve(
        new Response(
          JSON.stringify({
            state: 'verified',
            csrf: 'csrf',
            user: {
              id: 'agent',
              email: 'user@example.test',
              role,
            },
            expires_at: new Date(Date.now() + 60000).toISOString(),
          }),
        ),
      )
    if (path.includes('/projects/project-1/ptas/2027'))
      return Promise.resolve(
        new Response(
          JSON.stringify({
            project: {
              id: 'project-1',
              name: 'Projet métriques',
              allowed_actions: ['read'],
            },
            year: 2027,
            pta: {
              id: 'pta-1',
              name: 'PTA Justice 2027',
              description: 'Programme annuel de protection',
            },
            allowed_actions: ['read', 'create_activity'],
            approved_plan: { activity_count: 5, allocation: '9200000' },
            summary: {
              activities: 9,
              approved: 5,
              review: 2,
              correction: 1,
              draft: 1,
              approved_allocation: '9200000',
            },
          }),
        ),
      )
    if (path.includes('/ptas/pta-1/activity-agents'))
      return Promise.resolve(
        new Response(
          JSON.stringify({
            object: 'list',
            count: 1,
            data: [
              {
                id: '00000000-0000-0000-0000-000000000001',
                label: 'Aïcha Agent',
              },
            ],
            next: null,
            previous: null,
          }),
        ),
      )
    return Promise.resolve(
      new Response(
        JSON.stringify({
          object: 'list',
          count: 0,
          data: [],
          next: null,
          previous: null,
        }),
      ),
    )
  })
}

export function renderAnnualPage(path = '/projects/project-1/ptas/2027') {
  render(
    <App
      router={makeRouter(
        createMemoryHistory({
          initialEntries: [path],
        }),
      )}
    />,
  )
}

export function renderActivityWorkflowPage(action) {
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
    this.dispatchEvent(new Event('close'))
  }
  const approved = {
    name: 'Atelier approuvé',
    description: 'Version approuvée',
    planned_start: '2027-01-10',
    planned_end: '2027-04-10',
    allocation: '100000',
    tasks: [
      {
        id: 'task-1',
        type_id: 'type-1',
        name: 'Préparer',
        allocation: '100000',
        weight: '100.00',
        planned_start: '2027-01-10',
        planned_end: '2027-04-10',
        subtasks: [],
      },
    ],
  }
  let activity = {
    id: 'workflow-activity',
    pta_id: 'pta-1',
    project_id: 'project-1',
    reference: 'ACT-WORKFLOW',
    ...approved,
    state: 'approved',
    version: 4,
    current_revision_id: 'revision-1',
    approved_revision_id: 'revision-1',
    approved_allocation: '100000',
    approved,
    candidate: null,
    amendment: null,
    withdrawal: null,
    transfer: null,
    placement_year: 2027,
    execution_paused: false,
    correction: null,
    agent_ids: ['agent'],
    allowed_actions: ['read', action],
  }
  const fetch = vi.fn(async (url, options = {}) => {
    const path = String(url)
    if (path.includes('/auth/session'))
      return new Response(
        JSON.stringify({
          state: 'verified',
          csrf: 'csrf',
          user: {
            id: 'agent',
            email: 'agent@example.test',
            role: 'AGENT_SAISIE',
          },
          expires_at: new Date(Date.now() + 60000).toISOString(),
        }),
      )
    if (
      path.endsWith('/activities/workflow-activity/amendments/') &&
      options.method === 'POST'
    ) {
      activity = {
        ...activity,
        state: 'amendment_draft',
        version: 5,
        amendment: { id: 'amendment-1', reason: 'Adapter.' },
        candidate: approved,
        execution_paused: false,
        allowed_actions: ['read', 'edit', 'submit', 'cancel_amendment'],
      }
      return new Response(JSON.stringify(activity), { status: 201 })
    }
    if (
      path.endsWith('/activities/workflow-activity/withdrawals/') &&
      options.method === 'POST'
    ) {
      activity = {
        ...activity,
        state: 'submitted',
        version: 5,
        current_revision_id: 'withdrawal-revision',
        withdrawal: { id: 'withdrawal-1', reason: 'Retirer.' },
        execution_paused: true,
        allowed_actions: ['read', 'cancel_withdrawal'],
      }
      return new Response(
        JSON.stringify({ id: 'withdrawal-revision', activity_version: 5 }),
        { status: 201 },
      )
    }
    if (
      path.endsWith('/activities/workflow-activity/transfers/') &&
      options.method === 'POST'
    ) {
      activity = {
        ...activity,
        state: 'submitted',
        version: 5,
        current_revision_id: 'transfer-revision',
        transfer: {
          id: 'transfer-1',
          reason: 'Reporter.',
          source_pta: { id: 'pta-1', year: 2027 },
          target_year: 2028,
        },
        execution_paused: true,
        allowed_actions: ['read', 'cancel_transfer'],
      }
      return new Response(
        JSON.stringify({ id: 'transfer-revision', activity_version: 5 }),
        { status: 201 },
      )
    }
    if (path.endsWith('/activities/workflow-activity/'))
      return new Response(JSON.stringify(activity))
    if (path.includes('/api/v1/projects/project-1/ptas/'))
      return new Response(
        JSON.stringify({
          object: 'list',
          count: 2,
          data: [
            { id: 'pta-1', year: 2027, name: 'PTA 2027' },
            { id: 'pta-2', year: 2028, name: 'PTA 2028' },
          ],
          next: null,
          previous: null,
        }),
      )
    return new Response(
      JSON.stringify({
        object: 'list',
        count: 0,
        data: [],
        next: null,
        previous: null,
      }),
    )
  })
  vi.stubGlobal('fetch', fetch)
  render(
    <App
      router={makeRouter(
        createMemoryHistory({
          initialEntries: ['/execution/activities/workflow-activity'],
        }),
      )}
    />,
  )
  return fetch
}

export function amendmentHistoryFetch({
  failed = false,
  historyFailed = false,
} = {}) {
  const activity = {
    id: 'activity-1',
    pta_id: 'pta-1',
    project_id: 'project-1',
    reference: 'ACT-000001',
    name: 'Activité courante',
    description: 'Description courante',
    planned_start: '2027-01-10',
    planned_end: '2027-04-10',
    allocation: '100000',
    state: 'approved',
    version: 8,
    current_revision_id: 'revision-2',
    approved_revision_id: 'revision-2',
    approved_allocation: '100000',
    approved: null,
    candidate: null,
    amendment: null,
    execution_paused: false,
    tasks: [],
    correction: null,
    agent_ids: [],
    allowed_actions: ['read', 'open_amendment'],
  }
  return vi.fn((url) => {
    const path = String(url)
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
    if (path.includes('/amendments/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa'))
      return Promise.resolve(
        failed
          ? new Response(JSON.stringify({ detail: 'unavailable' }), {
              status: 503,
            })
          : new Response(
              JSON.stringify({
                id: 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
                activity_id: 'activity-1',
                status: 'approved',
                reason: 'Ajustement approuvé',
                base_approved_revision_id: 'revision-1',
                opened_by_id: 'agent-1',
                opened_at: '2027-03-01T09:00:00Z',
                last_revision_id: 'revision-2',
                cancellation: null,
                candidate: {
                  name: 'Nouveau nom approuvé',
                  description: 'Version historique',
                  planned_start: '2027-01-10',
                  planned_end: '2027-04-10',
                  allocation: '100000',
                  tasks: [
                    {
                      id: 'operation-1',
                      type_id: 'type-1',
                      type_label: 'Formation figée',
                      name: 'Former',
                      allocation: '100000',
                      position: 1,
                    },
                  ],
                },
              }),
            ),
      )
    if (path.endsWith('/activities/activity-1/'))
      return Promise.resolve(new Response(JSON.stringify(activity)))
    if (historyFailed && path.includes('/activities/activity-1/history/'))
      return Promise.resolve(
        new Response(JSON.stringify({ code: 'service_unavailable' }), {
          status: 503,
        }),
      )
    return Promise.resolve(
      new Response(
        JSON.stringify({
          object: 'list',
          count: 0,
          data: [],
          next: null,
          previous: null,
        }),
      ),
    )
  })
}

export function renderProjectsForClosure({
  failCloseOnce = false,
  failEditOnce = false,
  permissions,
} = {}) {
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
  }
  let project = {
    id: 'project-1',
    name: 'Projet initial',
    reference: 'PRJ-001',
    partner_id: 'partner-1',
    partner_name: 'Partenaire',
    state: 'active',
    version: 1,
    allowed_actions: ['edit', 'close'],
  }
  const update = vi.fn()
  let closeAttempts = 0
  let editAttempts = 0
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
              permissions,
            },
            expires_at: new Date(Date.now() + 60_000).toISOString(),
          }),
        )
      if (path.endsWith('/partners/'))
        return new Response(
          JSON.stringify({
            object: 'list',
            data: [{ id: 'partner-1', name: 'Partenaire', active: true }],
            count: 1,
            next: null,
            previous: null,
          }),
        )
      if (path === '/api/v1/projects/project-1/') {
        expect(options.method).toBe('PUT')
        const body = JSON.parse(options.body)
        update(body)
        if (body.action === 'edit') {
          editAttempts += 1
          if (failEditOnce && editAttempts === 1)
            return new Response(
              JSON.stringify({ message: 'Modification indisponible.' }),
              { status: 503 },
            )
          project = {
            ...project,
            name: body.name,
            version: project.version + 1,
          }
        } else {
          closeAttempts += 1
          if (failCloseOnce && closeAttempts === 1)
            return new Response(
              JSON.stringify({ message: 'Clôture indisponible.' }),
              { status: 503 },
            )
          project = {
            ...project,
            state: 'closed',
            version: project.version + 1,
            allowed_actions: [],
          }
        }
        return new Response(JSON.stringify(project))
      }
      if (path.endsWith('/projects/'))
        return new Response(
          JSON.stringify({
            object: 'list',
            data: [project],
            count: 1,
            next: null,
            previous: null,
          }),
        )
      return new Response('{}', { status: 404 })
    }),
  )
  const router = makeRouter(
    createMemoryHistory({ initialEntries: ['/projects'] }),
  )
  render(<App router={router} />)
  const replaceProjects = (data) => {
    project = data[0] || project
    const [entry] = router.options.context.queryClient.getQueriesData({
      queryKey: ['/api/v1/projects', 'validator'],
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
  return { router, update, replaceProjects, project: () => project }
}

export {
  selectOption,
  act,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
  userEvent,
  ApiUrls,
  createMemoryHistory,
  expect,
  test,
  vi,
  toast,
  App,
  makeRouter,
  ActivityForm,
  physicalExecutionLabel,
  addThreeMonths,
  formatDate,
  formatExactPercentage,
  formatPercentage,
  localDateInput,
}
