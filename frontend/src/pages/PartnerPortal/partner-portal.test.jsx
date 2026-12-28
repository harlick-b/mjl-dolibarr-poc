import { render, screen } from '@testing-library/react'
import { createMemoryHistory } from '@tanstack/react-router'
import { afterEach, expect, test, vi } from 'vitest'
import { App, makeRouter } from '@/App/router'

afterEach(() => {
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

test.each(['/partner', '/partner/exports'])(
  'disabled Partner route %s exposes no portfolio',
  async (path) => {
    const requested = []
    vi.stubGlobal(
      'fetch',
      vi.fn((url) => {
        requested.push(String(url))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              state: 'verified',
              csrf: 'fixture',
              user: {
                id: 'agent',
                email: 'agent@example.test',
                role: 'AGENT_SAISIE',
              },
              expires_at: new Date(Date.now() + 3600000).toISOString(),
            }),
          ),
        )
      }),
    )
    const router = makeRouter(createMemoryHistory({ initialEntries: [path] }))
    render(<App router={router} />)
    expect(
      await screen.findByRole('heading', { name: 'Accès refusé' }),
    ).toBeVisible()
    expect(requested.some((url) => url.includes('/partner-portal/'))).toBe(
      false,
    )
    expect(screen.queryByRole('link', { name: 'Mes projets' })).toBeNull()
  },
)
