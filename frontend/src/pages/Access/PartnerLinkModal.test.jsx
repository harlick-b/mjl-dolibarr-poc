import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react'
import { afterAll, beforeAll, expect, test, vi } from 'vitest'
import userEvent from '@testing-library/user-event'
import { PartnerLinkModal } from './PartnerLinkModal'

beforeAll(() => {
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '')
  }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open')
  }
})
afterAll(() => {
  delete HTMLDialogElement.prototype.showModal
  delete HTMLDialogElement.prototype.close
})

const account = {
  id: 'ptf',
  full_name: 'Esther Test',
  email: 'esther@example.test',
  version: 3,
}
const partners = [
  { id: 'unicef', name: 'UNICEF' },
  { id: 'swiss', name: 'Coopération Suisse' },
]
const warning =
  'Une fois confirmée, cette association ne pourra plus être modifiée.'

function mount(props = {}) {
  const onConfirm = vi.fn().mockResolvedValue(undefined)
  const onClose = vi.fn()
  render(
    <PartnerLinkModal
      account={account}
      partners={partners}
      search=""
      onSearch={vi.fn()}
      onConfirm={onConfirm}
      onClose={onClose}
      {...props}
    />,
  )
  return { onConfirm, onClose }
}

test('selection requires a separate confirmation and cancel preserves the chosen partner', async () => {
  const { onConfirm, onClose } = mount()
  expect(screen.queryByText(warning)).not.toBeInTheDocument()
  expect(
    screen.getByRole('button', { name: 'Associer le partenaire' }),
  ).toBeDisabled()
  fireEvent.click(screen.getByRole('button', { name: 'Partenaire' }))
  fireEvent.click(screen.getByRole('button', { name: 'Coopération Suisse' }))
  fireEvent.click(
    screen.getByRole('button', { name: 'Associer le partenaire' }),
  )
  const confirmation = screen.getByRole('dialog', {
    name: 'Confirmer l’association',
  })
  expect(within(confirmation).getByText(warning)).toBeVisible()
  expect(onConfirm).not.toHaveBeenCalled()
  fireEvent.click(within(confirmation).getByRole('button', { name: 'Annuler' }))
  expect(screen.getByRole('button', { name: 'Partenaire' })).toHaveTextContent(
    'Coopération Suisse',
  )
  fireEvent.click(
    screen.getByRole('button', { name: 'Associer le partenaire' }),
  )
  fireEvent.click(
    screen.getByRole('button', { name: 'Confirmer l’association' }),
  )
  await waitFor(() => expect(onClose).toHaveBeenCalledOnce())
  expect(onConfirm).toHaveBeenCalledExactlyOnceWith({
    user_id: 'ptf',
    partner_id: 'swiss',
    version: 3,
  })
})

test('pending confirmation prevents duplicate saves and a failed save retains the selection', async () => {
  let reject
  const onConfirm = vi.fn(
    () =>
      new Promise((_, fail) => {
        reject = fail
      }),
  )
  const { onClose } = mount({ onConfirm })
  fireEvent.click(screen.getByRole('button', { name: 'Partenaire' }))
  fireEvent.click(screen.getByRole('button', { name: 'UNICEF' }))
  fireEvent.click(
    screen.getByRole('button', { name: 'Associer le partenaire' }),
  )
  const dialog = screen.getByRole('dialog', { name: 'Confirmer l’association' })
  const save = within(dialog).getByRole('button', {
    name: 'Confirmer l’association',
  })
  fireEvent.click(save)
  fireEvent.click(save)
  expect(onConfirm).toHaveBeenCalledOnce()
  expect(save).toBeDisabled()
  expect(within(dialog).getByRole('button', { name: 'Annuler' })).toBeDisabled()
  reject(new Error('private backend details'))
  expect(await within(dialog).findByRole('alert')).toHaveTextContent(
    'L’association n’a pas pu être confirmée.',
  )
  expect(screen.queryByText('private backend details')).not.toBeInTheDocument()
  expect(onClose).not.toHaveBeenCalled()
  fireEvent.click(within(dialog).getByRole('button', { name: 'Annuler' }))
  expect(screen.getByRole('button', { name: 'Partenaire' })).toHaveTextContent(
    'UNICEF',
  )
})

test('partner options distinguish loading, failed reads and empty search results', () => {
  const onSearch = vi.fn()
  const onRetry = vi.fn()
  const props = {
    account,
    partners: [],
    search: '',
    onSearch,
    onRetry,
    onConfirm: vi.fn(),
    onClose: vi.fn(),
  }
  const { rerender } = render(<PartnerLinkModal {...props} loading />)
  fireEvent.click(screen.getByRole('button', { name: 'Partenaire' }))
  expect(screen.getByRole('status')).toHaveTextContent(
    'Chargement des partenaires',
  )
  rerender(<PartnerLinkModal {...props} loadError />)
  expect(screen.getByRole('alert')).toHaveTextContent(
    'Les partenaires n’ont pas pu être chargés.',
  )
  fireEvent.click(screen.getByRole('button', { name: 'Réessayer' }))
  expect(onRetry).toHaveBeenCalledOnce()
  rerender(<PartnerLinkModal {...props} />)
  expect(screen.getByText('Aucun partenaire disponible.')).toBeVisible()
  fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'xyz' } })
  expect(onSearch).toHaveBeenCalledWith('xyz')
  rerender(<PartnerLinkModal {...props} search="xyz" />)
  expect(
    screen.getByText('Aucun partenaire ne correspond à votre recherche.'),
  ).toBeVisible()
  expect(
    screen.getByRole('button', { name: 'Associer le partenaire' }),
  ).toBeDisabled()
})

test('Enter in partner search keeps the previous selection without opening confirmation', async () => {
  const user = userEvent.setup()
  const { onConfirm } = mount()
  await user.click(screen.getByRole('button', { name: 'Partenaire' }))
  await user.click(screen.getByRole('button', { name: 'UNICEF' }))
  await user.click(screen.getByRole('button', { name: 'Partenaire' }))
  await user.click(screen.getByRole('searchbox'))
  await user.keyboard('{Enter}')
  expect(
    screen.queryByRole('dialog', { name: 'Confirmer l’association' }),
  ).not.toBeInTheDocument()
  expect(screen.getByRole('searchbox')).toBeVisible()
  expect(onConfirm).not.toHaveBeenCalled()
  await user.click(screen.getByRole('button', { name: 'Coopération Suisse' }))
  await user.click(
    screen.getByRole('button', { name: 'Associer le partenaire' }),
  )
  expect(
    screen.getByRole('dialog', { name: 'Confirmer l’association' }),
  ).toHaveTextContent('Coopération Suisse')
})
