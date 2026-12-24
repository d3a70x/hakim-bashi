import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, it, vi } from 'vitest'
import { closureHours, ClosureCalendar, ClosureDetails, closuresOnDay, isWholeDayClosure } from './closure-calendar'
import { date } from '../lib/format'

const items = [
  { id: 1, doctor_id: null, starts_at: '2026-12-21T14:00:00+03:30', ends_at: '2026-12-21T17:00:00+03:30', reason: 'جلسه' },
  { id: 2, doctor_id: null, starts_at: '2026-12-21T19:00:00+03:30', ends_at: '2026-12-21T20:00:00+03:30', reason: 'استراحت' },
  { id: 3, doctor_id: null, starts_at: '2026-12-22T00:00:00+03:30', ends_at: '2026-12-23T00:00:00+03:30', reason: 'تعطیل' },
]

it('marks multiple hourly closures separately from a full day and opens the selected day', async () => {
  const choose = vi.fn()
  render(<ClosureCalendar month="2026-12-21" items={items} choose={choose}/>)
  expect(screen.getByRole('button', { name: `${date('2026-12-21')}، تعطیلی ساعتی · ۲` })).toBeVisible()
  expect(screen.getByRole('button', { name: `${date('2026-12-22')}، تعطیلی تمام روز` })).toBeVisible()
  await userEvent.click(screen.getByRole('button', { name: `${date('2026-12-21')}، تعطیلی ساعتی · ۲` }))
  expect(choose).toHaveBeenCalledWith('2026-12-21')
  expect(closuresOnDay(items, '2026-12-22')).toEqual([items[2]])
  expect(isWholeDayClosure(items[0])).toBe(false)
})

it('shows each time range and reason and allows another hourly closure', async () => {
  const add = vi.fn()
  render(<ClosureDetails day="2026-12-21" items={items} close={() => {}} add={add} remove={() => {}}/>)
  const dialog = screen.getByRole('dialog')
  for (const item of items.slice(0, 2)) {
    expect(within(dialog).getByText(closureHours(item))).toBeVisible()
    expect(within(dialog).getByText(item.reason)).toBeVisible()
  }
  await userEvent.click(within(dialog).getByRole('button', { name: 'افزودن تعطیلی ساعتی' }))
  expect(add).toHaveBeenCalledWith(false)
})
