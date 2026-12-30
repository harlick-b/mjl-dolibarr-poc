import { test, expect } from 'vitest'
import { authorization, workspacePath, pageForPath } from '@/helpers/userRoles'
const session = (role) => ({ state: 'verified', user: { id: 'fixture', role } })
test('Admin starts on Users and does not see Dashboard', () => {
  const policy = authorization(session('ADMIN_PLATEFORME'))
  expect(workspacePath('ADMIN_PLATEFORME')).toBe('/access/users')
  expect(policy.navigation.map((page) => page.path)).toEqual([
    '/access/users',
    '/history',
  ])
})

test.each(['AGENT_SAISIE', 'AGENT_VERIFICATEUR', 'VALIDATEUR_DEFINITIF'])(
  '%s has Dashboard as its default and navigation obeys its page access',
  (role) => {
    const policy = authorization(session(role))
    expect(workspacePath(role)).toBe('/dashboard')
    expect(policy.navigation[0].path).toBe('/dashboard')
    for (const page of policy.navigation)
      expect(policy.canVisit(page.path)).toBe(true)
  },
)
test('Admin and Partner cannot open internal planning via a direct URL', () => {
  for (const role of ['ADMIN_PLATEFORME', 'PARTENAIRE'])
    expect(
      authorization(session(role)).canVisit('/planning/activities/fixture'),
    ).toBe(false)
  expect(
    authorization(session('AGENT_SAISIE')).canVisit(
      '/planning/activities/fixture',
    ),
  ).toBe(true)
  expect(authorization(session('AGENT_SAISIE')).canVisit('/history')).toBe(
    false,
  )
  expect(pageForPath('/execution/activities/fixture').id).toBe('execution')
  expect(pageForPath('/planning/activities/fixture').id).toBe('planning')
})
test('unverified or unknown roles never receive navigation or page access', () => {
  for (const input of [null, { state: 'pending' }, session('unknown')]) {
    expect(authorization(input).navigation).toEqual([])
    expect(authorization(input).canVisit('/dashboard')).toBe(false)
  }
})

test('only internal business roles can open the Notifications inbox', () => {
  for (const role of [
    'AGENT_SAISIE',
    'AGENT_VERIFICATEUR',
    'VALIDATEUR_DEFINITIF',
  ])
    expect(authorization(session(role)).can('notifications')).toBe(true)
  for (const role of ['ADMIN_PLATEFORME', 'PARTENAIRE'])
    expect(authorization(session(role)).can('notifications')).toBe(false)
})

test('native catalogue management and prepared Partner consultation remain separate', () => {
  for (const role of ['AGENT_SAISIE', 'AGENT_VERIFICATEUR']) {
    const access = authorization(session(role))
    expect(access.navigation.map((page) => page.id)).toEqual([
      'dashboard',
      'planning',
      'execution',
    ])
    expect(access.canVisit('/projects')).toBe(false)
    expect(access.canVisit('/partners')).toBe(false)
    expect(access.canVisit('/projects/fixture/ptas/2026')).toBe(true)
  }
  expect(
    authorization(session('PARTENAIRE')).navigation.map((page) => page.id),
  ).toEqual(['partner', 'exports'])
  expect(
    authorization(session('AGENT_SAISIE')).canVisit('/partner/exports'),
  ).toBe(false)
})

test('an admitted user without a role has no application pages and reaches the waiting screen', () => {
  const policy = authorization({
    state: 'verified',
    user: { id: 'waiting', role: null, application_access: true },
  })
  expect(policy.user.id).toBe('waiting')
  expect(policy.navigation).toEqual([])
  expect(policy.can('business')).toBe(false)
  expect(policy.workspace).toBe('/profile')
})
