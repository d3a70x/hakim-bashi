import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, it } from 'vitest'
import { numeric } from '../lib/format'
import { MoneyInput } from './ui'

it('formats while typing and submits the original amount', async () => {
  const user = userEvent.setup()
  render(<form><MoneyInput name="amount" aria-label="مبلغ"/></form>)
  const input = screen.getByLabelText('مبلغ') as HTMLInputElement
  await user.type(input, '۱۰۰۰۰۰۰۰')
  expect(input).toHaveValue('10 000 000')
  const form = input.form!
  expect(numeric(String(new FormData(form).get('amount')))).toBe(10000000)
  await user.clear(input)
  await user.type(input, '1234')
  expect(input).toHaveValue('1 234')
})
