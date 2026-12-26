import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, it, vi } from 'vitest'
import { DateField } from './ui'

it('accepts a typed year and month in the calendar', async () => {
  const user = userEvent.setup()
  const change = vi.fn()
  render(<DateField name="birth" caption="تاریخ تولد" initial="2020-03-20" onChange={change}/>)
  await user.click(screen.getByRole('button', { name: 'باز کردن تقویم شمسی' }))
  const dialog = within(screen.getByRole('dialog'))
  await user.clear(dialog.getByLabelText('سال شمسی'))
  await user.type(dialog.getByLabelText('سال شمسی'), '۱۳۷۰')
  await user.selectOptions(dialog.getByLabelText('ماه شمسی'), '02')
  const day = dialog.getAllByRole('button').find((button) => button.textContent === '۱' && !button.hasAttribute('disabled'))!
  await user.click(day)
  expect(change).toHaveBeenCalled()
  expect(screen.getByLabelText('تاریخ تولد')).toHaveValue('1370-02-01')
})
