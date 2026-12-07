import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { ActivityExplorerFilters } from './ActivityExplorerFilters'

test('applies activity date filters only after a valid explicit apply', async () => {
  const onChange = vi.fn()
  render(
    <ActivityExplorerFilters
      value={{}}
      onChange={onChange}
      stateOptions={[]}
      quickStates={[]}
      dates
    />,
  )

  fireEvent.click(screen.getByRole('button', { name: 'Filtres' }))
  fireEvent.click(screen.getByRole('button', { name: /Du :/ }))
  fireEvent.change(screen.getByLabelText('Du'), {
    target: { value: '2026-12-10' },
  })
  fireEvent.click(screen.getByRole('button', { name: /Au :/ }))
  fireEvent.change(screen.getByLabelText('Au'), {
    target: { value: '2026-12-01' },
  })

  expect(onChange).not.toHaveBeenCalled()
  fireEvent.click(screen.getByRole('button', { name: 'Appliquer' }))
  expect(screen.getByRole('alert')).toHaveTextContent(
    'La date de fin doit être égale ou postérieure à la date de début.',
  )
  expect(onChange).not.toHaveBeenCalled()

  fireEvent.click(screen.getByRole('button', { name: /Au :/ }))
  fireEvent.change(screen.getByLabelText('Au'), {
    target: { value: '2026-12-20' },
  })
  expect(screen.getByRole('alert')).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Appliquer' }))

  expect(onChange).toHaveBeenCalledWith({
    from: '2026-12-10',
    to: '2026-12-20',
  })
})
