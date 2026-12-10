import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { afterEach, expect, it, vi } from 'vitest'
import { RestClientContext } from '@/context/RestClientContext'
import { ActivityFicheDownload } from './ActivityFicheDownload'

const delivery = vi.hoisted(() => vi.fn())
vi.mock('@/helpers/download', () => ({ deliverBlobDownload: delivery }))
afterEach(() => vi.clearAllMocks())

function setup() {
  let resolve
  let reject
  const download = vi.fn(
    () =>
      new Promise((done, fail) => {
        resolve = done
        reject = fail
      }),
  )
  const onDenied = vi.fn()
  const client = new QueryClient({
    defaultOptions: { mutations: { retry: false } },
  })
  const view = render(
    <QueryClientProvider client={client}>
      <RestClientContext.Provider value={{ api: { download } }}>
        <ActivityFicheDownload activityId="activity-1" onDenied={onDenied} />
      </RestClientContext.Provider>
    </QueryClientProvider>,
  )
  return {
    ...view,
    download,
    onDenied,
    fail: () => reject({ status: 403 }),
    settled: () => client.isMutating() === 0,
    complete: () => resolve({ blob: new Blob(['fiche']), filename: 'fiche' }),
  }
}

it.each([
  ['PDF', 'pdf'],
  ['Excel', 'xlsx'],
])('downloads %s after closing the selector', async (label, extension) => {
  const user = userEvent.setup()
  const view = setup()
  await user.click(
    screen.getByRole('button', {
      name: 'Choisir le format de la fiche récapitulative',
    }),
  )
  await user.click(screen.getByRole('button', { name: label, exact: true }))
  await waitFor(() => expect(view.download).toHaveBeenCalledOnce())
  expect(view.download.mock.calls[0][0]).toContain(`fiche.${extension}`)
  expect(
    screen.queryByRole('button', { name: label, exact: true }),
  ).not.toBeInTheDocument()
  view.complete()
  await waitFor(() => expect(delivery).toHaveBeenCalledOnce())
})

it.each(['PDF', 'Excel'])(
  'cancels pending %s when leaving the activity',
  async (label) => {
    const user = userEvent.setup()
    const view = setup()
    await user.click(
      screen.getByRole('button', {
        name: 'Choisir le format de la fiche récapitulative',
      }),
    )
    await user.click(screen.getByRole('button', { name: label, exact: true }))
    await waitFor(() => expect(view.download).toHaveBeenCalledOnce())
    const signal = view.download.mock.calls[0][1].signal
    view.unmount()
    view.complete()
    await waitFor(() => expect(signal.aborted).toBe(true))
    await waitFor(() => expect(view.settled()).toBe(true))
    expect(delivery).not.toHaveBeenCalled()
  },
)

it('ignores a late denial after leaving the activity', async () => {
  const user = userEvent.setup()
  const view = setup()
  await user.click(
    screen.getByRole('button', {
      name: 'Choisir le format de la fiche récapitulative',
    }),
  )
  await user.click(screen.getByRole('button', { name: 'Excel', exact: true }))
  await waitFor(() => expect(view.download).toHaveBeenCalledOnce())
  view.unmount()
  view.fail()
  await waitFor(() => expect(view.settled()).toBe(true))
  expect(view.onDenied).not.toHaveBeenCalled()
})
