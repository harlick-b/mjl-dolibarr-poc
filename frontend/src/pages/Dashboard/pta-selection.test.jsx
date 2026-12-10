import { render, screen, waitFor } from '@testing-library/react'
import { createMemoryHistory } from '@tanstack/react-router'
import { expect, test, vi } from 'vitest'
import { App, makeRouter } from '@/App/router'
import userEvent from '@testing-library/user-event'

const list = (data = [], next = null) => ({
  object: 'list',
  data,
  count: data.length,
  next,
  previous: null,
})
const project = {
  id: 'one',
  name: 'Projet Un',
  state: 'active',
  allowed_actions: ['read'],
}
const pta = {
  id: 'annual',
  project_id: 'one',
  year: 2026,
  name: 'PTA annuel',
  allowed_actions: ['read'],
}
const summary = {
  activities: 0,
  approved: 0,
  review: 0,
  correction: 0,
  draft: 0,
  approved_allocation: '0',
}
const storageKey = (section) => `mjl.pta-selection:agent:${section}`
function start({
  path = '/execution',
  saved = { project: 'gone', pta: 'old' },
  section = 'execution',
  contextStatus = 200,
  missingPTA = false,
  projectsError = false,
  deniedStatus = 403,
} = {}) {
  if (saved) localStorage.setItem(storageKey(section), JSON.stringify(saved))
  const fetcher = vi.fn(async (url) => {
    const request = new URL(url, window.location.origin)
    const route = request.pathname
    let body = list()
    if (route.endsWith('/auth/session'))
      body = {
        state: 'verified',
        csrf: 'fixture',
        user: {
          id: 'agent',
          role: 'AGENT_SAISIE',
          email: 'agent@example.test',
        },
        expires_at: new Date(Date.now() + 3600000).toISOString(),
      }
    else if (route === '/api/v1/projects/') {
      if (projectsError && request.searchParams.has('cursor'))
        return new Response(JSON.stringify({ message: 'Temporary failure' }), {
          status: 500,
        })
      body = list(
        [project, { id: 'denied', name: 'Projet refusé' }],
        projectsError ? '/api/v1/projects/?cursor=next' : null,
      )
    } else if (route === '/api/v1/projects/denied/ptas/') {
      return new Response(JSON.stringify({ message: 'Unavailable' }), {
        status: deniedStatus,
      })
    } else if (route === '/api/v1/projects/one/ptas/') body = list([pta])
    else if (route === '/api/v1/ptas/')
      body = list([{ ...pta, project_name: project.name, summary }])
    else if (route === '/api/v1/projects/one/ptas/2026/') {
      if (contextStatus !== 200)
        return new Response(JSON.stringify({ message: 'Unavailable' }), {
          status: contextStatus,
        })
      body = {
        project,
        pta: missingPTA ? null : pta,
        year: 2026,
        summary,
        allowed_actions: ['read'],
      }
    }
    return new Response(JSON.stringify(body))
  })
  vi.stubGlobal('fetch', fetcher)
  const router = makeRouter(createMemoryHistory({ initialEntries: [path] }))
  render(<App router={router} />)
  return { router, fetcher }
}

test('an unavailable remembered Project recovers with usable selectors and an explanation', async () => {
  const { router } = start()
  await waitFor(() => expect(router.state.location.search.project).toBe('one'))
  expect(await screen.findByRole('combobox', { name: 'Projet' })).toBeEnabled()
  expect(screen.getByText(/sélection mémorisée.*indisponible/i)).toBeVisible()
})

test('a temporary lookup failure retains the remembered Project for retry', async () => {
  const { router } = start({ projectsError: true })
  expect(await screen.findByRole('alert')).toHaveTextContent('indisponibles')
  expect(JSON.parse(localStorage.getItem(storageKey('execution')))).toEqual({
    project: 'gone',
    pta: 'old',
  })
  expect(router.state.location.search.project).toBeUndefined()
})

test.each([403, 404])(
  'a remembered denied PTA list (%s) can recover by choosing another project',
  async (deniedStatus) => {
    const { router } = start({
      saved: { project: 'denied', pta: 'old' },
      deniedStatus,
    })
    expect(await screen.findByRole('alert')).toHaveTextContent('indisponibles')
    await waitFor(() =>
      expect(localStorage.getItem(storageKey('execution'))).toBeNull(),
    )
    const user = userEvent.setup()
    await user.click(screen.getByRole('combobox', { name: 'Projet' }))
    await user.click(await screen.findByRole('option', { name: /Projet Un/ }))
    await waitFor(() => expect(router.state.location.search.pta).toBe('annual'))
  },
)

test('a denied destination can be cancelled while keeping the current project', async () => {
  const { router } = start({ saved: { project: 'one', pta: 'annual' } })
  await waitFor(() => expect(router.state.location.search.pta).toBe('annual'))
  const user = userEvent.setup()
  await user.click(screen.getByRole('combobox', { name: 'Projet' }))
  await user.click(await screen.findByRole('option', { name: /Projet refusé/ }))
  await user.click(
    await screen.findByRole('button', { name: 'Conserver le projet actuel' }),
  )
  expect(screen.getByRole('combobox', { name: 'Projet' })).toBeEnabled()
  expect(router.state.location.search.project).toBe('one')
})

test('Planning restores its saved year and Tous les PTA stays on the list', async () => {
  const { router } = start({
    path: '/planning',
    section: 'planning',
    saved: { project: 'one', pta: '2026' },
  })
  await waitFor(() =>
    expect(router.state.location.pathname).toBe('/projects/one/ptas/2026'),
  )
  await waitFor(() =>
    expect(router.state.location.search.restored).toBeUndefined(),
  )
  const user = userEvent.setup()
  await user.click(await screen.findByRole('link', { name: 'Tous les PTA' }))
  await waitFor(() => expect(router.state.location.pathname).toBe('/planning'))
  expect(router.state.location.search.all).toBe('1')
  expect(JSON.parse(localStorage.getItem(storageKey('planning')))).toEqual({
    project: 'one',
    pta: '2026',
  })
})

test.each([true, false])(
  'missing Planning context only clears a restored preference (restore=%s)',
  async (restore) => {
    const saved = { project: 'one', pta: '2026' }
    const { router } = start({
      path: restore ? '/planning' : '/projects/one/ptas/2026',
      section: 'planning',
      saved,
      missingPTA: true,
    })
    if (restore) {
      await waitFor(() => expect(router.state.location.search.all).toBe('1'))
      expect(localStorage.getItem(storageKey('planning'))).toBeNull()
    } else {
      expect(
        await screen.findByRole('combobox', { name: 'Projet' }),
      ).toBeEnabled()
      expect(router.state.location.pathname).toBe('/projects/one/ptas/2026')
      expect(JSON.parse(localStorage.getItem(storageKey('planning')))).toEqual(
        saved,
      )
    }
  },
)
