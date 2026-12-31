import { expect, test } from '@playwright/test'
import {
  executionFixture,
  planningFixture,
  emptyExecutionList,
} from '../support/execution-fixture'

// API interception must not be bypassed by a service worker. PWA tests live separately.
test.use({ serviceWorkers: 'block', screenshot: 'only-on-failure' })

for (const width of [1280, 390]) {
  for (const [role, action, label] of [
    ['AGENT_SAISIE', 'submit', 'Demander le financement complémentaire'],
    ['AGENT_VERIFICATEUR', 'prevalidate', 'Prévalider le complément'],
    ['VALIDATEUR_DEFINITIF', 'approve', 'Approuver le complément'],
  ]) {
    test(`funding ${action} at ${width}px reconciles the Activity`, async ({
      page,
    }) => {
      await page.setViewportSize({ width, height: 900 })
      const empty = emptyExecutionList
      let detail = {
        ...executionFixture(),
        name: 'Activité à financer',
        approved_allocation: '120000',
        closure_blockers: ['execution_incomplete', 'funding_required'],
        execution_paused: true,
        pause_reason: 'funding_required',
        mutation_unavailable_reason: 'funding_required',
      }
      detail.tasks[0].approved_allocation = '120000'
      detail.tasks[0].allowed_actions = []
      const basis = {
        base_revision_id: 'old',
        approved_revision_id: detail.approved_revision_id,
        old_allocation: '100000',
        new_allocation: '120000',
        amount: '20000',
      }
      const request = {
        id: 'request-1',
        activity_id: detail.id,
        amount: '20000',
        snapshot: basis,
        submitted_at: '2026-11-04T09:00:00Z',
        state: action === 'approve' ? 'prevalidated' : 'submitted',
        decisions: [],
        cancellation: null,
        allowed_actions: ['read', action],
      }
      let funding = {
        ...empty,
        count: action === 'submit' ? 0 : 1,
        data: action === 'submit' ? [] : [request],
        pending: [basis],
        allowed_actions: action === 'submit' ? ['submit'] : [],
        activity_version: 5,
        approved_revision_id: detail.approved_revision_id,
      }
      const writes = []
      const mutationPath =
        action === 'submit'
          ? '/api/v1/activities/activity-1/funding-requests/'
          : '/api/v1/activities/activity-1/funding-requests/request-1/decisions/'
      const unexpected = []
      await page.route('**/api/v1/**', async (route) => {
        const http = route.request()
        const path = new URL(http.url()).pathname
        if (path.endsWith('/auth/session'))
          return route.fulfill({
            json: {
              state: 'verified',
              csrf: 'csrf',
              user: { id: 'actor', email: 'actor@example.test', role },
              expires_at: new Date(Date.now() + 60000).toISOString(),
            },
          })
        if (http.method() === 'POST' && path === mutationPath) {
          writes.push({ path, body: http.postDataJSON() })
          detail = {
            ...detail,
            version: 6,
            execution_paused: action !== 'approve',
            pause_reason: action === 'approve' ? null : 'funding_required',
            mutation_unavailable_reason:
              action === 'approve' ? null : 'funding_required',
            closure_blockers:
              action === 'approve'
                ? ['execution_incomplete']
                : detail.closure_blockers,
          }
          funding = {
            ...funding,
            activity_version: 6,
            pending: action === 'approve' ? [] : [basis],
            allowed_actions: [],
            data: [
              {
                ...request,
                state:
                  action === 'submit'
                    ? 'submitted'
                    : action === 'approve'
                      ? 'approved'
                      : 'prevalidated',
                allowed_actions: ['read'],
              },
            ],
            count: 1,
          }
          return route.fulfill({
            status: 201,
            json: { ...funding.data[0], activity_version: 6 },
          })
        }
        if (http.method() === 'GET') {
          if (path === '/api/v1/activities/activity-1/funding-requests/')
            return route.fulfill({ json: funding })
          if (
            path === '/api/v1/activities/activity-1/funding-requests/request-1/'
          )
            return route.fulfill({ json: funding.data[0] })
          if (path === '/api/v1/activities/activity-1/')
            return route.fulfill({ json: planningFixture(detail) })
          if (path === '/api/v1/activities/activity-1/execution/')
            return route.fulfill({ json: detail })
          if (
            [
              '/api/v1/notifications/',
              ...[
                'execution/history',
                'disbursement-requests',
                'virement-requests',
                'reversement-requests',
                'zero-spending-declarations',
              ].map((name) => `/api/v1/activities/activity-1/${name}/`),
            ].includes(path)
          )
            return route.fulfill({ json: empty })
        }
        unexpected.push(`${http.method()} ${path}`)
        return route.fulfill({ status: 404, json: {} })
      })
      await page.goto('/execution/activities/activity-1')
      await page.getByRole('link', { name: 'Finance', exact: true }).click()
      const section = page.getByRole('region', { name: 'Demandes financières' })
      if (action === 'submit') {
        await section.getByRole('button', { name: 'Nouvelle demande' }).click()
        await page
          .getByRole('dialog', { name: 'Nouvelle demande' })
          .getByRole('button', { name: 'Créer - Financement complémentaire' })
          .click()
      } else {
        await section.getByRole('button', { name: 'Examiner' }).click()
      }
      const dialog = page.getByRole('dialog', {
        name: 'Financement complémentaire',
      })
      await expect(dialog).toContainText('20 000 F CFA')
      await expect(dialog).toContainText('100 000 F CFA')
      await expect(dialog).toContainText('120 000 F CFA')
      const pauseGuidance = dialog.getByText(
        'Corrigez une erreur de saisie ou faites valider une modification du budget avant de poursuivre.',
        { exact: true },
      )
      await expect(pauseGuidance).toBeVisible()
      await dialog.getByRole('button', { name: label }).click()
      await expect(dialog).toHaveCount(0)
      const stateLabel =
        action === 'submit'
          ? 'À prévalider'
          : action === 'prevalidate'
            ? 'À valider'
            : 'Approuvée'
      const row = section
        .getByRole('row')
        .filter({ hasText: 'Financement complémentaire' })
      await expect(row).toContainText(stateLabel)
      await expect(row).toContainText('20 000 F CFA')
      await row.getByRole('button', { name: 'Consulter' }).click()
      await expect(dialog).toContainText('20 000 F CFA')
      await expect(dialog.getByRole('button', { name: label })).toHaveCount(0)
      if (action === 'approve') await expect(pauseGuidance).toHaveCount(0)
      else await expect(pauseGuidance).toBeVisible()
      await dialog.getByRole('button', { name: 'Fermer' }).click()
      expect(writes).toEqual([
        {
          path: mutationPath,
          body:
            action === 'submit'
              ? {
                  expected_version: 5,
                  expected_approved_revision_id: detail.approved_revision_id,
                }
              : { expected_version: 5, decision: action },
        },
      ])
      expect(unexpected).toEqual([])
      const pageWidth = await page.evaluate(
        () => document.documentElement.scrollWidth,
      )
      expect(
        pageWidth,
        'The funding page must fit the viewport',
      ).toBeLessThanOrEqual(width)
    })
  }
}
