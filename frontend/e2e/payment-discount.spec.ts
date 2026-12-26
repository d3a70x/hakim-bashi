import { expect, test } from '@playwright/test'

test('applies the discount in the payment dialog', async ({ page }) => {
  const token = `x.${Buffer.from(JSON.stringify({ sub: '1', role: 'SUPER_ADMIN' })).toString('base64url')}.x`
  await page.addInitScript(() => sessionStorage.setItem('hakim.refresh', 'test-refresh'))
  const invoice = { id: 5, invoice_number: 'TEST', patient_id: 4, prescription_id: 7, created_at: '2026-12-26T10:00:00Z',
    status: 'UNPAID', consultation_fee: 200000, medication_subtotal: 100000, discount: 0, total: 300000,
    paid: 0, balance: 300000, items: [], payments: [], dispensed_at: null }
  await page.route('**/api/v1/**', async (route) => {
    const path = new URL(route.request().url()).pathname
    const body = path.endsWith('/auth/refresh') ? { access_token: token, refresh_token: 'test-refresh' }
      : path.endsWith('/invoices/5') ? invoice : path.endsWith('/patients/4') ? { id: 4, first_name: 'مراجع', last_name: 'نمونه' }
      : path.endsWith('/payments') ? invoice : []
    await route.fulfill({ json: body })
  })
  await page.goto('/admin/invoices/5')
  await page.getByRole('button', { name: 'ثبت پرداخت' }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByLabel('تخفیف (تومان)').fill('50000')
  await expect(dialog.getByLabel('مبلغ (تومان)')).toHaveValue('250 000')
  const submitted = page.waitForRequest((request) => request.url().endsWith('/invoices/5/payments') && request.method() === 'POST')
  await dialog.getByRole('button', { name: 'ثبت پرداخت' }).click()
  expect((await submitted).postDataJSON()).toMatchObject({ amount: 250000, discount: 50000 })
})
