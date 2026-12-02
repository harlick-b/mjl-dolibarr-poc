/* eslint-disable react-refresh/only-export-components */

import {
  act,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryHistory } from '@tanstack/react-router'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { App, makeRouter } from '@/App/router'
import { cursorFrom } from '@/helpers/pagination'
import { ExecutionView } from './ExecutionView'
import { TaskEditor } from './ExecutionOperations'

export function makeExecutionRouter(history) {
  return makeRouter(history, {
    execution: (screen) => <ExecutionView screen={screen} />,
  })
}

export async function openFinancialDrawer(
  user,
  action = 'Nouvelle demande',
  expectedAuthorized = null,
  virementAvailable = null,
  requestType = null,
  disbursementAvailable = true,
) {
  const requests = await screen.findByRole('region', {
    name: 'Demandes financières',
  })
  await user.click(
    await within(requests).findByRole('button', { name: action }),
  )
  const dialog = await screen.findByRole('dialog')
  if (action === 'Nouvelle demande') {
    expect(dialog).toHaveAccessibleName('Nouvelle demande')
    if (virementAvailable === true) {
      expect(
        within(dialog).getByText('Autorisation de décaissement'),
      ).toBeVisible()
      expect(within(dialog).getByText('Autorisation de virement')).toBeVisible()
      const disbursementAction = within(dialog).getByRole('button', {
        name: 'Créer — Autorisation de décaissement',
      })
      if (disbursementAvailable) expect(disbursementAction).toBeEnabled()
      else expect(disbursementAction).toBeDisabled()
      expect(
        within(dialog).getByRole('button', {
          name: 'Créer — Autorisation de virement',
        }),
      ).toBeEnabled()
    }
    if (virementAvailable === false) {
      expect(
        within(dialog).getByText('Autorisation de décaissement'),
      ).toBeVisible()
      expect(
        within(dialog).queryByText('Autorisation de virement'),
      ).not.toBeInTheDocument()
    }
    if (expectedAuthorized && expectedAuthorized !== 'Non renseigné')
      expect(
        within(dialog).getByText(
          `Total actuellement autorisé : ${expectedAuthorized}`,
        ),
      ).toBeVisible()
  }
  const create = requestType
    ? within(dialog).queryByRole('button', {
        name: `Créer — ${requestType}`,
      })
    : within(dialog).queryByRole('button', {
        name: 'Créer — Autorisation de virement',
      }) ||
      within(dialog)
        .queryAllByRole('button', { name: /^Créer/ })
        .find((button) => !button.disabled)
  if (create) {
    await user.click(create)
    await waitFor(() =>
      expect(dialog).not.toHaveAccessibleName('Nouvelle demande'),
    )
  }
  return screen.findByRole('dialog')
}

export async function openAdministrativeDrawer(user, action, label) {
  await user.click(await screen.findByRole('button', { name: action }))
  return screen.findByRole('dialog', { name: label })
}

beforeEach(() => {
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '')
  }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open')
  }
})

afterEach(() => {
  vi.unstubAllGlobals()
  delete HTMLDialogElement.prototype.showModal
  delete HTMLDialogElement.prototype.close
})

export function detail({ started = false, completed = false } = {}) {
  return {
    id: 'activity-1',
    pta_id: 'pta-1',
    project_id: 'project-1',
    project_name: 'Justice des mineurs',
    partner_name: 'UNICEF',
    pta_name: 'PTA 2026',
    approved_revision_number: 1,
    agents: ['Agent de test'],
    reference: 'ACT-000001',
    name: 'Former les équipes',
    description: 'Renforcer les pratiques des équipes de terrain.',
    planned_start: '2026-10-28',
    planned_end: '2026-12-31',
    approved_allocation: '100000',
    approved_revision_id: '11111111-1111-4111-8111-111111111111',
    version: started ? (completed ? 7 : 6) : 5,
    state: 'approved',
    closure: null,
    closure_blockers: ['execution_incomplete'],
    execution_paused: false,
    pause_reason: null,
    completed_tasks: completed ? 1 : 0,
    task_count: 1,
    progress: completed ? '100.00' : started ? '0.00' : null,
    works_completed: completed,
    spending_total: completed ? '100000' : null,
    disbursement_remaining_amount: completed ? '100000' : null,
    disbursement_can_submit: completed,
    balance: completed ? '0' : null,
    required_reversement: null,
    reversement_status: null,
    realization_status: completed
      ? 'completed_pending_validation'
      : started
        ? 'in_progress'
        : 'not_started',
    virement_context: {
      disbursement_request_id: null,
      disbursement_state: null,
      amount: null,
      authorized_amount: null,
      transferred_amount: null,
      current_request_id: null,
      current_state: null,
      can_submit: false,
      unavailable_reason: 'disbursement_required',
    },
    allowed_actions: ['read'],
    tasks: [
      {
        id: '22222222-2222-4222-8222-222222222222',
        type_id: 'type-1',
        type_label: 'Formation',
        name: 'Préparer la session',
        description: '',
        approved_allocation: '100000',
        weight: '100.00',
        progress: completed ? '100.00' : started ? '0.00' : null,
        position: 1,
        execution_started_at: started ? '2026-10-28T09:00:00Z' : null,
        execution_completed: completed,
        actual_spent: completed ? '100000' : null,
        execution_observation: completed ? 'Session terminée.' : '',
        variance: completed ? '0' : null,
        allowed_actions: ['record'],
        subtasks: [],
      },
    ],
  }
}

export {
  act,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
  userEvent,
  createMemoryHistory,
  expect,
  test,
  vi,
  App,
  makeRouter,
  cursorFrom,
  ExecutionView,
  TaskEditor,
}
