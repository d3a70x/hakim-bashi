import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, it, vi } from 'vitest'
import { CalendarGrid } from './appointments'
import { date } from '../lib/format'

it('renders Saturday first and four complete 7-day rows with Persian day numbers', () => {
  const { container } = render(<CalendarGrid start="2026-12-19" status={() => 'open'} choose={() => {}}/>)
  const calendar = screen.getByRole('group', { name: 'تقویم شمسی' })
  expect(within(calendar).getAllByRole('button')).toHaveLength(28)
  expect(container.querySelector('.weekday')?.textContent).toContain('شنبه')
  expect(within(calendar).getAllByRole('button')[0]).toHaveTextContent('۲۸')
})
it('prevents selecting unavailable days and reports the selection', async () => {
  const choose = vi.fn()
  const user = userEvent.setup()
  const status = (day: string) => day === '2026-12-20' ? 'open' : 'unavailable'
  const { rerender } = render(<CalendarGrid start="2026-12-19" status={status} choose={choose}/>)
  const locked = screen.getByRole('button', { name: date('2026-12-19') })
  expect(locked).toBeDisabled()
  await user.click(locked)
  expect(choose).not.toHaveBeenCalled()
  await user.click(screen.getByRole('button', { name: date('2026-12-20') }))
  expect(choose).toHaveBeenCalledWith('2026-12-20')
  rerender(<CalendarGrid start="2026-12-19" status={status} choose={choose} selected="2026-12-20"/>)
  expect(screen.getByRole('button', { name: date('2026-12-20') })).toHaveAttribute('aria-pressed', 'true')
})
